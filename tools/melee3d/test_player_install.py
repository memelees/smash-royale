"""Importing both discs: nothing half-finished, nothing left behind, no need for the originals later."""
import contextlib
import hashlib
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

import player_install as installer
from player_discs import DISC_SIZE, Disc, DiscProblem


def disc_image(name='example.txt', code=b'GALE01'):
    """A tiny but well-formed GameCube disc with one executable and one file."""
    data = bytearray(0x3000)
    data[:6], data[0x1c:0x20] = code, bytes.fromhex('c2339f3d')
    table = struct.pack('>III', 0x1000000, 0, 2) + struct.pack('>III', 0, 0x2800, 5) + name.encode() + b'\0'
    struct.pack_into('>III', data, 0x420, 0x2000, 0x2400, len(table))
    struct.pack_into('>I', data, 0x2000, 0x100)
    struct.pack_into('>I', data, 0x2090, 4)
    data[0x2100:0x2104], data[0x2400:0x2400 + len(table)], data[0x2800:0x2805] = b'code', table, b'hello'
    return data


class InstallTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()

    def sealed(self, name='installed'):
        """A finished import, made the way the importer itself finishes one."""
        stage = self.root / 'work/installation'
        (stage / 'runtime').mkdir(parents=True)
        (stage / installer.RUNTIME_DISC).write_bytes(b'melee')
        (stage / 'akaneia').mkdir()
        (stage / 'akaneia/asset.dat').write_bytes(b'asset')
        (stage / 'report.json').write_text(json.dumps({'made in': str(stage / 'akaneia')}))
        target = self.root / name
        installer.seal(stage, target, music=False)
        stage.rename(target)
        return target

    # Finished imports

    def test_later_starts_check_quickly_and_survive_a_moved_folder(self):
        game = self.sealed()
        self.assertEqual(json.loads((game / 'report.json').read_text()), {'made in': str(game / 'akaneia')})
        moved = self.root / 'Game with spaces 日本語'
        game.rename(moved)
        with patch('player_install.sha', wraps=installer.sha) as hashing:
            metadata = installer.ready_install(moved)
        self.assertEqual(metadata['melee_path'], str(moved / installer.RUNTIME_DISC))
        # Unchanged files are recognised without reading them all again.
        self.assertEqual([Path(call.args[0]).name for call in hashing.call_args_list], [installer.MARKER])

    def test_missing_changed_and_foreign_files_ask_for_the_discs_again(self):
        for change in ('missing', 'changed', 'link'):
            with self.subTest(change):
                game = self.sealed(change)
                asset = game / 'akaneia/asset.dat'
                asset.unlink()
                if change == 'changed':
                    asset.write_bytes(b'other')
                elif change == 'link':
                    asset.symlink_to('/etc/hosts')
                with self.assertRaisesRegex(installer.DamagedInstall, 'asset.dat') as caught:
                    installer.ready_install(game)
                self.assertEqual(caught.exception.recovery, 'discs')

    def test_unreadable_or_older_import_asks_for_the_discs_again(self):
        game = self.sealed()
        marker = game / installer.MARKER
        for text in ('', '[broken', json.dumps(dict(json.loads(marker.read_text()), version=1))):
            marker.write_text(text)
            with self.assertRaises(installer.DamagedInstall):
                installer.ready_install(game)

    def test_paths_in_reports_follow_the_folder_on_windows_too(self):
        document = self.root / 'report.json'
        old, new = r'C:\Users\Épreuve\staging', r'C:\Users\Épreuve\Game'
        value = dict(paths=[old + r'\map', {'source': old + r'\ゲーム.bin'}], count=32, ready=True, unrelated=r'D:\original.iso')
        for ascii_only in (False, True):
            document.write_text(json.dumps(value, ensure_ascii=ascii_only), encoding='utf-8')
            installer.relocate_json_paths(document, old, new)
            self.assertEqual(json.loads(document.read_text(encoding='utf-8')),
                             dict(value, paths=[new + r'\map', {'source': new + r'\ゲーム.bin'}]))

    def test_cancelled_worker_only_loses_its_own_work(self):
        own, other = (self.root / f'{installer.STAGING}{number}-x' for number in (1234, 9999))
        for folder in (own, other):
            folder.mkdir()
            (folder / 'partial').write_bytes(b'partial')
        link = self.root / f'{installer.STAGING}1234-link'
        link.symlink_to(other, target_is_directory=True)
        installer.cleanup_cancelled_import(self.root / 'new-game', 1234)
        self.assertFalse(own.exists())
        self.assertTrue((other / 'partial').is_file())
        self.assertTrue(link.is_symlink())

    # Importing

    @contextlib.contextmanager
    def converters(self, free=10 * 1024**3, compile_scene=None):
        """The real import with stand-ins for every step that needs a real disc."""
        def choose(path, key):
            return Disc(key, str(path), 'iso', size=DISC_SIZE)

        def save_melee(disc, target, scratch, engine, progress):
            target.parent.mkdir(parents=True)
            target.write_bytes(b'melee')

        def apply_patch(source, archive, target, progress):
            target.write_bytes(b'patched')
            return target

        def extract_gamecube(source, target, progress):
            (target / 'files').mkdir(parents=True)
            (target / 'files/IfAll.usd').write_bytes(b'hud')

        def extract(source, cache, wanted, progress):
            cache.mkdir()
            (cache / 'scene').write_bytes(b'scene')
            return dict(extracted=[])

        def convert(stage, cache, key, contract):
            (cache / key).write_bytes(key.encode())
        steps = []
        with patch.multiple('player_install', choose=choose, save_melee=save_melee, apply_patch=apply_patch, check_archive=lambda path: path,
                            extract_gamecube=extract_gamecube, menu_files=lambda stage: None, extract=extract), \
                patch('player_install.shutil.disk_usage', return_value=type('Usage', (), dict(free=free))()), \
                patch('player_castle.bank'), patch('player_castle.mount'), patch('player_sunshine.convert_map', side_effect=convert), \
                patch('sunshine_compile.compile_scene', side_effect=compile_scene):
            yield lambda target: installer.prepare_install('Melee.iso', 'Sunshine.iso', target, patch='Akaneia.7z', music=False,
                                                           progress=lambda value, message: steps.append((value, message)))
        self.steps = steps

    def test_import_appears_only_when_every_step_worked(self):
        target = self.root / 'game data'
        with self.converters(compile_scene=OSError('conversion failed')) as run:
            with self.assertRaisesRegex(OSError, 'conversion failed'):
                run(target)
        self.assertEqual(list(self.root.iterdir()), [])
        with self.converters() as run:
            run(target)
        self.assertEqual(list(self.root.iterdir()), [target])
        metadata = installer.ready_install(target)
        self.assertEqual(metadata['version'], 2)
        self.assertLessEqual({'runtime/melee.iso', 'akaneia/files/IfAll.usd', 'sunshine/bianco', 'sunshine/sirena', 'sunshine/pianta'},
                             set(metadata['files']))
        values = [value for value, _ in self.steps]
        self.assertEqual(values, sorted(values), 'The progress bar must never go backwards')
        self.assertEqual(self.steps[-1], (100, 'Your games are ready'))

    def test_full_disk_is_noticed_before_anything_is_written(self):
        with self.converters(free=3 * 10**9) as run:
            with self.assertRaisesRegex(ValueError, r'needs 7 GB of free space, and this disk has 3 GB'):
                run(self.root / 'game data')
        self.assertEqual(list(self.root.iterdir()), [])

    def test_existing_folder_and_program_folder_are_never_used(self):
        with self.assertRaisesRegex(ValueError, 'already exists'):
            installer.external_destination(self.root)
        with self.assertRaisesRegex(ValueError, 'outside the Smash Royale program folder'):
            installer.external_destination(installer.ROOT / 'build/game-data')

    def test_wrong_discs_stop_before_anything_is_written(self):
        sunshine = self.root / 'a.iso'
        sunshine.write_bytes(disc_image(code=b'GMSE01'))
        with self.assertRaisesRegex(DiscProblem, 'This is Super Mario Sunshine, not Super Smash Bros. Melee'):
            installer.prepare_install(sunshine, sunshine, self.root / 'game data')
        self.assertEqual(list(self.root.iterdir()), [sunshine])

    def test_melee_copy_is_checked_in_full(self):
        source = self.root / 'melee.iso'
        source.write_bytes(b'x' * 5000)
        disc = Disc('melee', str(source), 'iso', size=5000)
        with self.assertRaisesRegex(DiscProblem, 'damaged or has been modified'):
            installer.save_melee(disc, self.root / 'bad/melee.iso', self.root)
        with patch('player_install.BASE_MD5', hashlib.md5(b'x' * 5000).hexdigest()):
            installer.save_melee(disc, self.root / 'good/melee.iso', self.root)
        self.assertEqual((self.root / 'good/melee.iso').read_bytes(), source.read_bytes())

    def test_disc_files_and_executable_are_extracted(self):
        source = self.root / 'source.iso'
        source.write_bytes(disc_image())
        installer.extract_gamecube(source, self.root / 'extracted')
        self.assertEqual((self.root / 'extracted/files/example.txt').read_bytes(), b'hello')
        self.assertEqual((self.root / 'extracted/sys/main.dol').read_bytes()[-4:], b'code')
        source.write_bytes(disc_image('../escape'))
        with self.assertRaises(ValueError):
            installer.extract_gamecube(source, self.root / 'escaped')
        self.assertFalse((self.root / 'escaped').exists())

    def test_packaged_importer_never_writes_into_the_app(self):
        from sunshine_extract import extract
        bundle = self.root / 'Smash Royale/_internal'
        bundle.mkdir(parents=True)
        image = self.root / 'Sunshine.iso'
        image.write_bytes(disc_image(code=b'GMSE01'))
        disc = Disc('sunshine', str(image), 'iso', size=0x3000)
        with patch.object(sys, 'frozen', True, create=True), patch.object(sys, '_MEIPASS', str(bundle), create=True), \
                patch('sunshine_extract.__file__', str(bundle / 'sunshine_extract.py')):
            extract(disc, self.root / 'game-data/sunshine', ['example.txt'])
            self.assertEqual((self.root / 'game-data/sunshine/disc/example.txt').read_bytes(), b'hello')
            with self.assertRaises(ValueError):
                extract(disc, bundle / 'payload/data', ['example.txt'])


if __name__ == '__main__':
    unittest.main()
