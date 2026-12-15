"""Setup's worker: import the discs, get graphics ready, then publish the playable app."""
from contextlib import contextmanager
import os
from pathlib import Path
import plistlib
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import uuid

STAGING = '.smash-royale-app-'


class GraphicsProblem(RuntimeError):
    """No graphics mode works on this computer."""


@contextmanager
def publication():
    """Finish the short app and settings swap before accepting a cancellation."""
    from player_windows_install import publication_guard
    previous = signal.signal(signal.SIGTERM, signal.SIG_IGN) if os.name != 'nt' else None
    try:
        with publication_guard():
            yield
    finally:
        if previous is not None:
            signal.signal(signal.SIGTERM, previous)


def check_closed(target):
    if sys.platform != 'darwin':
        return
    try:
        commands = subprocess.check_output(['ps', '-axo', 'comm'], text=True).splitlines()
    except (OSError, subprocess.SubprocessError):
        return  # Only an extra check; the game's own lock is already held.
    if any(c.startswith(str(target) + '/') for c in commands):
        raise ValueError('Smash Royale is open. Close it, then try again.')


def check_destination(template, target):
    """What would stop the last step is better known before the long ones."""
    template, target = Path(template).resolve(), Path(target).expanduser().absolute()
    if target == template or template in target.parents:
        raise ValueError('Choose a folder outside Smash Royale Setup.')
    if target.is_symlink() or target.exists() and not target.is_dir():
        raise ValueError(f'“{target.name}” in that folder is not an app. Move it or choose another folder.')
    check_closed(target)
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix=STAGING, dir=target.parent):
            pass
    except PermissionError as error:
        raise ValueError(f'You don’t have permission to add apps to “{target.parent}”. Choose another folder.') from error


def is_ours(app):
    """Whether a replaced app was installed by this setup, and so may be deleted."""
    try:
        if sys.platform == 'darwin':
            from player_release_metadata import BUNDLE
            return plistlib.loads((app / 'Contents/Info.plist').read_bytes()).get('CFBundleIdentifier') == BUNDLE
        return (app / 'game-app.json').is_file()
    except (OSError, ValueError):
        return False


def publish_app(template, target, *, complete=None):
    """Copy the app beside its destination, then swap it in as one step.

    An app with the same name that setup did not install is kept beside it.
    """
    check_destination(template, target)
    template, target = Path(template).resolve(), Path(target).expanduser().absolute()
    backup = None
    with tempfile.TemporaryDirectory(prefix=STAGING, dir=target.parent) as folder:
        staged = Path(folder) / target.name
        shutil.copytree(template, staged, symlinks=True)
        if sys.platform == 'darwin':
            subprocess.run(['codesign', '--verify', '--deep', '--strict', str(staged)], check=True, capture_output=True)
        else:
            # Setup and the game are the same program; its name decides which opens.
            setup = staged / 'Smash Royale Setup.exe'
            if setup.exists():
                setup.rename(staged / 'Smash Royale.exe')
            (staged / 'game-app.json').write_text('{"version":1}\n')
        # Copying takes a moment. Look again, so that opening the old app in
        # the meantime can't have it replaced while it runs.
        check_closed(target)
        with publication():
            published = False
            try:
                if target.exists():
                    previous = target.with_name(f'.{target.name}.previous-{uuid.uuid4().hex[:8]}')
                    target.rename(previous)
                    backup = previous
                staged.rename(target)
                published = True
                if complete is not None:
                    complete(target)
            except BaseException:
                if published:
                    target.rename(staged)
                if backup:
                    backup.rename(target)
                raise
    if backup and is_ours(backup):
        shutil.rmtree(backup, ignore_errors=True)
    elif backup:
        for number in range(1, 100):
            kept = target.with_name(f'{target.stem} (older copy{" " + str(number) if number > 1 else ""}){target.suffix}')
            if not kept.exists():
                backup.rename(kept)
                print('Kept the app that was there before as', kept.name, flush=True)
                break
    return target


def graphics_modes(job, settings):
    """Engine graphics modes to try here, best first."""
    if sys.platform != 'win32':
        return [None]
    from player_launcher import RENDERERS
    from player_paths import compatibility_backend
    first = job.get('backend') or compatibility_backend() or RENDERERS.get(settings.get('renderer'))
    return list(dict.fromkeys([first] * bool(first) + list(RENDERERS.values())))


def prepare_play(job, home, installation, metadata, settings, progress):
    """Compile the shaders and photograph each map, so the game is known to run here.

    Windows computers differ in which graphics mode works. The first one that
    shows a map is kept for every later launch.
    """
    from player_graphics import prepare_graphics
    from player_pictures import GameStartError, take_missing
    from player_play import binary_path, environment
    profile = home / 'profiles/offline'
    binary, logs = binary_path(), home / 'logs'
    logs.mkdir(parents=True, exist_ok=True)
    env = environment(installation, metadata, profile, 32, 'sonic', 'survival', 'medium')
    env['MELEE_OFFSCREEN'] = '1'
    modes, problems = graphics_modes(job, settings), []
    for mode in modes:
        if mode:
            env['MELEE_BACKEND'] = mode
            print('Trying graphics mode', mode, flush=True)
        try:
            prepare_graphics(binary, env, profile, lambda value, message: progress(value / 70 * .55, message))
            take_missing(installation, metadata, binary=binary, backend=mode, graphics_cache=profile / 'cache', logs=logs,
                         progress=lambda fraction, message: progress(.55 + .45 * fraction, message))
            return mode
        except (GameStartError, RuntimeError, TimeoutError) as error:
            print(f'Graphics mode {mode or "default"} failed: {error}', flush=True)
            problems.append(str(error))
    raise GraphicsProblem('Smash Royale couldn’t start its graphics on this computer. Update your graphics driver and try again. '
                          'If that doesn’t help, save a problem report.')


