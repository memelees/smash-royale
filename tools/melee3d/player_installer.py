#!/usr/bin/env python3
"""Build the Mac download: a disk image holding Smash Royale Setup.

    python3 tools/melee3d/player_installer.py OUTPUT-FOLDER

Run native_mac.py and sunshine_music.py first (see BUILDING.md).
The folder must not exist yet. Nothing is uploaded anywhere.
"""
import argparse
import json
import os
from pathlib import Path
import plistlib
import shutil
import subprocess
import tempfile

from native_compatibility import ROOT, sha
from native_mac import BUILD as ENGINE, verify_build
from player_release import copy_resources, copy_tools, finish
from player_release_metadata import BUILD, BUNDLE, MAC_DOWNLOAD, MACOS_MINIMUM, REPOSITORY, VERSION

PYTHON = ROOT / 'build/player-tools-venv/bin/python'
SETUP = 'Smash Royale Setup'
HELP = f'''If macOS won't open Smash Royale Setup

Smash Royale is a free fan project without a paid Apple certificate, so macOS
asks you to allow it once:

1. Open Smash Royale Setup. macOS says it can't verify it. Click Done.
2. Open System Settings > Privacy & Security and scroll down to Security.
3. Next to "Smash Royale Setup was blocked", click Open Anyway.

The game itself opens normally after that.

More help: {REPOSITORY}
'''


def output(*command):
    return subprocess.check_output([str(part) for part in command], text=True)


def libraries(path):
    """Libraries a program or library loads, without a library's own name."""
    lines = [line.strip().split(' (', 1)[0] for line in output('otool', '-L', path).splitlines()[1:]]
    own = output('otool', '-D', path).splitlines()[1:]
    return [line for line in lines if line not in own]


def search_paths(path):
    lines = output('otool', '-l', path).splitlines()
    return [lines[i + 2].strip().split('path ', 1)[1].split(' (offset', 1)[0] for i, line in enumerate(lines) if line.strip() == 'cmd LC_RPATH']


class MacPrograms:
    """Copy programs together with the Homebrew libraries they need, so a Mac without Homebrew can run them."""

    def __init__(self, directory, frameworks):
        self.directory, self.frameworks = directory, frameworks
        self.search = '@executable_path/' + os.path.relpath(frameworks, directory)
        directory.mkdir(parents=True)
        frameworks.mkdir(parents=True)
        self.copied = {}

    def locate(self, name, source):
        """The file behind one load command, or None for a part of macOS."""
        if name.startswith(('/usr/lib/', '/System/')):
            return None
        if name.startswith('@rpath/'):
            folders = [folder.replace('@loader_path', str(source.parent)).replace('@executable_path', str(source.parent)) for folder in search_paths(source)]
            choices = [Path(folder) / name[len('@rpath/'):] for folder in folders]
        elif name.startswith('@loader_path/'):
            choices = [source.parent / name[len('@loader_path/'):]]
        else:
            choices = [Path(name)]
        found = next((path for path in choices if path.is_file()), None)
        if found is None:
            raise ValueError(f'{source.name} needs {name}, which was not found')
        return found

    def add(self, source, target):
        original, source = Path(source), Path(source).resolve()
        if source in self.copied:
            return self.copied[source]
        if target.exists():
            raise ValueError('Two different files are both called ' + target.name)
        self.copied[source] = target
        shutil.copy2(source, target)
        target.chmod(0o755)
        subprocess.run(['strip', '-S' if target.parent == self.directory else '-x', str(target)], check=True, capture_output=True)
        for name in libraries(source):
            found = self.locate(name, source)
            if found:
                library = self.add(found, self.frameworks / found.name)
                subprocess.run(['install_name_tool', '-change', name, '@rpath/' + library.name, str(target)], check=True, capture_output=True)
        for folder in search_paths(target):
            subprocess.run(['install_name_tool', '-delete_rpath', folder, str(target)], check=True, capture_output=True)
        library = target.parent == self.frameworks
        subprocess.run(['install_name_tool', '-add_rpath', '@loader_path' if library else self.search, str(target)], check=True, capture_output=True)
        if library:
            subprocess.run(['install_name_tool', '-id', '@rpath/' + target.name, str(target)], check=True, capture_output=True)
        return target

    def finish(self):
        for path in self.copied.values():
            for name in libraries(path):
                if not name.startswith(('/usr/lib/', '/System/')) and not (self.frameworks / Path(name).name).is_file():
                    raise ValueError(f'{path.name} still needs {name} from this Mac')
            subprocess.run(['codesign', '--force', '--sign', '-', '--timestamp=none', str(path)], check=True, capture_output=True)


