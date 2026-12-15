"""What may go into a package. Game files and personal files must never slip in."""
import gzip
import hashlib
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

import player_graphics as graphics
from native_compatibility import ROOT
from player_release import CONVERTER, WINDOWS_LIBRARIES, audit, copy_tools
from player_release_notices import NOTICES, components, unlisted, write_notices

TOOLS = ROOT / 'tools/melee3d'


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)

    def put(self, name, data=b'data'):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def test_game_files_and_personal_files_are_refused_anywhere(self):
        self.put('bin/melee')
        self.assertEqual(list(audit(self.root)), ['bin/melee'])
        for name in ('Melee.iso', 'bin/Melee.iso', 'bin/PlSn.dat', 'bin/resources/delfino.dlv', 'bin/resources/photo.png', 'assets/castle.png',
                     'assets/setup/photo.png', 'notices/report.json', 'tools/melee3d/player_launcher.py', 'tools/melee3d/delfino_plaza.wav',
                     'bin/resources/pipeline_cache.db', 'launcher.json', 'bin/ffmpeg', '.DS_Store'):
            with self.subTest(name):
                path = self.put(name)
                with self.assertRaisesRegex(ValueError, 'Unexpected file in a package'):
                    audit(self.root)
                path.unlink()
        path = self.put('bin/xdelta3', b'assert ' + str(Path.home()).encode() + b'/source.c')
        with self.assertRaisesRegex(ValueError, 'name of your home folder'):
            audit(self.root)
        path.unlink()
        (self.root / 'bin/7zz').symlink_to('/usr/bin/true')
        with self.assertRaisesRegex(ValueError, 'may not contain links'):
            audit(self.root)

    def test_only_the_engines_own_shader_list_is_accepted(self):
        data = b'known upstream pipeline descriptors'
        archive = gzip.compress(data)
        source, resources = self.root / 'engine', self.root / 'payload/bin/resources'
        (source / 'tools').mkdir(parents=True)
        resources.mkdir(parents=True)
        compressed = source / 'tools' / (graphics.SEED_NAME + '.gz')
        compressed.write_bytes(archive)
        with patch.object(graphics, 'ARCHIVE_SHA256', hashlib.sha256(archive).hexdigest()), \
                patch.object(graphics, 'SEED_SHA256', hashlib.sha256(data).hexdigest()):
            graphics.install_seed(source, resources)
            self.assertEqual(list(audit(self.root / 'payload')), ['bin/resources/' + graphics.SEED_NAME])
            # A player's own shader cache under that name is still refused.
            (resources / graphics.SEED_NAME).write_bytes(b'personal pipeline cache')
            with self.assertRaises(ValueError):
                audit(self.root / 'payload')
            (resources / graphics.SEED_NAME).unlink()
            compressed.write_bytes(gzip.compress(b'unreviewed replacement'))
            with self.assertRaises(ValueError):
                graphics.install_seed(source, resources)
            self.assertFalse((resources / graphics.SEED_NAME).exists())

    def test_every_source_file_the_converters_read_is_shipped(self):
        copy_tools(self.root, 'mac')
        shipped = {p.name for p in (self.root / 'tools/melee3d').iterdir()}
        for path in sorted(TOOLS.glob('*.py')):
            if path.name.startswith('test_'):
                continue
            named = set(re.findall(r"'([a-z_0-9]+\.py)'", path.read_text(encoding='utf-8')))
            self.assertLessEqual(named, shipped, f'{path.name} reads files that the packages leave out')
        self.assertFalse(any(name.startswith('test_') or not CONVERTER.fullmatch(name) for name in shipped))

    def test_setup_pictures_for_every_display_are_shipped_on_windows(self):
        copy_tools(self.root, 'windows')
        names = {p.name for p in (self.root / 'assets/setup').iterdir()}
        self.assertLessEqual({f'{disc}-{size}.png' for disc in ('melee', 'sunshine', 'empty') for size in (84, 126, 168, 252)}, names)
        audit(self.root)

    def test_every_library_has_a_licence_notice(self):
        self.assertEqual(unlisted(['bin/melee.exe', 'bin/7zz.exe', 'bin/smssynth.exe', 'bin/xdelta3.exe'] + [f'bin/{n}' for n in WINDOWS_LIBRARIES], 'windows'), [])
        self.assertEqual(unlisted(['Contents/MacOS/melee', 'Contents/Frameworks/libnew.1.dylib'], 'mac'), ['libnew.1.dylib'])
        with self.assertRaisesRegex(ValueError, 'libnew.1.dylib'):
            write_notices(self.root / 'a', 'mac', ['Contents/Frameworks/libnew.1.dylib'])
        for platform in ('mac', 'windows'):
            write_notices(self.root / platform, platform, ['bin/smssynth'])
            text = (self.root / platform / 'Third-party notices.txt').read_text(encoding='utf-8')
            for part in components(platform):
                self.assertIn(part['name'], text)

    def test_every_licence_text_is_used(self):
        used = {text for part in json.loads((NOTICES / 'components.json').read_text())['components'] for text in part['texts']}
        self.assertEqual(used, {p.stem for p in (NOTICES / 'texts').glob('*.txt')})


if __name__ == '__main__':
    unittest.main()
