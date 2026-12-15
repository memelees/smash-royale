"""Map pictures: taken once by the hidden game, with a plain tile until then."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import player_pictures as pictures

ENGINE = '''
import os, pathlib, sys
assert os.environ['MELEE_OFFSCREEN'] == '1' and 'MUSIC' not in os.environ
key = os.environ['MELEE3D_NATIVE_SUNSHINE_MAP']
print('map', key)
if key in {broken!r}:
    sys.exit(7)
pathlib.Path(os.environ['MELEE3D_NATIVE_STAGE_PHOTO']).write_bytes({header!r} + key.encode()[:1] * (256 * 160 * 4))
'''


class PictureTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def take(self, *broken, **options):
        script = ENGINE.format(broken=set(broken) or {''}, header=pictures.HEADER)
        (self.root / 'logs').mkdir(exist_ok=True)
        with patch('player_paths.game_command', return_value=[sys.executable, '-c', script]), patch('builtins.print'), \
                patch('player_play.environment', side_effect=lambda *a, **k: dict(__import__('os').environ, **({'MUSIC': '1'} if a[1]['music'] else {}))):
            return pictures.take_missing(self.root, dict(melee_path='disc', music=True), binary=Path('engine'), logs=self.root / 'logs', **options)

    def test_each_map_gets_its_own_picture_once(self):
        self.assertEqual(self.take(), {})
        for key in pictures.MAPS:
            path = pictures.picture(self.root, key)
            self.assertEqual(path, pictures.picture_path(self.root, key))
            self.assertEqual(path.read_bytes()[-1:], key.encode()[:1])
            self.assertIn('map ' + key, (self.root / f'logs/picture-{key}.log').read_text())
        with patch('player_pictures.take', side_effect=AssertionError('already taken')):
            self.assertEqual(self.take(), {})
        self.assertEqual({p.name for p in self.root.iterdir()}, {'logs', 'pictures'})

    def test_one_broken_map_gets_a_plain_tile(self):
        self.assertEqual(list(self.take('castle')), ['castle'])
        path = pictures.picture(self.root, 'castle')
        self.assertEqual(path.name, 'castle-plain.b3t')
        self.assertTrue(pictures.valid(path))
        self.assertEqual(list(self.take()), [])  # A later run fills the gap.
        self.assertEqual(pictures.picture(self.root, 'castle').name, f'castle-{pictures.VERSION}.b3t')

    def test_no_picture_at_all_means_the_game_cannot_start(self):
        with self.assertRaisesRegex(pictures.GameStartError, 'code 7'):
            self.take(*pictures.MAPS)

    def test_plain_tiles_differ_and_are_complete(self):
        self.assertEqual(len({pictures.plain(key) for key in pictures.MAPS}), len(pictures.MAPS))
        for key in pictures.MAPS:
            self.assertTrue(pictures.valid(pictures.picture(self.root, key)))

    def test_damaged_pictures_are_not_shown(self):
        path = pictures.picture(self.root, 'delfino')
        good = path.read_bytes()
        for data in (b'', good[:-1], good + b'x', b'XXXX' + good[4:]):
            path.write_bytes(data)
            self.assertFalse(pictures.valid(path))
        self.assertTrue(pictures.valid(pictures.picture(self.root, 'delfino')))

    def test_every_map_in_the_game_has_a_picture(self):
        from player_sunshine import MAPS
        self.assertEqual(set(pictures.MAPS), {'delfino', 'castle', *MAPS})


if __name__ == '__main__':
    unittest.main()
