"""Recognise and unpack the player's two disc images, however they are stored.

Both setup windows and the import worker use this module, so a file is judged
the same way everywhere. The player's files are only ever read: a compressed
image is unpacked into setup's temporary folder, never beside the original.
"""
import contextlib
from dataclasses import asdict, dataclass
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import struct
import subprocess
import zipfile
import zlib

IMAGES = ('.iso', '.gcm', '.rvz', '.gcz', '.ciso', '.cso', '.wia', '.wbfs', '.tgc')
ARCHIVES = ('.zip', '.7z')
FORMATS = '.iso, .gcm, .rvz, .gcz, .ciso, .wia, .zip or .7z'
DISC_SIZE = 1459978240  # Every full GameCube disc image is exactly this long.
GAMECUBE = bytes.fromhex('c2339f3d')
WII = bytes.fromhex('5d1c9ea3')
SEVEN_ZIP = bytes.fromhex('377abcaf271c')
PEEK_LIMIT = 8 * 1024 * 1024


@dataclass(frozen=True)
class Game:
    key: str
    title: str
    code: bytes
    revision: int
    wanted: str


GAMES = {
    'melee': Game('melee', 'Super Smash Bros. Melee', b'GALE01', 2, 'the USA version 1.02'),
    'sunshine': Game('sunshine', 'Super Mario Sunshine', b'GMSE01', 0, 'the USA version'),
}
REGIONS = {'J': 'Japanese', 'P': 'European', 'K': 'Korean', 'D': 'German', 'F': 'French', 'S': 'Spanish', 'I': 'Italian'}


class DiscProblem(ValueError):
    """A problem with a chosen file, worded so the player can fix it."""


@dataclass(frozen=True)
class Disc:
    game: str
    path: str
    format: str          # iso, rvz, wia, gcz, ciso, wbfs or tgc
    archive: str = ''    # zip or 7z when the image is inside an archive
    member: str = ''
    size: int = 0

    @property
    def name(self):
        # 7-Zip lists folders with a backslash on Windows.
        return PurePosixPath(self.member.replace('\\', '/')).name or Path(self.path).name

    def needs_unpacking(self):
        return bool(self.archive) or self.format != 'iso'

    def report(self):
        return dict(asdict(self), name=self.name, title=GAMES[self.game].title)


# --- Reading a little of each file -------------------------------------------------

def _file_reader(stream):
    def read(offset, size):
        stream.seek(offset)
        return stream.read(size)
    return read


def _stream_reader(stream):
    """Random access to the start of a forward-only archive member."""
    seen = bytearray()

    def read(offset, size):
        end = min(offset + size, PEEK_LIMIT)
        while len(seen) < end:
            block = stream.read(min(1 << 18, end - len(seen)))
            if not block:
                break
            seen.extend(block)
        return bytes(seen[offset:end])
    return read


def disc_header(read):
    """(format, start of the disc) for any image Dolphin or nod can write."""
    start = read(0, 0x440)
    magic = start[:4]
    if magic in (b'RVZ\x01', b'WIA\x01'):
        return magic[:3].decode().lower(), start[0x58:0xD8]
    if magic == b'CISO':
        return 'ciso', read(0x8000, 0x440)
    if magic == b'\x01\xc0\x0b\xb1' and len(start) >= 48:
        _, _, _, _, _, count = struct.unpack_from('<IIQQII', start)
        table = 32 + count * 12
        first, second = struct.unpack_from('<QQ', start, 32)
        raw = read(table + (first & (1 << 63) - 1), min((second & (1 << 63) - 1) - (first & (1 << 63) - 1), 1 << 20))
        if first >> 63:
            return 'gcz', raw[:0x440]
        try:
            return 'gcz', zlib.decompressobj().decompress(raw, 0x440)
        except zlib.error:
            return 'gcz', b''
    if magic == b'\xae\x0f\x38\xa2' and len(start) >= 12:
        return 'tgc', read(struct.unpack_from('>I', start, 8)[0], 0x440)
    if magic == b'WBFS':
        return 'wbfs', read(0x200, 0x440)
    return 'iso', start


def _title(header):
    text = header[0x20:0x60].split(b'\0')[0].decode('ascii', 'replace')
    text = ' '.join(re.sub(r'[^ -~]', ' ', text).split())
    return text[:48]