def engine_app(app):
    """The engine as an app of its own inside the game, so the Dock shows its proper name and icon."""
    verify_build()
    contents = app / 'Contents'
    programs = MacPrograms(contents / 'MacOS', contents / 'Frameworks')
    programs.add(ENGINE / 'melee', contents / 'MacOS/melee')
    programs.finish()
    copy_resources(contents / 'Resources/resources', 'mac')
    shutil.copy2(ROOT / 'assets/SmashRoyale.icns', contents / 'Resources/SmashRoyale.icns')
    info = plistlib.loads((ROOT / 'native/mac/m3d_info.plist').read_bytes())
    (contents / 'Info.plist').write_bytes(plistlib.dumps(dict(info, CFBundleExecutable='melee', CFBundleIconFile='SmashRoyale.icns', CFBundleVersion=BUILD,
                                                              CFBundleShortVersionString=VERSION, LSMinimumSystemVersion=MACOS_MINIMUM)))


def make_payload(payload, engine):
    """The helper programs and import tools, ready to be frozen into the game app."""
    programs = MacPrograms(payload / 'bin', payload / 'bin/Frameworks')
    renderer = ROOT / 'build/import-tools/resource_dasm/build/smssynth'
    if not renderer.is_file():
        raise ValueError('Build the music converter first: python3 tools/melee3d/sunshine_music.py')
    programs.add(renderer, payload / 'bin/smssynth')
    for name, package in (('7zz', 'sevenzip'), ('xdelta3', 'xdelta')):
        source = shutil.which(name)
        if not source:
            raise ValueError(f'{name} was not found. Install it with: brew install {package}')
        programs.add(source, payload / 'bin' / name)
    programs.finish()
    copy_tools(payload, 'mac')
    finish(payload, 'mac', engine)


def sign(app):
    subprocess.run(['codesign', '--force', '--deep', '--sign', '-', '--timestamp=none', str(app)], check=True, capture_output=True)
    subprocess.run(['codesign', '--verify', '--deep', '--strict', str(app)], check=True)


def freeze_game(work, payload):
    """Pack the launcher, importer and engine into one app with its own Python."""
    subprocess.run([str(PYTHON), '-m', 'PyInstaller', '--noconfirm', '--clean', '--windowed', '--log-level', 'WARN',
                    '--name', 'Smash Royale', '--osx-bundle-identifier', BUNDLE, '--icon', str(ROOT / 'assets/SmashRoyale.icns'),
                    '--distpath', str(work / 'dist'), '--workpath', str(work / 'work'), '--specpath', str(work),
                    '--add-data', f'{payload}:payload', '--python-option', 'X utf8',
                    '--hidden-import', 'encodings.cp932', '--hidden-import', 'encodings.shift_jis',
                    str(ROOT / 'tools/melee3d/player_launcher.py')], check=True, env=dict(os.environ, MACOSX_DEPLOYMENT_TARGET=MACOS_MINIMUM))
    app = work / 'dist/Smash Royale.app'
    info = app / 'Contents/Info.plist'
    # The game's own window is what belongs in the Dock, not this launcher.
    info.write_bytes(plistlib.dumps(dict(plistlib.loads(info.read_bytes()), CFBundleDisplayName='Smash Royale', CFBundleVersion=BUILD,
                                         CFBundleShortVersionString=VERSION, LSMinimumSystemVersion=MACOS_MINIMUM, LSUIElement=True,
                                         LSApplicationCategoryType='public.app-category.games', NSHighResolutionCapable=True,
                                         NSLocalNetworkUsageDescription='Smash Royale uses it only for rooms, to reach your friends’ computers.')))
    (app / 'Contents/Resources/game-app.json').write_text('{"version":1}\n')
    for path in app.rglob('*'):
        if path.is_symlink() and not path.resolve().is_relative_to(app.resolve()):
            raise ValueError('A link leads out of the app: ' + str(path))
    return app


