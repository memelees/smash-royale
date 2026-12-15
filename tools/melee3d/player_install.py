#!/usr/bin/env python3
"""Build a playable installation from the player's own Melee and Sunshine discs.

Everything happens on this computer, in one new folder that only appears once
it is complete. The result is private game data: it must never be shared or
included in a download.
"""
import argparse
import contextlib
import hashlib
import json
from math import ceil
import os
from pathlib import Path
import shutil
import stat
import struct
import tempfile

from native_compatibility import ROOT, sha
from player_discs import DISC_SIZE, Disc, DiscProblem, choose, open_plain, space_needed, unpack
from player_paths import user_directory
from prepare_akaneia import ARCHIVE_SIZE, BASE_MD5, PATCHED_MD5, apply_patch, check_archive, download
from sunshine_extract import exact, extract, filesystem, safe_path

MARKER = 'player-install.json'
RUNTIME_DISC = 'runtime/melee.iso'
CHECK_CACHE = '.player-install-check.json'
STAGING = '.smash-royale-import-'
DEFAULT = user_directory() / 'game-data'
SPACE = 6 * 1024**3
# Made again whenever they are missing, so they are not part of the manifest.
EXTRAS = ('pictures', 'stage-files', 'stage-files.txt')
SCENES = ['data/scene/dolpic1.szs', 'data/mario.szs', 'data/common.szs', 'data/particle.szs', 'data/scene/bianco6.szs',
          'data/scenecmn.bin', 'data/scene/bianco0.szs', 'data/scene/sirena1.szs', 'data/scene/monte7.szs']
MUSIC = ['data/nintendo.szs', 'AudioRes/mSound.asn', 'AudioRes/Seqs/sequence.arc', 'AudioRes/Banks/w1stLoad_0.aw',
         'AudioRes/Banks/w2ndLoad_0.aw'] + [f'AudioRes/Banks/wScene_{i}.aw' for i in range(22)]
MENUS = {'GmTtAll.usd': 'M3dTitle.usd', 'MnSlMap.usd': 'M3dStageSelect.usd'}


class DamagedInstall(ValueError):
    """The imported files can't be used; setup should ask for the two discs again."""

    recovery = 'discs'


class Steps:
    """One steady progress bar over steps that take very different times."""

    # Roughly the seconds each step takes; only the proportions matter.
    WEIGHTS = dict(melee=8, download=40, akaneia=25, fighters=10, sunshine=10,
                   delfino=20, castle=8, bianco=9, sirena=5, pianta=11, music=8, finish=8)

    def __init__(self, report):
        self.report = report
        self.total = sum(self.WEIGHTS.values())
        self.done = self.weight = 0
        self.last = None

    def next(self, name, message):
        """Start a step; returns the function that reports how far along it is."""
        self.done += self.weight
        self.weight = self.WEIGHTS[name]
        before = self.done

        def part(fraction, text=message):
            value = round(100 * (before + self.weight * min(1, max(0, fraction))) / self.total, 1)
            if (value, text) != self.last:
                self.last = (value, text)
                self.report(value, text)
        part(0)
        return part


def external_destination(destination):
    destination = Path(destination).expanduser().resolve()
    if destination == ROOT or ROOT in destination.parents:
        raise ValueError('Game data must stay outside the Smash Royale program folder')
    if destination.exists():
        raise ValueError('Destination already exists; choose a new directory')
    return destination


