"""Assemble what both packages carry: the engine, helper programs, import tools and notices.

A file gets in only if its name or kind is on the short list in `audit`, so
discs, extracted game files, maps, music and anything from a player's own
folder can't end up in a package, even by mistake.
"""
import json
from pathlib import Path
import re
import shutil

from native_compatibility import ROOT, sha
from native_mac import SOURCE
from player_graphics import SEED_NAME, install_seed, validate_seed
from player_release_metadata import BUILD, VERSION

# The map and music converters name their results after a hash of their own
# source, so each package carries the exact files that were frozen into it.
CONVERTER = re.compile(r'(sunshine_\w+|peach_castle_\w+|build_peach_castle|mesh_simplify|player_castle|player_sunshine)\.py')
HELPERS = ('7zz', 'smssynth', 'xdelta3')
WINDOWS_LIBRARIES = ('SDL3.dll', 'dxcompiler.dll', 'dxil.dll', 'libpng16.dll', 'libwinpthread-1.dll', 'libzlib1.dll', 'nod.dll',
                     'webgpu_dawn.dll', 'MSVCP140.dll', 'MSVCP140_ATOMIC_WAIT.dll', 'VCRUNTIME140.dll', 'VCRUNTIME140_1.dll')


def copy_resources(resources, platform):
    """Fonts, menus and the window icon that the engine reads from its own folder."""
    resources = Path(resources)
    resources.mkdir(parents=True)
    for path in sorted((SOURCE / 'resources').iterdir()):
        if path.is_file() and path.suffix in ('.ttf', '.rml', '.rcss', '.txt'):
            shutil.copy2(path, resources / path.name)
    shutil.copy2(ROOT / f'assets/icon-{platform}.rgba', resources / 'icon.rgba')
    install_seed(SOURCE, resources)  # Upstream's list of shaders to prepare; no one's own cache.


def copy_tools(payload, platform):
    payload = Path(payload)
    tools = payload / 'tools/melee3d'
    tools.mkdir(parents=True)
    for path in sorted((ROOT / 'tools/melee3d').glob('*.py')):
        if CONVERTER.fullmatch(path.name):
            shutil.copy2(path, tools / path.name)
    if platform == 'windows':
        # The Mac setup window is a separate app with its own copy of these.
        shutil.copytree(ROOT / 'assets/setup', payload / 'assets/setup')
        shutil.copy2(ROOT / 'assets/SmashRoyale.ico', payload / 'assets/SmashRoyale.ico')


def finish(payload, platform, engine=None):
    """Add the licence notices and a list of every file, after one last check.

    On a Mac the engine is an app of its own outside the payload.
    """
    from player_release_notices import write_notices
    payload = Path(payload)
    files = dict(audit(payload), **({'engine/' + name: value for name, value in audit(engine).items()} if engine else {}))
    write_notices(payload / 'notices', platform, [name for name in files if '/resources/' not in name and name.split('/')[-2] in ('bin', 'MacOS', 'Frameworks')])
    manifest = dict(app='Smash Royale', version=VERSION, build=BUILD, platform=platform, files=files)
    (payload / 'release-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
    audit(payload)
    return manifest


def audit(payload):
    """Hashes of every file, or an error for anything that doesn't belong in a package."""
    files, folder_name = {}, str(Path.home())
    for path in sorted(Path(payload).rglob('*')):
        if path.is_symlink():
            raise ValueError('A package may not contain links: ' + str(path))
        if not path.is_file():
            continue
        name = path.relative_to(payload).as_posix()
        folder, _, leaf = name.rpartition('/')
        stem = leaf.removesuffix('.exe')
        resource = folder in ('bin/resources', 'Contents/Resources/resources')
        if resource and leaf == SEED_NAME:
            validate_seed(path)
        elif not (name == 'release-manifest.json'
                  or folder == 'bin' and (stem in HELPERS + ('melee',) or leaf in WINDOWS_LIBRARIES)
                  or name in ('Contents/MacOS/melee', 'Contents/Info.plist', 'Contents/Resources/SmashRoyale.icns')
                  or folder in ('bin/Frameworks', 'Contents/Frameworks') and path.suffix == '.dylib'
                  or resource and (path.suffix in ('.ttf', '.rml', '.rcss', '.txt') or leaf == 'icon.rgba')
                  or folder == 'tools/melee3d' and CONVERTER.fullmatch(leaf)
                  or folder == 'notices' and path.suffix == '.txt'
                  or name == 'assets/SmashRoyale.ico'
                  or folder == 'assets/setup' and re.fullmatch(r'(coin|empty|melee|sunshine)-\d+\.png', leaf)):
            raise ValueError('Unexpected file in a package: ' + name)
        data = path.read_bytes()
        if folder_name.encode() in data or folder_name.encode('utf-16-le') in data:
            raise ValueError(f'{name} contains the name of your home folder; build it again without debug paths')
        files[name] = sha(path)
    return files