def judge(header, image, size=None):
    """Name the game a disc header belongs to, or explain why it can't be used."""
    if len(header) < 0x60 or (header[0x1c:0x20] != GAMECUBE and header[0x18:0x1c] != WII):
        raise DiscProblem(f'This isn’t a GameCube disc image. Use a {FORMATS} file.')
    title = _title(header) or 'This disc'
    if header[0x18:0x1c] == WII:
        raise DiscProblem(f'“{title}” is a Wii game. Use your GameCube discs of Melee and Sunshine.')
    game = next((g for g in GAMES.values() if g.code[:3] == header[:3]), None)
    if game is None:
        raise DiscProblem(f'“{title}” isn’t Melee or Sunshine.')
    region = chr(header[3])
    if region != 'E':
        raise DiscProblem(f'This is the {REGIONS.get(region, "wrong")} version of {game.title}. Smash Royale needs {game.wanted}.')
    if header[:6] != game.code or header[6]:
        raise DiscProblem(f'This is a modified copy of {game.title}. Use an untouched copy of {game.wanted}.')
    if header[7] != game.revision:
        found = {0: '1.00', 1: '1.01', 2: '1.02'}.get(header[7], 'a different version')
        raise DiscProblem(f'This is version {found} of {game.title}. Smash Royale needs {game.wanted}, also labelled “Rev 2”.'
                          if game.key == 'melee' else f'This is a later version of {game.title}. Smash Royale needs the first USA version.')
    if game.key == 'melee' and header[0x200:0x204] == b'NKIT':
        raise DiscProblem('This Melee image was shrunk with NKit, which drops data that Smash Royale needs. '
                          'Restore it to a full ISO with NKit first, or use an .iso or .rvz copy.')
    if game.key == 'melee' and image == 'iso' and size is not None and size < DISC_SIZE:
        raise DiscProblem(f'This Melee image is incomplete: {size / 1e9:.2f} GB of {DISC_SIZE / 1e9:.2f} GB. Copy it again.')
    return game.key


# --- Archives -----------------------------------------------------------------------

def seven_zip():
    tool = shutil.which('7zz') or shutil.which('7za') or shutil.which('7z')
    if not tool:
        raise DiscProblem('Smash Royale’s 7-Zip helper is missing. Install Smash Royale again.')
    return tool


def _is_image(name, size):
    path = PurePosixPath(name.replace('\\', '/'))
    if path.name.startswith('._') or '__MACOSX' in path.parts:
        return False
    return path.suffix.lower() in IMAGES or (not path.suffix and size > 100_000_000)


def _seven_members(path):
    done = subprocess.run([seven_zip(), 'l', '-slt', '-ba', '-sccUTF-8', '-p', str(path)], stdin=subprocess.DEVNULL,
                          capture_output=True, encoding='utf-8', errors='replace')
    members = []
    for block in done.stdout.split('\n\n'):
        row = dict(line.split(' = ', 1) for line in block.splitlines() if ' = ' in line)
        if row.get('Path') and 'D' not in row.get('Attributes', '').split(' ')[0] and row.get('Folder') != '+':
            members.append((row['Path'], int(row.get('Size') or 0), row.get('Encrypted') == '+'))
    if done.returncode and not members:
        raise DiscProblem('This .7z file is damaged or incomplete. Copy or download it again.')
    return members


def _archive_members(path, kind):
    if kind == '7z':
        members = _seven_members(path)
    else:
        with zipfile.ZipFile(path) as archive:
            members = [(i.filename, i.file_size, bool(i.flag_bits & 1)) for i in archive.infolist() if not i.is_dir()]
    images = [m for m in members if _is_image(m[0], m[1])]
    if not images:
        if any(PurePosixPath(n.replace('\\', '/')).suffix.lower() in ARCHIVES for n, _, _ in members):
            raise DiscProblem('This archive has another archive inside. Unpack it once, then use the file inside.')
        raise DiscProblem('There is no disc image inside this archive.')
    if all(m[2] for m in images):
        raise DiscProblem('This archive needs a password. Unpack it first, then use the disc image inside.')
    return [m for m in images if not m[2]][:8]