def extract_gamecube(source, destination, progress=lambda fraction: None):
    """Extract a verified plain GameCube disc image."""
    source, destination = Path(source), Path(destination)
    if destination.exists():
        raise ValueError('Extraction destination must be new')
    size = source.stat().st_size
    with source.open('rb') as stream:
        header = exact(stream, 0x440)
        if header[0x1c:0x20] != bytes.fromhex('c2339f3d'):
            raise ValueError('Not a GameCube disc image')
        dol_offset, fst_offset, fst_size = struct.unpack_from('>III', header, 0x420)
        if fst_size > 8 * 1024 * 1024 or fst_offset + fst_size > size:
            raise ValueError('Invalid disc filesystem')
        stream.seek(fst_offset)
        fst = exact(stream, fst_size)
        files = filesystem(fst)
        for f in files:
            safe_path(f['path'])
            if f['offset'] + f['size'] > size or f['size'] > 256 * 1024 * 1024:
                raise ValueError('Invalid disc file range')
        stream.seek(dol_offset)
        dol = exact(stream, 0x100)
        ends = [at + n for at, n in zip(struct.unpack_from('>18I', dol), struct.unpack_from('>18I', dol, 0x90)) if n]
        dol_size = max(ends, default=0)
        if dol_size < 0x100 or dol_size > 64 * 1024 * 1024 or dol_offset + dol_size > size:
            raise ValueError('Invalid disc executable')
        (destination / 'sys').mkdir(parents=True)
        (destination / 'files').mkdir()
        (destination / 'sys/boot.bin').write_bytes(header)
        (destination / 'sys/fst.bin').write_bytes(fst)
        stream.seek(dol_offset)
        (destination / 'sys/main.dol').write_bytes(exact(stream, dol_size))
        total, done = max(1, sum(f['size'] for f in files)), 0
        for f in sorted(files, key=lambda f: f['offset']):
            target = destination / 'files' / f['path']
            target.parent.mkdir(parents=True, exist_ok=True)
            stream.seek(f['offset'])
            target.write_bytes(exact(stream, f['size']))
            done += f['size']
            progress(done / total)


def save_melee(disc, target, scratch, engine=None, progress=lambda fraction: None):
    """Keep a plain, verified copy of Melee for every later launch."""
    target = Path(target)
    target.parent.mkdir(parents=True, exist_ok=True)
    digest, done, compressed = hashlib.md5(), 0, disc.format != 'iso'
    if compressed:
        unpack(disc, scratch, engine, lambda fraction: progress(fraction * .7)).replace(target)
        disc = Disc('melee', str(target), 'iso', size=target.stat().st_size)
    with open_plain(disc) as source, (contextlib.nullcontext() if compressed else target.open('wb')) as output:
        while block := source.read(1 << 20):
            digest.update(block)
            if output:
                output.write(block)
            done += len(block)
            fraction = min(1, done / DISC_SIZE)
            progress(.7 + .3 * fraction if compressed else fraction)
    if digest.hexdigest() != BASE_MD5:
        raise DiscProblem('This Melee image is damaged or has been modified. Use an untouched copy of the USA version 1.02.')


def menu_files(stage):
    """Keep Melee's own title and stage select; Akaneia supplies the fighter grid."""
    directory = Path(stage) / 'akaneia/files'
    with (Path(stage) / RUNTIME_DISC).open('rb') as stream:
        header = exact(stream, 0x440)
        offset, size = struct.unpack_from('>II', header, 0x424)
        stream.seek(offset)
        entries = {f['path']: f for f in filesystem(exact(stream, size))}
        for name, alias in MENUS.items():
            stream.seek(entries[name]['offset'])
            (directory / alias).write_bytes(exact(stream, entries[name]['size']))
    shutil.copyfile(directory / 'IfAll.usd', directory / 'M3dHud.dat')