def check_window(work, app):
    """The launcher's window only appears when something is wrong, so make sure now that it can."""
    report = work / 'window.json'
    subprocess.run([str(app / 'Contents/MacOS/Smash Royale'), '--home', str(work / 'home'), '--smoke', str(report)], check=True, timeout=120)
    if not json.loads(report.read_text())['utf8']:
        raise ValueError('The finished program doesn’t use UTF-8 text')


def setup_app(app, program, game=None):
    """The setup window as an app. The download's copy carries the game app; the one inside the game doesn't need to."""
    contents = app / 'Contents'
    (contents / 'MacOS').mkdir(parents=True)
    shutil.copy2(program, contents / 'MacOS' / SETUP)
    shutil.copytree(ROOT / 'assets/setup', contents / 'Resources/setup')
    shutil.copy2(ROOT / 'assets/SmashRoyale.icns', contents / 'Resources/SmashRoyale.icns')
    if game:
        shutil.copytree(game, contents / 'Resources/Game.app', symlinks=True)
    (contents / 'Info.plist').write_bytes(plistlib.dumps(dict(
        CFBundleIdentifier=BUNDLE + '.setup', CFBundleExecutable=SETUP, CFBundleName=SETUP, CFBundleDisplayName=SETUP, CFBundleVersion=BUILD,
        CFBundleShortVersionString=VERSION, CFBundlePackageType='APPL', CFBundleIconFile='SmashRoyale.icns', LSMinimumSystemVersion=MACOS_MINIMUM,
        LSApplicationCategoryType='public.app-category.games', NSHighResolutionCapable=True, HelpPage=REPOSITORY + '#if-something-goes-wrong')))
    sign(app)
    return app


def build(destination):
    destination = Path(destination).expanduser().resolve()
    destination.mkdir(parents=True)
    with tempfile.TemporaryDirectory(prefix='.build-', dir=destination) as temporary:
        work = Path(temporary)
        engine = work / 'Smash Royale.app'
        engine_app(engine)
        make_payload(work / 'payload', engine)
        program = work / 'setup'
        subprocess.run(['swiftc', '-O', '-swift-version', '5', '-parse-as-library', '-target', f'arm64-apple-macos{MACOS_MINIMUM}',
                        '-file-prefix-map', f'{ROOT}=.', str(ROOT / 'tools/melee3d/player_installer.swift'), '-o', str(program)], check=True)
        subprocess.run(['strip', '-x', str(program)], check=True, capture_output=True)
        game = freeze_game(work, work / 'payload')
        helpers = game / 'Contents/Helpers'
        setup_app(helpers / f'{SETUP}.app', program)
        sign(engine)
        shutil.move(str(engine), helpers / engine.name)
        sign(game)
        check_window(work, game)
        image = work / 'image'
        image.mkdir()
        app = setup_app(image / f'{SETUP}.app', program, game)
        (image / 'If it won’t open.txt').write_text(HELP)
        disk = destination / MAC_DOWNLOAD
        subprocess.run(['hdiutil', 'create', '-quiet', '-volname', 'Smash Royale', '-srcfolder', str(image), '-format', 'ULMO', str(disk)], check=True)
        shutil.move(str(app), destination / app.name)
    report = dict(download=disk.name, sha256=sha(disk), bytes=disk.stat().st_size, version=VERSION, build=BUILD,
                  platform=f'macOS {MACOS_MINIMUM} or newer, Apple Silicon', notarized=False)
    (destination / 'mac-download.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))
    return disk


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('destination', type=Path)
    build(parser.parse_args().destination)