def install_game(job, progress):
    from player_paths import use_home
    from player_session import session_lock
    home = use_home(job.get('home'))
    # Hold the game's own lock from start to finish, so a game can't be opened
    # while the files it uses are being replaced.
    with session_lock(home / 'profiles/offline'):
        return _install_game(job, progress, home)


def _install_game(job, progress, home):
    from player_install import prepare_install, ready_install
    from player_launcher import RENDERERS, label, load_settings, save_settings
    config = home / 'launcher.json'
    settings = load_settings(config)
    created = None
    downloads = home / 'downloads'
    template, target = Path(job['template_app']), Path(job['target_app'])
    inside = template.resolve() == target.resolve()  # Setup was opened from inside the installed game.
    if not inside:
        check_destination(template, target)
    try:
        if job.get('reuse'):
            installation = Path(settings.get('installation') or home / 'game-data')
            start = 0
        else:
            identity = job.get('import_id') or uuid.uuid4().hex[:12]
            if not re.fullmatch('[0-9a-f]{12}', identity):
                raise ValueError('Invalid installation identity')
            created = installation = home / 'installations' / ('game-' + identity)
            start = 65
            prepare_install(Path(job['melee']), Path(job['sunshine']), installation, downloads=downloads,
                            patch=Path(job['patch']) if job.get('patch') else None,
                            progress=lambda value, message: progress(value * start / 100, message))
        metadata = ready_install(installation)
        mode = prepare_play(job, home, installation, metadata, settings,
                            lambda fraction, message: progress(start + (96 - start) * fraction, message))
        progress(97, 'Finishing…')

        def complete(target):
            settings.update(installation=str(installation), app=str(target))
            if mode:
                settings['renderer'] = label(RENDERERS, mode, None)
            save_settings(config, settings)
        if inside:
            complete(target)
        else:
            target = publish_app(template, target, complete=complete)
    except BaseException:
        # Only this run's new import is thrown away. An earlier one and its
        # settings survive every failure.
        if created is not None and created.is_dir() and not created.is_symlink():
            shutil.rmtree(created)
        raise
    tidy(home, installation, downloads)
    if sys.platform == 'win32':
        from player_windows_install import managed_layout
        if managed_layout(job['template_app']) is None:
            shortcuts(target)
    progress(100, 'Ready to play')
    return str(target)


def tidy(home, installation, downloads):
    """Free the space used by earlier imports and the finished download.

    The folder in use can be known under another name, through a link or a
    different drive path. So the folders are compared, not their names.
    """
    folder = home / 'installations'
    shutil.rmtree(downloads, ignore_errors=True)
    for path in folder.glob('game-*') if folder.is_dir() else ():
        if re.fullmatch('game-[0-9a-f]{12}', path.name) and path.is_dir() and not path.is_symlink() and not path.samefile(installation):
            shutil.rmtree(path, ignore_errors=True)


def cleanup_cancelled_install(job, pid):
    """Remove only this stopped worker's unfinished import (Windows ends it abruptly)."""
    from player_install import cleanup_cancelled_import
    from player_launcher import load_settings
    home = Path(job['home'])
    cleanup_cancelled_import(home / 'installations/new', pid)
    identity = job.get('import_id', '')
    if not job.get('reuse') and re.fullmatch('[0-9a-f]{12}', identity):
        created = home / 'installations' / ('game-' + identity)
        if not created.is_dir() or created.is_symlink():
            return
        active = load_settings(home / 'launcher.json').get('installation')
        if not (active and Path(active).is_dir() and created.samefile(active)):
            shutil.rmtree(created)


def shortcuts(target):
    """Desktop and Start menu shortcuts for the copy without a Windows installer."""
    # The path travels as environment data and is never written into the script.
    script = '''$shell=New-Object -ComObject WScript.Shell
$places=@([Environment]::GetFolderPath('Desktop'),[Environment]::GetFolderPath('StartMenu'))
foreach($folder in $places){
 $link=$shell.CreateShortcut((Join-Path $folder 'Smash Royale.lnk'))
 $link.TargetPath=$env:SMASH_ROYALE_EXE
 $link.WorkingDirectory=[IO.Path]::GetDirectoryName($env:SMASH_ROYALE_EXE)
 $link.Save()
}'''
    subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', script],
                   env=dict(os.environ, SMASH_ROYALE_EXE=str(Path(target) / 'Smash Royale.exe')), check=True, capture_output=True)
