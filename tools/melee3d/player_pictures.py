"""Pictures of the maps for the stage menu, taken by the game itself during setup.

Nothing drawn from Nintendo's games ships with Smash Royale, so a fresh copy has
no pictures. Once the player's own discs are imported, setup runs the engine
hidden and muted, once per map, and keeps one frame of each. The first run also
proves that the game starts on this computer.
"""
import os
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

WIDTH, HEIGHT = 256, 160
HEADER = struct.pack('<4s2I', b'B3T1', WIDTH, HEIGHT)
VERSION = 1  # Raise this when a camera position changes; updates retake the pictures.
# Where the camera stands and looks, in game units (None: the engine's own view
# from the front), and the plain colours used until a picture exists: top of
# the sky, horizon, ground.
MAPS = {
    'delfino': ('Delfino Plaza', None, ((70, 150, 230), (190, 225, 245), (225, 195, 140))),
    'bianco': ('Bianco Hills', (-1150, 560, 650, -100, 220, -500), ((80, 160, 235), (200, 230, 240), (110, 165, 80))),
    'sirena': ('Sirena Beach', None, ((95, 70, 150), (245, 170, 120), (235, 205, 150))),
    'pianta': ('Pianta Village', (0, 900, 1500, 0, 0, 0), ((70, 140, 220), (185, 220, 235), (150, 115, 75))),
    'castle': ('Peach’s Castle', (700, 520, 900, 0, 40, -60), ((90, 150, 235), (215, 230, 245), (95, 160, 75))),
}


class GameStartError(RuntimeError):
    """The engine could not show a map on this computer."""


def valid(path):
    try:
        data = Path(path).read_bytes()
    except OSError:
        return False
    return len(data) == len(HEADER) + WIDTH * HEIGHT * 4 and data[:len(HEADER)] == HEADER


def picture_path(installation, key):
    return Path(installation) / 'pictures' / f'{key}-{VERSION}.b3t'


def publish(target, data):
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=target.parent, prefix='.picture-', delete=False) as stream:
        stream.write(data)
    os.replace(stream.name, target)
    return target


def plain(key):
    """Sky above ground in the map's colours, in the renderer's GX RGBA8 tiles."""
    sky, horizon, ground = MAPS[key][2]
    tiles = bytearray(HEADER)
    split = HEIGHT * 5 // 8
    for top in range(0, HEIGHT, 4):
        rows = []
        for y in range(top, top + 4):
            a, b, t = (sky, horizon, y / split) if y < split else (horizon, ground, min(1, (y - split) / 6 + .4))
            rows.append([round(p + (q - p) * t) for p, q in zip(a, b)])
        alpha_red = b''.join(bytes((255, r)) * 4 for r, _, _ in rows)
        green_blue = b''.join(bytes((g, b)) * 4 for _, g, b in rows)
        tiles += (alpha_red + green_blue) * (WIDTH // 4)
    return bytes(tiles)


def picture(installation, key):
    """The map's picture, or a plain tile until setup has taken one."""
    target = picture_path(installation, key)
    if valid(target):
        return target
    target = target.with_name(f'{key}-plain.b3t')
    return target if valid(target) else publish(target, plain(key))


def take(installation, metadata, key, *, binary, backend=None, graphics_cache=None, log=None, timeout=240):
    """Run the hidden engine on one map and keep a frame. Raises GameStartError."""
    from player_paths import game_command
    from player_play import environment
    installation = Path(installation)
    target = picture_path(installation, key)
    with tempfile.TemporaryDirectory(prefix='.picture-', dir=installation) as temporary:
        profile = Path(temporary)
        output = profile / 'picture.b3t'
        # Two computer fighters, no items and no music: the map is the subject.
        env = environment(installation, dict(metadata, music=False), profile, 2, 'sonic', 'battle', 'off', cpu_only=True)
        env.update(MELEE_OFFSCREEN='1', MELEE3D_NATIVE_SUNSHINE_MAP=key, MELEE3D_NATIVE_STAGE_PHOTO=str(output),
                   MELEE_EXIT_AFTER_FRAMES='3600', MELEE_WINDOW_TITLE='Smash Royale')
        if key == 'castle':
            env['MELEE_DEBUG_VS_STAGE'] = '4'  # Melee's own stage, not a Sunshine scene.
        if graphics_cache:
            env['MELEE_CACHE_DIR'] = str(graphics_cache)
        if backend:
            env['MELEE_BACKEND'] = backend
        if camera := MAPS[key][1]:
            env['MELEE3D_NATIVE_PHOTO_CAMERA'] = ','.join(map(str, camera))
        report = profile / 'stdout.txt'
        try:
            with report.open('w') as stream:
                code = subprocess.run(game_command(binary, metadata['melee_path']), cwd=profile, env=env,
                                      stdout=stream, stderr=subprocess.STDOUT, timeout=timeout).returncode
        except subprocess.TimeoutExpired:
            code = 'no answer'
        finally:
            if log:
                shutil.copyfile(report, log)
        if code or not valid(output):
            raise GameStartError(f'{MAPS[key][0]}: the game stopped (code {code})')
        return publish(target, output.read_bytes())


def take_missing(installation, metadata, *, progress=lambda fraction, message: None, logs=None, **options):
    """Take every picture that isn't there yet. One bad map never stops setup."""
    wanted = [key for key in MAPS if not valid(picture_path(installation, key))]
    problems = {}
    for number, key in enumerate(wanted):
        progress(number / len(wanted), f'Taking a picture of {MAPS[key][0]}…')
        try:
            take(installation, metadata, key, log=Path(logs) / f'picture-{key}.log' if logs else None, **options)
        except GameStartError as error:
            print('Picture not taken.', error, flush=True)
            problems[key] = str(error)
    progress(1, 'The maps are ready')
    if wanted and len(problems) == len(wanted):
        raise GameStartError(problems[wanted[0]])
    return problems
