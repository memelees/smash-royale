"""Preparing shaders: wait as long as it makes progress, notice when it doesn't."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from player_graphics import prepare_graphics


class GraphicsTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.profile = Path(temporary.name)
        self.messages = []

    def run_engine(self, script, **options):
        with patch('player_paths.game_command', return_value=[sys.executable, '-c', script]):
            prepare_graphics(Path('engine'), dict(os.environ, MELEE_EXIT_AFTER_FRAMES='120'), self.profile,
                             lambda value, message: self.messages.append((value, message)), **options)

    def test_reports_progress_and_keeps_the_log(self):
        self.run_engine('''import os, time
assert os.environ['MELEE_PREPARE_GRAPHICS'] == '1' and 'MELEE_EXIT_AFTER_FRAMES' not in os.environ
for pending in (4, 2, 1):
    print(f'M3D GRAPHICS PREPARE pending={pending} total=4', flush=True); time.sleep(.15)
print('M3D GRAPHICS READY pending=0')''')
        self.assertEqual(self.messages[0], (5, 'Preparing graphics…'))
        self.assertIn((37.5, 'Preparing graphics for this computer… 50%'), self.messages)
        self.assertEqual(self.messages[-1], (70, 'Graphics are ready'))
        self.assertIn('READY pending=0', (self.profile / 'graphics-prepare.log').read_text())

    def test_unfinished_or_failed_runs_are_errors(self):
        for script in ('print("M3D GRAPHICS PREPARE pending=3 total=4")', 'print("M3D GRAPHICS READY pending=0"); raise SystemExit(1)'):
            with self.assertRaisesRegex(RuntimeError, 'Preparing graphics failed'):
                self.run_engine(script)

    def test_slow_progress_is_fine_but_none_is_not(self):
        self.run_engine('''import time
for pending in range(5, 0, -1):
    print(f'M3D GRAPHICS PREPARE pending={pending} total=5', flush=True); time.sleep(.6)
print('M3D GRAPHICS READY pending=0')''', stall=2)
        with self.assertRaisesRegex(TimeoutError, 'stopped making progress'):
            self.run_engine('import time; time.sleep(30)', stall=.3)


if __name__ == '__main__':
    unittest.main()
