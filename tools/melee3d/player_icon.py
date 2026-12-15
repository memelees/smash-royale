#!/usr/bin/env python3
"""Draw every icon and setup picture into assets/ with player_icon.c.

The results are kept in the repository, so packaging never has to draw them.
Run this on a Mac after changing the artwork.
"""
from pathlib import Path
import struct
import subprocess
import tempfile
import zlib

ASSETS = Path(__file__).resolve().parents[2] / 'assets'
SETUP_SIZES = {'coin': (48, 72, 84, 96, 126, 168, 252), 'empty': (84, 126, 168, 252), 'melee': (84, 126, 168, 252), 'sunshine': (84, 126, 168, 252)}


def png(rgba, size):
    def chunk(kind, data):
        return struct.pack('>I', len(data)) + kind + data + struct.pack('>I', zlib.crc32(kind + data))
    rows = b''.join(b'\0' + rgba[y * size * 4:(y + 1) * size * 4] for y in range(size))
    return (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', size, size, 8, 6, 0, 0, 0))
            + chunk(b'IDAT', zlib.compress(rows, 9)) + chunk(b'IEND', b''))


def ico(images):
    """A Windows icon: every size as a PNG."""
    offset, entries = 6 + 16 * len(images), b''
    for size, data in images:
        entries += struct.pack('<BBBBHHII', size % 256, size % 256, 0, 0, 1, 32, len(data), offset)
        offset += len(data)
    return struct.pack('<HHH', 0, 1, len(images)) + entries + b''.join(data for _, data in images)


def main():
    (ASSETS / 'setup').mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        program = work / 'icon'
        subprocess.run(['clang', '-O3', '-ffast-math', '-o', str(program), str(Path(__file__).with_suffix('.c')), '-lm'], check=True)

        def draw(size, kind):
            return subprocess.check_output([str(program), str(size), kind])
        iconset = work / 'SmashRoyale.iconset'
        iconset.mkdir()
        for size in (16, 32, 128, 256, 512):
            (iconset / f'icon_{size}x{size}.png').write_bytes(png(draw(size, 'tile'), size))
            (iconset / f'icon_{size}x{size}@2x.png').write_bytes(png(draw(size * 2, 'tile'), size * 2))
        subprocess.run(['iconutil', '-c', 'icns', str(iconset), '-o', str(ASSETS / 'SmashRoyale.icns')], check=True)
        (ASSETS / 'icon.png').write_bytes((iconset / 'icon_256x256@2x.png').read_bytes())
        (ASSETS / 'SmashRoyale.ico').write_bytes(ico([(s, png(draw(s, 'coin'), s)) for s in (16, 20, 24, 32, 40, 48, 64, 128, 256)]))
        for platform, kind in (('mac', 'tile'), ('windows', 'coin')):
            (ASSETS / f'icon-{platform}.rgba').write_bytes(struct.pack('<2I', 256, 256) + draw(256, kind))
        for kind, sizes in SETUP_SIZES.items():
            for size in sizes:
                (ASSETS / 'setup' / f'{kind}-{size}.png').write_bytes(png(draw(size, kind), size))


if __name__ == '__main__':
    main()