def prepare_install(melee, sunshine, destination, *, patch=None, downloads=None, music=True, progress=None, engine=None):
    """Import both discs into a new installation, or leave nothing behind."""
    from sunshine_accepted import ACCEPTED_BANKS, SOURCE_FILES
    steps = Steps(progress or (lambda value, message: None))
    destination = external_destination(destination)
    melee, sunshine = choose(melee, 'melee'), choose(sunshine, 'sunshine')
    if patch:
        patch = check_archive(patch)
    destination.parent.mkdir(parents=True, exist_ok=True)
    needed, free = SPACE + space_needed([melee, sunshine]), shutil.disk_usage(destination.parent).free
    if free < needed:
        raise ValueError(f'Setup needs {ceil(needed / 1e9)} GB of free space, and this disk has {free // 10**9} GB. Free some space and try again.')
    with tempfile.TemporaryDirectory(prefix=f'{STAGING}{os.getpid()}-', dir=destination.parent) as temporary:
        scratch = Path(temporary)
        stage = scratch / 'installation'
        files, cache = stage / 'akaneia/files', stage / 'sunshine'
        stage.mkdir()

        part = steps.next('melee', 'Reading your Melee disc…')
        save_melee(melee, stage / RUNTIME_DISC, scratch, engine, part)
        part = steps.next('download', 'Checking your Akaneia file…' if patch else 'Downloading Akaneia, the expansion with extra fighters…')
        if patch is None:
            megabytes = ARCHIVE_SIZE / 1e6
            patch = download(downloads or scratch, lambda f: part(
                f, f'Downloading Akaneia, the expansion with extra fighters… {f * megabytes:.0f} of {megabytes:.0f} MB'))
        part = steps.next('akaneia', 'Adding Akaneia to Melee…')
        patched = apply_patch(stage / RUNTIME_DISC, patch, scratch / 'akaneia.iso', part)
        part = steps.next('fighters', 'Unpacking fighters and items…')
        extract_gamecube(patched, stage / 'akaneia', part)
        patched.unlink()
        menu_files(stage)

        part = steps.next('sunshine', 'Reading your Sunshine disc…')
        if sunshine.format != 'iso':
            plain = unpack(sunshine, scratch, engine, lambda fraction: part(fraction * .8))
            sunshine = Disc('sunshine', str(plain), 'iso', size=plain.stat().st_size)
        report = extract(sunshine, cache, SCENES + (MUSIC if music else []), part)
        if any(SOURCE_FILES[f['path']] != f['sha256'] for f in report['extracted']):
            raise DiscProblem('This Sunshine image is damaged or has been modified. Use an untouched copy of the USA version.')

        from player_castle import bank, mount
        from player_sunshine import MAPS, convert_map
        from sunshine_compile import compile_scene
        steps.next('delfino', 'Building Delfino Plaza…')
        compile_scene(cache, melee_files=files)
        steps.next('castle', 'Building Peach’s Castle…')
        mount(stage, bank(stage))
        for key, (name, _) in MAPS.items():
            steps.next(key, f'Building {name}…')
            convert_map(stage, cache, key, ACCEPTED_BANKS[key])
        part = steps.next('music', 'Preparing the music…')
        if music:
            from sunshine_music import render
            render(cache)

        part = steps.next('finish', 'Checking everything…')
        seal(stage, destination, music, part)
        if destination.exists():
            raise ValueError('Destination appeared during import; refusing to replace it')
        stage.rename(destination)
    steps.report(100, 'Your games are ready')
    return destination


def seal(stage, destination, music, progress=lambda fraction: None):
    """Record the identity of every imported file just before publishing them."""
    for document in stage.rglob('*.json'):
        relocate_json_paths(document, stage, destination)
    names = [p for p in sorted(stage.rglob('*')) if p.is_file() and p.relative_to(stage).parts[0] not in EXTRAS]
    total, done, identities, stamps = max(1, sum(p.stat().st_size for p in names)), 0, {}, {}
    for path in names:
        name = path.relative_to(stage).as_posix()
        identities[name] = sha(path)
        stamps[name] = stamp(path.lstat())
        done += path.stat().st_size
        progress(done / total)
    metadata = dict(version=2, private_game_data=True, runtime_disc=RUNTIME_DISC, melee_md5=BASE_MD5,
                    melee_sha256=identities[RUNTIME_DISC], akaneia_md5=PATCHED_MD5, music=music, files=identities,
                    warning='Made from your own game discs. Do not share this folder.')
    (stage / MARKER).write_text(json.dumps(metadata, indent=2) + '\n')
    atomic_json(stage / CHECK_CACHE, dict(manifest=sha(stage / MARKER), files=stamps))


def relocate_json_paths(document, source, target):
    """Relocate logical strings, including JSON-escaped Windows backslashes."""
    source, target = str(source), str(target)

    def relocate(value):
        if isinstance(value, str):
            return value.replace(source, target)
        if isinstance(value, list):
            return [relocate(item) for item in value]
        if isinstance(value, dict):
            return {relocate(key): relocate(item) for key, item in value.items()}
        return value
    text = document.read_text(encoding='utf-8')
    value = json.loads(text)
    moved = relocate(value)
    if moved != value:
        document.write_text(json.dumps(moved, indent=2) + '\n', encoding='utf-8')


