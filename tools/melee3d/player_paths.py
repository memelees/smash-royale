"""Where Smash Royale keeps things, for both the source tools and the packaged apps."""
import json
import os
from pathlib import Path
import shutil
import sys

APP = 'Smash Royale'


def payload():
    """The folder with bin/, tools/ and notices/: this repository, or the packaged app."""
    if getattr(sys, 'frozen', False):
        return Path(sys._MEIPASS) / 'payload'
    return Path(__file__).resolve().parents[2]


def source_file(name):
    """The exact source shipped with a frozen tool, whose .py lives in the archive."""
    return payload() / 'tools/melee3d' / name


def user_directory():
    """Imported game files, settings and logs. SMASH_ROYALE_HOME moves all of it."""
    if chosen := os.environ.get('SMASH_ROYALE_HOME'):
        return Path(chosen).expanduser().absolute()
    if sys.platform == 'win32':
        return Path(os.environ.get('LOCALAPPDATA', Path.home() / 'AppData/Local')) / APP
    if sys.platform == 'darwin':
        return Path.home() / 'Library/Application Support' / APP
    return Path(os.environ.get('XDG_DATA_HOME', Path.home() / '.local/share')) / 'smash-royale'


def installed_game(home=None):
    """The imported game files in use, as setup recorded them."""
    home = Path(home or user_directory())
    try:
        chosen = json.loads((home / 'launcher.json').read_text(encoding='utf-8')).get('installation')
    except (OSError, ValueError, AttributeError):
        chosen = None
    return Path(chosen or home / 'game-data')


def share_file(source, target):
    """The same file under a second name, or a copy on disks that can't do that."""
    try:
        os.link(source, target)
    except OSError:
        shutil.copy2(source, target)


def use_home(directory):
    """Keep this process and everything it starts inside one data folder."""
    if directory:
        os.environ['SMASH_ROYALE_HOME'] = str(Path(directory).expanduser().absolute())
    return user_directory()


def engine_environment():
    """This process's environment without engine switches left over from elsewhere."""
    env = {k: v for k, v in os.environ.items() if not k.startswith(('MELEE_', 'MELEE3D_'))}
    # The engine's own settings: controller mappings, window mode and volume.
    env['MELEE_USER_DIR'] = str(user_directory() / 'settings')
    return env


class NewLines:
    """The lines added to a log since the last look, while another program writes it.

    A line that is still being written waits. The file is opened again each time:
    under Wine, a reader that has met the end once stays there.
    """

    def __init__(self, path):
        self.path, self.offset = Path(path), 0

    def read(self):
        try:
            with self.path.open('rb') as stream:
                stream.seek(self.offset)
                data = stream.read()
        except OSError:
            return []
        data = data[:data.rfind(b'\n') + 1]
        self.offset += len(data)
        return data.decode('utf-8', 'replace').splitlines()


def game_command(binary, disc=None):
    command = [str(binary)]
    if sys.platform == 'darwin':
        command += ['-ApplePersistenceIgnoreState', 'YES', '-NSQuitAlwaysKeepsWindows', 'NO']
    return command + ['--no-card'] + ([] if disc is None else [str(disc)])


def compatibility_backend():
    """Wine and CrossOver need Vulkan; real Windows can use any graphics mode."""
    if sys.platform != 'win32':
        return None
    import ctypes
    try:
        getattr(ctypes.WinDLL('ntdll'), 'wine_get_version')
    except (AttributeError, OSError):
        return None
    return 'vulkan'


def tool_environment():
    """Put the bundled helpers first on PATH, and keep their console windows hidden."""
    directory = payload() / 'bin'
    os.environ['PATH'] = str(directory) + os.pathsep + os.environ.get('PATH', '')
    if sys.platform != 'win32':
        return
    import subprocess
    original = subprocess.Popen
    if getattr(original, 'quiet', False):
        return

    class QuietProcess(original):
        quiet = True

        def __init__(self, *args, **kwargs):
            kwargs['creationflags'] = kwargs.get('creationflags', 0) | subprocess.CREATE_NO_WINDOW
            kwargs.setdefault('stdin', subprocess.DEVNULL)
            if sys.stdout is not None:
                kwargs.setdefault('stdout', sys.stdout)
            if sys.stderr is not None:
                kwargs.setdefault('stderr', sys.stderr)
            super().__init__(*args, **kwargs)
    subprocess.Popen = QuietProcess
