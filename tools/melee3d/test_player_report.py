"""The problem report is posted in public, so it must not say who sent it or hold game files."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from player_report import redactor, save_report

NAMES = dict(user='player_one', host='players-laptop.local')


class ReportTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        for change in (patch('player_report.getpass.getuser', return_value=NAMES['user']),
                       patch('player_report.socket.gethostname', return_value=NAMES['host'])):
            change.start()
            self.addCleanup(change.stop)

    def test_people_folders_rooms_and_addresses_are_replaced(self):
        home = Path.home() / 'Library/Application Support/Smash Royale'
        redact = redactor(home)
        for text, wanted in {
            f'open {home}/logs/a.log': 'open <data>/logs/a.log',
            f'cd {Path.home()}/Desktop': 'cd <home>/Desktop',
            'Hello Player_One on PLAYERS-LAPTOP.local': 'Hello <user> on <computer>',
            'reading /Volumes/My Disk/Old Games/Melee.iso': 'reading <folder>/Melee.iso',
            r'reading D:\Family Photos\Games\Sunshine.rvz now': 'reading <folder>/Sunshine.rvz now',
            'join smashroyale://abc123/def?x=1 now': 'join smashroyale://<code> now',
            'connected to 192.168.1.20:51234, waiting': 'connected to <address>:51234, waiting',
            'bound 127.0.0.1:5000 version 1.2.3.4x': 'bound 127.0.0.1:5000 version 1.2.3.4x',
        }.items():
            self.assertEqual(redact(text), wanted)

    def test_windows_folders_inside_json_are_replaced(self):
        with patch('player_report.Path.home', return_value=Path(r'C:\Users\player_one')):
            redact = redactor(Path(r'C:\Users\player_one\AppData\Local\Smash Royale'))
        text = json.dumps({'log': r'C:\Users\player_one\AppData\Local\Smash Royale\logs\a.log'})
        self.assertNotIn('player_one', redact(text))
        self.assertIn('<data>', redact(text))

    def test_report_has_recent_logs_and_no_game_files(self):
        home = self.root / 'data'
        (home / 'logs').mkdir(parents=True)
        (home / 'profiles/offline').mkdir(parents=True)
        installation = home / 'installations/game-0123456789ab'
        (installation / 'runtime').mkdir(parents=True)
        (installation / 'runtime/melee.iso').write_bytes(b'disc')
        (installation / 'player-install.json').write_text('{}')
        (home / 'launcher.json').write_text(json.dumps(dict(installation=str(installation), nickname='Somebody')))
        (home / 'logs/one.log').write_text(f'{home} player_one\n' + 'x' * 500_000 + '\nlast line')
        (home / 'logs/one.job.json').write_text('{"melee": "/private"}')
        (home / 'profiles/offline/stdout.txt').write_text('engine output')
        for time, text in (('1700', 'an older match'), ('1800', 'the last match')):
            seat = home / f'installations/multiplayer/multiplayer/{time}-ab/player-0'
            (seat / 'music').mkdir(parents=True)
            (seat / 'stdout.txt').write_text(text)
            (seat / 'music/delfino_plaza.wav').write_bytes(b'music')
        path = save_report(home, self.root / 'report.zip')
        with zipfile.ZipFile(path) as archive:
            self.assertEqual(sorted(archive.namelist()), ['computer.json', 'logs/last-game-stdout.txt', 'logs/last-room-player-0-stdout.txt', 'logs/one.log'])
            everything = b''.join(archive.read(name) for name in archive.namelist()).decode()
            facts = json.loads(archive.read('computer.json'))
        self.assertTrue(everything.count('last line'))
        self.assertTrue(everything.count('the last match'))
        for private in ('player_one', 'Somebody', str(home)):
            self.assertNotIn(private, everything)
        self.assertTrue(facts['imported'])
        self.assertLess(path.stat().st_size, 20_000)


if __name__ == '__main__':
    unittest.main()
