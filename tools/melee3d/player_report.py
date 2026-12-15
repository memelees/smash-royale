"""One small zip with everything needed to look into a problem, and nothing private.

It holds recent logs and a few facts about the computer. Game files never go
in, and names of people and folders are replaced before anything is written.
"""
import getpass
import json
import os
from pathlib import Path
import platform
import re
import socket
import subprocess
import sys
import time
import zipfile

from player_paths import installed_game

LOG_LIMIT = 400_000
ROOM_CODE = re.compile(r'(smashroyale://)[^\s"\']+')
ADDRESS = re.compile(r'\b(?!127\.|0\.0\.0\.0)\d{1,3}(?:\.\d{1,3}){3}(?=[:/\s"\',)\]]|$)')


def redactor(home):
    """Replace this player's folders, account name and computer name."""
    words = {}
    for path, name in ((Path(home), '<data>'), (Path.home(), '<home>')):
        for text in (str(path), path.as_posix(), str(path).replace('\\', '\\\\')):
            words[text] = name
    for text, name in ((getpass.getuser(), '<user>'), (socket.gethostname(), '<computer>'), (socket.gethostname().split('.')[0], '<computer>')):
        if len(text) >= 3:
            words.setdefault(text, name)
    pattern = re.compile('|'.join(re.escape(w) for w in sorted(words, key=len, reverse=True)), re.I)
    lower = {k.lower(): v for k, v in words.items()}

    def redact(text):
        text = pattern.sub(lambda m: lower[m[0].lower()], text)
        # A chosen disc can sit in any folder; its name is enough.
        text = re.sub(r'(?:/Volumes|/media|/mnt|[A-Za-z]:)(?:[\\/]+[^\\/:*?"<>|\r\n]+)*[\\/]+(?=[^\\/:*?"<>|\r\n]+\.(?:iso|gcm|rvz|gcz|ciso|cso|wia|wbfs|tgc|zip|7z)\b)', '<folder>/', text, flags=re.I)
        return ADDRESS.sub('<address>', ROOM_CODE.sub(r'\1<code>', text))
    return redact


def facts(home):
    from player_launcher import load_settings
    from player_release_metadata import BUILD, VERSION
    import shutil
    settings = load_settings(Path(home) / 'launcher.json')
    installation = Path(settings.get('installation') or Path(home) / 'game-data')
    value = dict(app=f'{VERSION} (build {BUILD})', packaged=bool(getattr(sys, 'frozen', False)), system=platform.platform(),
                 processor=platform.processor() or platform.machine(), threads=os.cpu_count(),
                 renderer=settings.get('renderer', 'default'), imported=(installation / 'player-install.json').is_file(),
                 pictures=sorted(p.name for p in (installation / 'pictures').glob('*')) if installation.is_dir() else [])
    try:
        value['free_space_gb'] = round(shutil.disk_usage(home).free / 1e9, 1)
        if sys.platform == 'darwin':
            value['processor'] = subprocess.check_output(['/usr/sbin/sysctl', '-n', 'machdep.cpu.brand_string'], text=True).strip()
            value['memory_gb'] = round(int(subprocess.check_output(['/usr/sbin/sysctl', '-n', 'hw.memsize'], text=True)) / 2**30)
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    return value


def save_report(home, target=None):
    """Write the report to the Desktop (or `target`) and return its path."""
    home = Path(home)
    if target is None:
        desktop = Path.home() / 'Desktop'
        folder = desktop if desktop.is_dir() else Path.home()
        target = folder / time.strftime('Smash Royale problem report %Y-%m-%d %H.%M.%S.zip')
    target = Path(target)
    redact = redactor(home)
    logs = [p for p in (home / 'logs').glob('*') if p.suffix in ('.log', '.txt') or p.name.endswith('.result.json')]
    logs = sorted(logs, key=lambda p: p.stat().st_mtime)[-16:]
    logs += [p for name in ('stdout.txt', 'game.log', 'graphics-prepare.log') if (p := home / 'profiles/offline' / name).is_file()]
    matches = (installed_game(home).parent / 'multiplayer/multiplayer').glob('*')
    match = max((p for p in matches if p.is_dir()), key=lambda p: p.name, default=None)
    if match:
        logs += sorted(p for p in match.rglob('*') if p.suffix in ('.txt', '.log', '.json'))
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as archive:
        archive.writestr('computer.json', redact(json.dumps(facts(home), indent=2)) + '\n')
        for path in logs:
            text = path.read_bytes()[-LOG_LIMIT:].decode('utf-8', 'replace')
            name = ('last-room-' + '-'.join(path.relative_to(match).parts) if match and path.is_relative_to(match) else
                    path.name if path.parent.name == 'logs' else 'last-game-' + path.name)
            archive.writestr('logs/' + name, redact(text))
    return target
