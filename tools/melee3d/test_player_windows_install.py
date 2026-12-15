import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from unittest.mock import Mock
from contextlib import contextmanager

from player_windows_install import managed_layout, setup_layout
from player_deploy import install_game, cleanup_cancelled_install
from player_session import session_lock
from player_paths import compatibility_backend


class WindowsInstallTests(unittest.TestCase):
    def test_wine_export_selects_vulkan_for_setup_and_game(self):
        with patch('player_paths.sys.platform','win32'),patch('ctypes.WinDLL',create=True) as library:
            library.return_value.wine_get_version=Mock()
            self.assertEqual(compatibility_backend(),'vulkan')

    def test_native_windows_keeps_automatic_backend_selection(self):
        with patch('player_paths.sys.platform','win32'),patch('ctypes.WinDLL',return_value=object(),create=True):
            self.assertIsNone(compatibility_backend())

    def test_cancellation_removes_only_the_unpublished_import_for_that_job(self):
        with tempfile.TemporaryDirectory() as folder:
            home=Path(folder); imports=home/'installations';imports.mkdir()
            created=imports/'game-123456abcdef';created.mkdir()
            other=imports/'game-fedcba654321';other.mkdir()
            stage=imports/'.smash-royale-import-42-test';stage.mkdir()
            job=dict(home=str(home),reuse=False,import_id='123456abcdef')
            cleanup_cancelled_install(job,42)
            self.assertFalse(created.exists());self.assertFalse(stage.exists());self.assertTrue(other.exists())
            created.mkdir();(home/'launcher.json').write_text(json.dumps(dict(installation=str(created))))
            cleanup_cancelled_install(job,42)
            self.assertTrue(created.exists())

    def test_cancel_waits_for_the_final_swap_instead_of_killing_the_worker(self):
        from player_setup import Setup

        @contextmanager
        def busy(**_):
            yield False
        setup = Setup.__new__(Setup)
        setup.process, setup.step, setup.root = Mock(), Mock(), Mock()
        with patch('player_windows_install.publication_guard', busy), patch('player_setup.subprocess.run') as kill:
            setup.close()
            kill.assert_not_called()
            setup.root.destroy.assert_not_called()
            setup.step.configure.assert_called_once_with(text='Finishing…')

    def layout(self, root):
        template = root/'Smash Royale/Setup'
        template.mkdir(parents=True)
        (template.parent/'Smash Royale.exe').write_bytes(b'bootstrap')
        (template/'setup-package.json').write_text(json.dumps(dict(installer='inno', schema=1)))
        return template, template.parent/'Game'

    def test_setup_and_game_repair_both_use_installer_template(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); template, game = self.layout(root)
            home = root/'private'
            self.assertEqual(setup_layout(template/'Smash Royale Setup.exe', home), (template, game))
            game.mkdir(); (game/'game-app.json').write_text('{}')
            self.assertEqual(setup_layout(game/'Smash Royale.exe', home), (template, game))

    def test_unmanaged_or_invalid_marker_cannot_redirect_app_publication(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); template, game = self.layout(root)
            for value in ({'installer':'inno','schema':2}, {'installer':'inno','schema':1,'target':'../../elsewhere'}):
                (template/'setup-package.json').write_text(json.dumps(value))
                self.assertIsNone(managed_layout(template))
            self.assertEqual(setup_layout(root/'portable/Setup.exe', root/'Local/Smash Royale'),
                             (root/'portable', root/'Local/Programs/Smash Royale'))

    def test_active_game_blocks_install_before_import_or_publication(self):
        with tempfile.TemporaryDirectory() as folder:
            home = Path(folder)
            with session_lock(home/'profiles/offline'), patch('player_install.ready_install') as ready:
                with self.assertRaisesRegex(RuntimeError, 'already open'):
                    install_game(dict(home=str(home), reuse=True), lambda *_: None)
                ready.assert_not_called()

    def test_managed_windows_update_keeps_session_lock_until_settings_are_saved(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); template, game = self.layout(root); home = root/'private'
            (template/'Smash Royale Setup.exe').write_bytes(b'new')
            home.mkdir(); (home/'launcher.json').write_text(json.dumps(dict(installation=str(home/'data'), character='Link')))
            def ready(*_): return {}
            def during_publication(*_, **kwargs):
                with self.assertRaisesRegex(RuntimeError, 'already open'):
                    with session_lock(home/'profiles/offline'): pass
                kwargs['complete'](game)
                return game
            with patch('player_deploy.sys.platform','win32'), patch('player_install.ready_install',side_effect=ready), \
                 patch('player_deploy.prepare_play',return_value='vulkan'), patch('player_deploy.publish_app',side_effect=during_publication), \
                 patch('player_deploy.shortcuts') as shortcuts:
                install_game(dict(home=str(home), reuse=True, template_app=str(template), target_app=str(game)), lambda *_: None)
                shortcuts.assert_not_called()
            settings = json.loads((home/'launcher.json').read_text())
            self.assertEqual((settings['character'], settings['renderer'], settings['app']), ('Link', 'Vulkan', str(game)))
            with session_lock(home/'profiles/offline'): pass


if __name__ == '__main__': unittest.main()