@contextlib.contextmanager
def _open_member(path, kind, member):
    if kind == 'zip':
        with zipfile.ZipFile(path) as archive, archive.open(member) as stream:
            yield stream
        return
    process = subprocess.Popen([seven_zip(), 'x', '-so', '-p', '-spd', '-sccUTF-8', str(path), member],
                               stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        yield process.stdout
    finally:
        process.stdout.close()
        if process.poll() is None:
            process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()


@contextlib.contextmanager
def open_plain(disc):
    """Read a plain image front to back, even straight out of its archive."""
    if disc.format != 'iso':
        raise ValueError('Unpack a compressed image before reading it')
    if disc.archive:
        with _open_member(disc.path, disc.archive, disc.member) as stream:
            yield stream
    else:
        with open(disc.path, 'rb') as stream:
            yield stream


# --- What the setup windows ask -----------------------------------------------------

def identify(path):
    """Every usable disc in one file; raises DiscProblem when there is none."""
    path = Path(path).expanduser()
    try:
        size = path.stat().st_size
        with path.open('rb') as stream:
            start = stream.read(6)
            if start[:4] in (b'PK\x03\x04', b'PK\x05\x06', b'PK\x07\x08'):
                kind = 'zip'
            elif start == SEVEN_ZIP:
                kind = '7z'
            elif start[:4] == b'Rar!':
                raise DiscProblem('Smash Royale can’t open .rar files. Unpack it first, then use the disc image inside.')
            else:
                image, header = disc_header(_file_reader(stream))
                return [Disc(judge(header, image, size), str(path), image, size=size)]
        found, problem = [], None
        for name, length, _ in _archive_members(path, kind):
            try:
                with _open_member(path, kind, name) as stream:
                    image, header = disc_header(_stream_reader(stream))
                found.append(Disc(judge(header, image, length), str(path), image, kind, name, length))
            except DiscProblem as error:
                problem = problem or error
        if not found:
            raise problem
        return found
    except DiscProblem:
        raise
    except PermissionError as error:
        raise DiscProblem('Smash Royale isn’t allowed to read this file. Move it to your Downloads folder and try again.') from error
    except (zipfile.BadZipFile, NotImplementedError, EOFError, RuntimeError, zlib.error) as error:
        raise DiscProblem('This archive is damaged or uses an unusual format. Unpack it first, then use the disc image inside.') from error
    except OSError as error:
        raise DiscProblem('This file can’t be read. If it’s on an external drive or in the cloud, copy it to this computer first.') from error


def survey(paths):
    """Sort dropped files and folders into discs, with a message for the rest."""
    discs, problems = {}, []
    for value in paths:
        path = Path(value).expanduser()
        files, folder = [path], path.is_dir()
        if folder:
            files = []
            for root, names, entries in os.walk(path):
                names[:] = sorted(n for n in names if not n.startswith('.'))
                if len(Path(root).relative_to(path).parts) >= 3:
                    names[:] = []
                files += [Path(root) / n for n in sorted(entries) if not n.startswith('.') and Path(n).suffix.lower() in IMAGES + ARCHIVES]
                if len(files) >= 200:
                    break
        matched = False
        for file in files:
            try:
                for disc in identify(file):
                    matched = True
                    current = discs.get(disc.game)
                    # Prefer the copy that needs the least work.
                    if current is None or (not folder) or (current.needs_unpacking() and not disc.needs_unpacking()):
                        discs[disc.game] = disc
            except DiscProblem as error:
                if not folder:
                    problems.append(dict(path=str(file), name=file.name, message=str(error)))
        if folder and not matched:
            problems.append(dict(path=str(path), name=path.name, message=f'No usable copy of Melee or Sunshine in “{path.name}”.'))
    return dict(discs={key: disc.report() for key, disc in discs.items()}, problems=problems)


def choose(path, game):
    """The disc for one game in a file the player picked earlier."""
    discs = identify(path)
    for disc in discs:
        if disc.game == game:
            return disc
    raise DiscProblem(f'This is {GAMES[discs[0].game].title}, not {GAMES[game].title}.')


# --- Unpacking during import --------------------------------------------------------

def space_needed(discs):
    """Temporary bytes used while turning these discs into plain images."""
    return sum((disc.size if disc.archive else 0) + DISC_SIZE for disc in discs if disc.format != 'iso')


def unpack(disc, directory, engine=None, progress=lambda fraction: None):
    """A plain image of this disc: the player's own file whenever it already is one."""
    path = Path(disc.path)
    steps = bool(disc.archive) + (disc.format != 'iso')
    done = 0
    if disc.archive:
        target = Path(directory) / f'{disc.game}.{disc.format}'
        _extract(disc, target, lambda f: progress(f / steps))
        path, done = target, 1
    if disc.format != 'iso':
        target = Path(directory) / f'{disc.game}-disc.iso'
        _convert(path, target, engine, lambda f: progress((done + f) / steps))
        if disc.archive:
            path.unlink()
        path = target
    return path


def _extract(disc, target, progress):
    written = 0
    with _open_member(disc.path, disc.archive, disc.member) as stream, target.open('wb') as output:
        while block := stream.read(1 << 22):
            output.write(block)
            written += len(block)
            progress(min(1, written / max(1, disc.size)))
    if written != disc.size:
        raise DiscProblem(f'“{Path(disc.path).name}” is damaged or incomplete. Copy or download it again.')


def _convert(source, target, engine, progress):
    """The game engine reads compressed images with the nod library; reuse it here."""
    if engine is None:
        from player_play import binary_path
        engine = binary_path()
    from player_paths import engine_environment
    log = []
    with subprocess.Popen([str(engine), '--convert-disc', str(source), str(target)], env=engine_environment(),
                          stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                          encoding='utf-8', errors='replace') as child:
        try:
            for line in child.stdout:
                if match := re.match(r'M3D DISC PROGRESS (\d+)', line):
                    progress(int(match[1]) / 100)
                else:
                    log.append(line)
        except BaseException:
            child.kill()
            raise
    print(''.join(log[-20:]), end='', flush=True)
    if child.returncode == 3:
        raise DiscProblem(f'“{Path(source).name}” is damaged or incomplete. Copy or download it again.')
    if child.returncode == 4:
        raise DiscProblem('There isn’t enough free space to unpack this disc image.')
    if child.returncode or 'M3D DISC DONE' not in ''.join(log):
        raise RuntimeError(f'The disc converter stopped (code {child.returncode}). See the log for details.')
