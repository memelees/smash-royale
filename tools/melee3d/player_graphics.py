"""Package the pinned upstream pipeline descriptors, never a user's GPU cache."""
import gzip
import hashlib
import os
import re
import subprocess
import time


SEED_NAME = 'initial_pipeline_cache.db'
UPSTREAM_REVISION = '0cc24fee6b8e7dd7a9233daa126829d374fe1f40'
ARCHIVE_SHA256 = '2f71e52170a0ea669ac55ac454d06ca705224f48f7dde9b2141b2dbfd879f8b3'
SEED_SHA256 = '61bca55d2b1c299dba9775f0261f64334732df0b459e58b33735d5898038a080'


def validate_seed(path):
    if path.is_symlink() or hashlib.sha256(path.read_bytes()).hexdigest() != SEED_SHA256:
        raise ValueError('Unexpected initial pipeline cache; only the pinned upstream seed may be packaged')
    return SEED_SHA256


def install_seed(source, resources):
    archive = (source / 'tools' / (SEED_NAME + '.gz')).read_bytes()
    if hashlib.sha256(archive).hexdigest() != ARCHIVE_SHA256:
        raise ValueError('Upstream initial pipeline cache archive changed; review its provenance before packaging')
    data = gzip.decompress(archive)
    if hashlib.sha256(data).hexdigest() != SEED_SHA256:
        raise ValueError('Unexpected decompressed initial pipeline cache')
    target = resources / SEED_NAME
    target.write_bytes(data)
    validate_seed(target)
    return dict(source='melee-pc/tools/' + SEED_NAME + '.gz',
                upstream_revision=UPSTREAM_REVISION, archive_sha256=ARCHIVE_SHA256,
                sha256=SEED_SHA256, content='upstream graphics pipeline descriptors')


def prepare_graphics(binary, environment, profile, progress=lambda value, message: None, stall=180):
    """Compile every known shader for this computer's GPU before the first match.

    The time this takes depends on the GPU and its driver, so a slow computer
    is never cut off: only `stall` seconds without any progress count as stuck.
    """
    from player_paths import NewLines, game_command
    profile.mkdir(parents=True, exist_ok=True)
    log_path = profile / 'graphics-prepare.log'
    env = dict(environment, MELEE_PREPARE_GRAPHICS='1')
    env.setdefault('MELEE_PIPELINE_JOBS', str(max(1, min(16, (os.cpu_count() or 2) - 1))))
    # This run never loads a map, counts test frames or takes a picture.
    for key in ('MELEE_EXIT_AFTER_FRAMES', 'MELEE3D_NATIVE_STAGE_PHOTO'):
        env.pop(key, None)
    progress(5, 'Preparing graphics…')
    # A file instead of a pipe: the engine can't block on a full buffer, and
    # cancelling keeps working even if it stops writing.
    with log_path.open('w', encoding='utf-8') as stream:
        with subprocess.Popen(game_command(binary), cwd=profile, env=env, stdout=stream, stderr=subprocess.STDOUT) as child:
            log, deadline, best = NewLines(log_path), time.monotonic() + stall, None
            try:
                while child.poll() is None:
                    if time.monotonic() > deadline:
                        raise TimeoutError('Preparing graphics stopped making progress. Log: ' + str(log_path))
                    for line in log.read():
                        match = re.search(r'M3D GRAPHICS PREPARE pending=(\d+) total=(\d+)', line)
                        if match:
                            pending, total = map(int, match.groups())
                            if best is None or pending < best:
                                best, deadline = pending, time.monotonic() + stall
                            done = 1 - pending / max(1, total)
                            progress(min(70, max(5, 5 + 65 * done)), f'Preparing graphics for this computer… {100 * done:.0f}%')
                    time.sleep(.1)
            except BaseException:
                child.terminate()
                try:
                    child.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()
                raise
    if child.returncode or 'M3D GRAPHICS READY pending=0' not in log_path.read_text(encoding='utf-8', errors='replace'):
        raise RuntimeError('Preparing graphics failed. Log: ' + str(log_path))
    progress(70, 'Graphics are ready')
