"""Putting the finished game in place: whole or not at all, and never over someone else's app."""
from contextlib import nullcontext
import json
import os
from pathlib import Path
import plistlib
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import player_deploy as deploy
from player_install import DamagedInstall
from player_pictures import GameStartError
from player_release_metadata import BUNDLE


def app(path, bundle=BUNDLE, **files):
    (path / 'Contents').mkdir(parents=True)
    (path / 'Contents/Info.plist').write_bytes(plistlib.dumps({'CFBundleIdentifier': bundle}))
    for name, text in files.items():
        (path / name).write_text(text)
    return path


class Folder(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()


class PublishTests(Folder):
    """On a Mac, with `ps` and `codesign` replaced by fixed answers."""

    def setUp(self):
        super().setUp()
        self.template = app(self.root / 'Setup/Smash Royale.app', new='complete')
        self.target = self.root / 'Applications/Smash Royale.app'
        self.running = ['']
        for change in (patch('player_deploy.sys.platform', 'darwin'), patch('builtins.print'),
                       patch('player_deploy.subprocess.check_output', side_effect=lambda *a, **k: self.running.pop(0) if len(self.running) > 1 else self.running[0])):
            change.start()
            self.addCleanup(change.stop)
        self.signature = patch('player_deploy.subprocess.run').start()
        self.addCleanup(patch.stopall)

    def beside(self):
        return sorted(p.name for p in self.target.parent.iterdir())

    def test_our_older_copy_is_replaced_and_its_space_freed(self):
        app(self.target, old='previous')
        deploy.publish_app(self.template, self.target)
        self.assertEqual((self.target / 'new').read_text(), 'complete')
        self.assertFalse((self.target / 'old').exists())
        self.assertEqual(self.beside(), ['Smash Royale.app'])
        self.assertTrue((self.template / 'new').is_file())

    def test_someone_elses_app_with_the_same_name_is_kept(self):
        for number in ('', ' 2'):
            if self.target.exists():
                (self.target / 'Contents/Info.plist').write_bytes(plistlib.dumps({'CFBundleIdentifier': 'another.app'}))
            else:
                app(self.target, 'another.app', old='theirs')
            deploy.publish_app(self.template, self.target)
            self.assertTrue((self.target.parent / f'Smash Royale (older copy{number}).app').is_dir())
        self.assertEqual((self.target.parent / 'Smash Royale (older copy).app/old').read_text(), 'theirs')

    def test_damaged_copy_never_replaces_the_game(self):
        app(self.target, old='keep')
        self.signature.side_effect = subprocess.CalledProcessError(1, ['codesign'])
        with self.assertRaises(subprocess.CalledProcessError):
            deploy.publish_app(self.template, self.target)
        self.assertEqual((self.target / 'old').read_text(), 'keep')
        self.assertEqual(self.beside(), ['Smash Royale.app'])

    def test_open_game_is_not_replaced_even_if_opened_during_the_copy(self):
        app(self.target, old='keep')
        open_game = f'{self.target}/Contents/MacOS/Smash Royale\n'
        for answers in ([open_game], ['', open_game]):
            self.running = answers
            with self.assertRaisesRegex(ValueError, 'is open. Close it'):
                deploy.publish_app(self.template, self.target)
            self.assertEqual((self.target / 'old').read_text(), 'keep')
            self.assertEqual(self.beside(), ['Smash Royale.app'])

    def test_a_mac_that_hides_its_process_list_can_still_install(self):
        with patch('player_deploy.subprocess.check_output', side_effect=PermissionError(1, 'Operation not permitted', 'ps')):
            deploy.publish_app(self.template, self.target)
        self.assertTrue((self.target / 'new').is_file())

    def test_failure_after_the_swap_brings_the_previous_game_back(self):
        def fail(target):
            self.assertTrue((target / 'new').is_file())
            raise OSError('settings not writable')
        for existing in (False, True):
            if existing:
                app(self.target, old='keep')
            with self.assertRaisesRegex(OSError, 'settings not writable'):
                deploy.publish_app(self.template, self.target, complete=fail)
            self.assertEqual(self.beside(), ['Smash Royale.app'] if existing else [])
        self.assertEqual((self.target / 'old').read_text(), 'keep')

    def test_a_file_or_link_in_the_way_is_left_alone(self):
        self.target.parent.mkdir()
        self.target.write_text('a document')
        with self.assertRaisesRegex(ValueError, 'is not an app'):
            deploy.publish_app(self.template, self.target)
        self.assertEqual(self.target.read_text(), 'a document')
        self.target.unlink()
        self.target.symlink_to(self.template, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'is not an app|outside Smash Royale Setup'):
            deploy.publish_app(self.template, self.target)
        self.assertTrue(self.target.is_symlink())


class InstallTests(Folder):
    """The whole job with a pretend importer, so only its bookkeeping is under test."""

    def setUp(self):
        super().setUp()
        self.config = self.root / 'launcher.json'
        self.created = []
        self.job = dict(home=str(self.root), melee='Melee.iso', sunshine='Sunshine.iso', template_app=str(self.root / 'setup/Game.app'), target_app=str(self.root / 'apps/Game.app'))

    def install(self, publish=None, play=None, **job):
        def prepare(melee, sunshine, target, **options):
            target.mkdir(parents=True)
            (target / 'large').write_bytes(b'data')
            self.created.append(target)

        def place(template, target, *, complete):
            if publish:
                raise publish
            complete(Path(target))
            return Path(target)
        with patch('player_install.prepare_install', side_effect=prepare), patch('player_install.ready_install', return_value={}), \
                patch('player_session.session_lock', return_value=nullcontext()), patch('player_deploy.prepare_play', side_effect=play or [None]), \
                patch('player_deploy.publish_app', side_effect=place), patch.dict('os.environ'):
            return deploy.install_game(dict(self.job, **job), lambda *_: None)

    def test_new_import_replaces_the_old_one_and_keeps_the_players_choices(self):
        old = self.root / 'installations/game-0123456789ab'
        old.mkdir(parents=True)
        mine = self.root / 'installations/my own folder'
        mine.mkdir()
        (self.root / 'downloads').mkdir()
        self.config.write_text(json.dumps(dict(installation=str(old), character='Link')))
        self.install()
        settings = json.loads(self.config.read_text())
        self.assertEqual(settings, dict(installation=str(self.created[0]), character='Link', app=self.job['target_app']))
        self.assertTrue(self.created[0].is_dir())
        self.assertFalse(old.exists())
        self.assertTrue(mine.is_dir())
        self.assertFalse((self.root / 'downloads').exists())

    def test_any_failure_keeps_the_previous_import_and_settings(self):
        old = self.root / 'installations/game-0123456789ab'
        old.mkdir(parents=True)
        original = dict(installation=str(old), character='Link')
        self.config.write_text(json.dumps(original))
        for failure in (dict(play=deploy.GraphicsProblem('no graphics')), dict(publish=PermissionError('not writable'))):
            with self.assertRaises((deploy.GraphicsProblem, PermissionError)):
                self.install(**failure)
            self.assertFalse(self.created[-1].exists())
            self.assertTrue(old.is_dir())
            self.assertEqual(json.loads(self.config.read_text()), original)

    def test_update_uses_the_existing_import(self):
        old = self.root / 'installations/game-0123456789ab'
        old.mkdir(parents=True)
        self.config.write_text(json.dumps(dict(installation=str(old))))
        self.install(reuse=True)
        self.assertEqual(self.created, [])
        self.assertTrue(old.is_dir())
        with patch('player_install.ready_install', side_effect=DamagedInstall('damaged')), patch.dict('os.environ'):
            with self.assertRaises(DamagedInstall):
                deploy.install_game(dict(self.job, reuse=True), lambda *_: None)
        self.assertTrue(old.is_dir())

    @unittest.skipIf(os.name == 'nt', 'making links needs extra rights on Windows')
    def test_files_in_use_are_recognised_under_another_name(self):
        used = self.root / 'installations/game-0123456789ab'
        used.mkdir(parents=True)
        other = self.root.with_name(self.root.name + '-link')
        other.symlink_to(self.root)
        self.addCleanup(other.unlink)
        self.config.write_text(json.dumps(dict(installation=str(used))))
        self.install(reuse=True, home=str(other))
        self.assertTrue(used.is_dir())
        with patch('player_install.cleanup_cancelled_import'):
            deploy.cleanup_cancelled_install(dict(home=str(other), import_id='0123456789ab'), 42)
        self.assertTrue(used.is_dir())

    def test_a_destination_that_cannot_work_is_noticed_before_the_import(self):
        locked = self.root / 'Applications'
        locked.mkdir()
        locked.chmod(0o500)
        self.addCleanup(locked.chmod, 0o700)
        document = self.root / 'Smash Royale.app'
        document.write_text('a document')
        refusals = [(document, 'is not an app')]
        if os.name != 'nt':  # Windows has no read-only folders in this sense.
            refusals.append((locked / 'Smash Royale.app', 'permission to add apps'))
        for target, message in refusals:
            with self.assertRaisesRegex(ValueError, message):
                self.install(target_app=str(target))
        self.assertEqual(self.created, [])

    def test_import_folder_names_come_only_from_setup(self):
        with self.assertRaisesRegex(ValueError, 'Invalid installation identity'):
            self.install(import_id='../../elsewhere')
        self.assertEqual(self.created, [])


class GraphicsTests(Folder):
    def play(self, broken, platform='win32', **settings):
        """Run prepare_play where the given graphics modes don't work; returns what was tried."""
        tried = []

        def pictures(installation, metadata, *, backend, **options):
            tried.append(backend)
            if backend in broken:
                raise GameStartError('black screen')
        with patch('player_deploy.sys.platform', platform), patch('player_paths.sys.platform', platform), \
                patch('player_paths.compatibility_backend', return_value=None), patch('player_play.binary_path', return_value=Path('engine')), \
                patch('player_play.environment', return_value={}), patch('player_graphics.prepare_graphics'), \
                patch('player_pictures.take_missing', side_effect=pictures), patch('builtins.print'):
            try:
                self.mode = deploy.prepare_play({}, self.root, self.root, {}, settings, lambda *_: None)
            finally:
                self.tried = tried
        return tried

    def test_windows_tries_the_next_graphics_mode_until_the_game_starts(self):
        self.assertEqual(self.play({'d3d12', 'vulkan'}), ['d3d12', 'vulkan', 'd3d11'])
        self.assertEqual(self.mode, 'd3d11')
        self.assertEqual(self.play(set()), ['d3d12'])

    def test_the_mode_that_worked_before_goes_first(self):
        self.assertEqual(self.play({'vulkan'}, renderer='Vulkan'), ['vulkan', 'd3d12'])

    def test_explains_when_no_mode_works(self):
        with self.assertRaisesRegex(deploy.GraphicsProblem, 'Update your graphics driver'):
            self.play({'d3d12', 'vulkan', 'd3d11'})
        self.assertEqual(len(self.tried), 3)

    def test_mac_has_one_graphics_mode(self):
        self.assertEqual(self.play(set(), 'darwin'), [None])


if __name__ == '__main__':
    unittest.main()
