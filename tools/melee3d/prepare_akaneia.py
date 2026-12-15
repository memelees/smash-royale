"""Download Akaneia 1.0.1 from its own release page and apply it to the player's Melee.

Smash Royale never redistributes Akaneia. Setup fetches the official builder,
checks it is exactly the expected file, and applies its patch on this computer.
A finished download is kept until the import succeeds, so a retry is quick.
"""
import hashlib
import os
from pathlib import Path
import shutil
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.request

VERSION = '1.0.1'
BASE_MD5 = '0e63d4223b01d9aba596259dc155a174'
PATCHED_MD5 = '63ea8e113e451c9369f17f7a49012412'
RELEASE_URL = 'https://github.com/akaneia/akaneia-build/releases/tag/1.0.1'
ARCHIVE = f'Akaneia.Builder.{VERSION}.7z'
ASSET_URL = 'https://github.com/akaneia/akaneia-build/releases/download/1.0.1/' + ARCHIVE
ARCHIVE_SIZE = 246177787
ARCHIVE_SHA256 = '7d46ce47b27272a369150cb105f4cb3b046b2e7790d233595ff4537ef442919f'
PATCH_MEMBER = 'Akaneia Builder/patch.xdelta'


def digest(path, algorithm='md5', progress=lambda fraction: None):
    result, size, done = hashlib.new(algorithm), Path(path).stat().st_size, 0
    with Path(path).open('rb') as stream:
        while block := stream.read(1 << 20):
            result.update(block)
            done += len(block)
            progress(done / size)
    return result.hexdigest()


def _system_trust():
    context = ssl.create_default_context()
    # A frozen Python has no OpenSSL installation of its own to fall back on.
    if sys.platform == 'darwin':
        context.load_verify_locations('/etc/ssl/cert.pem')
    return context


def _fetch(partial, progress):
    """One attempt, carrying on from whatever an earlier one already saved."""
    have = partial.stat().st_size if partial.exists() else 0
    if have == ARCHIVE_SIZE:
        return
    request = urllib.request.Request(ASSET_URL, headers={'Range': f'bytes={have}-'} if 0 < have < ARCHIVE_SIZE else {})
    with urllib.request.urlopen(request, timeout=30, context=_system_trust()) as response:
        resumed = response.status == 206
        with partial.open('ab' if resumed else 'wb') as output:
            done = have if resumed else 0
            while block := response.read(1 << 18):
                output.write(block)
                done += len(block)
                progress(done / ARCHIVE_SIZE)
    if partial.stat().st_size < ARCHIVE_SIZE:
        raise ConnectionError('The connection closed early')


def _fetch_with_windows(partial, progress):
    """Windows' own curl fetches missing root certificates and knows its proxies."""
    curl = Path(os.environ.get('SystemRoot', r'C:\Windows')) / 'System32/curl.exe'
    if not curl.is_file():
        raise FileNotFoundError(curl)
    partial.unlink(missing_ok=True)
    with subprocess.Popen([str(curl), '--location', '--fail', '--silent', '--show-error', '--retry', '3',
                           '--connect-timeout', '30', '--output', str(partial), ASSET_URL]) as child:
        try:
            while child.poll() is None:
                progress(partial.stat().st_size / ARCHIVE_SIZE if partial.exists() else 0)
                time.sleep(.25)
        except BaseException:
            child.kill()
            raise
    if child.returncode:
        raise ConnectionError(f'curl stopped with code {child.returncode}')


def download(directory, progress=lambda fraction: None):
    """The official builder archive, verified; downloads it when it isn't here yet."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    target, partial = directory / ARCHIVE, directory / (ARCHIVE + '.part')
    if target.is_file():
        if digest(target, 'sha256') == ARCHIVE_SHA256:
            return target
        target.unlink()
    problem = None
    for attempt in range(4):
        try:
            if attempt == 3 and sys.platform == 'win32':
                _fetch_with_windows(partial, progress)
            else:
                _fetch(partial, progress)
            if digest(partial, 'sha256') == ARCHIVE_SHA256:
                partial.replace(target)
                return target
            problem = 'the downloaded file was damaged'
            partial.unlink()
        except OSError as error:
            problem = getattr(error, 'reason', None) or error
            print('Akaneia download attempt', attempt + 1, 'failed:', problem, flush=True)
            if isinstance(error, urllib.error.HTTPError) and error.code == 416:
                partial.unlink(missing_ok=True)
            time.sleep(1 + attempt)
    raise RuntimeError('Couldn’t download Akaneia, the Melee expansion Smash Royale is built on. '
                       'Check your internet connection and try again, or download it yourself from '
                       f'{RELEASE_URL} and choose that file in setup. ({problem})')


def check_archive(path):
    """A builder archive the player downloaded by hand must be the same file."""
    path = Path(path)
    if not path.is_file() or path.stat().st_size != ARCHIVE_SIZE or digest(path, 'sha256') != ARCHIVE_SHA256:
        raise ValueError(f'This isn’t the Akaneia {VERSION} download. Choose the file named {ARCHIVE}.')
    return path


def apply_patch(melee, archive, target, progress=lambda fraction: None):
    """Write the patched disc; its checksum proves both inputs were right."""
    from player_discs import seven_zip
    melee, target = Path(melee), Path(target)
    xdelta = shutil.which('xdelta3')
    if not xdelta:
        raise RuntimeError('Smash Royale’s patch helper is missing. Install Smash Royale again.')
    target.parent.mkdir(parents=True, exist_ok=True)
    patch = target.with_suffix('.xdelta')
    with patch.open('wb') as output:
        subprocess.run([seven_zip(), 'x', '-so', str(archive), PATCH_MEMBER], stdout=output, stderr=subprocess.DEVNULL, check=True)
    size = melee.stat().st_size
    with subprocess.Popen([xdelta, '-d', '-f', '-s', str(melee), str(patch), str(target)]) as child:
        try:
            while child.poll() is None:
                progress(min(1, target.stat().st_size / size if target.exists() else 0) * .8)
                time.sleep(.2)
        except BaseException:
            child.kill()
            raise
    patch.unlink()
    if child.returncode or digest(target, progress=lambda f: progress(.8 + f * .2)) != PATCHED_MD5:
        raise RuntimeError('Akaneia couldn’t be applied to this Melee image. Run setup again; if it keeps happening, report the problem.')
    return target