def stamp(details):
    return [details.st_size, details.st_mtime_ns, details.st_ctime_ns]


def read_install(directory):
    directory = Path(directory).expanduser().resolve()
    try:
        metadata = json.loads((directory / MARKER).read_text(encoding='utf-8'))
    except (OSError, ValueError) as error:
        raise DamagedInstall('Your game files are missing or damaged. Choose your two discs again in Smash Royale Setup.') from error
    if metadata.get('version') != 2 or metadata.get('private_game_data') is not True:
        raise DamagedInstall('Your game files were made by a different version of Smash Royale. Choose your two discs again in Smash Royale Setup.')
    if not isinstance(metadata.get('files'), dict) or metadata.get('runtime_disc') != RUNTIME_DISC \
            or metadata['files'].get(RUNTIME_DISC) != metadata.get('melee_sha256'):
        raise DamagedInstall('Your game files are damaged. Choose your two discs again in Smash Royale Setup.')
    metadata['melee_path'] = str(directory / RUNTIME_DISC)
    return directory, metadata


def verify_install(directory, *, full=True):
    """Check the imported files; ordinary launches only re-read changed ones."""
    directory, metadata = read_install(directory)
    cache = {}
    if not full:
        with contextlib.suppress(OSError, ValueError):
            cache = json.loads((directory / CHECK_CACHE).read_text())
    identity = sha(directory / MARKER)
    previous = cache.get('files') if isinstance(cache, dict) and cache.get('manifest') == identity else None
    previous = previous if isinstance(previous, dict) else {}
    checked, folders = {}, {}
    for name, value in metadata['files'].items():
        safe_path(name)
        path = directory / name
        # One look at each file and folder: there are thousands, and this runs before every game.
        if path.parent not in folders:
            folders[path.parent] = path.parent.resolve().is_relative_to(directory)
        try:
            details = path.lstat()
        except OSError:
            details = None
        if details is None or not stat.S_ISREG(details.st_mode) or not folders[path.parent]:
            raise DamagedInstall(f'A game file is missing ({name}). Choose your two discs again in Smash Royale Setup.')
        checked[name] = stamp(details)
        if (full or previous.get(name) != checked[name]) and sha(path) != value:
            raise DamagedInstall(f'A game file is damaged ({name}). Choose your two discs again in Smash Royale Setup.')
    if checked != previous:
        atomic_json(directory / CHECK_CACHE, dict(manifest=identity, files=checked))
    return metadata


def ready_install(directory):
    """The quick check before every launch."""
    return verify_install(directory, full=False)


def atomic_json(path, value):
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, prefix='.' + path.stem + '-',
                                         suffix='.tmp', delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(json.dumps(value, indent=2) + '\n')
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def cleanup_cancelled_import(directory, pid):
    """Only remove staging folders belonging to the worker we just stopped."""
    if type(pid) is not int or pid <= 0:
        raise ValueError('Invalid import worker')
    for path in Path(directory).parent.glob(f'{STAGING}{pid}-*'):
        if not path.is_symlink() and path.is_dir():
            shutil.rmtree(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='command', required=True)
    prepare = commands.add_parser('prepare', help='import both discs')
    prepare.add_argument('--melee', required=True, type=Path)
    prepare.add_argument('--sunshine', required=True, type=Path)
    prepare.add_argument('--destination', type=Path, default=DEFAULT)
    prepare.add_argument('--akaneia', type=Path, help='the Akaneia 1.0.1 builder archive, if you already have it')
    prepare.add_argument('--no-music', action='store_true', help='skip the Plaza music')
    verify = commands.add_parser('verify', help='check every imported file')
    verify.add_argument('directory', type=Path, default=DEFAULT, nargs='?')
    args = parser.parse_args()
    if args.command == 'prepare':
        result = prepare_install(args.melee, args.sunshine, args.destination, patch=args.akaneia, music=not args.no_music,
                                 progress=lambda value, message: print(f'{value:5.1f}%  {message}', flush=True))
        print('Imported to', result)
    else:
        print(len(verify_install(args.directory)['files']), 'imported files are intact')


if __name__ == '__main__':
    main()
