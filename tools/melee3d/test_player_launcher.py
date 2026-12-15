"""Launcher lifecycle regressions without opening Tk or shipping game assets."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
import time
import unittest
from unittest.mock import Mock, MagicMock, patch

from player_launcher import Launcher, PROGRESS, ProgressLog, RENDERERS, explain, open_game, play_job
from player_lobby import Client, Host
from player_menu import read_choice


class FighterMenuLifecycle(unittest.TestCase):
    def wait(self, condition):
        deadline=time.monotonic()+3
        while time.monotonic()<deadline:
            if condition():return
            time.sleep(.02)
        self.fail('Lobby state did not arrive')

    def test_closing_host_selector_withdraws_ready_and_stale_output(self):
        host=Host({},lambda *_:None,'sonic',dict(humans=2,fighters=32),
                  bind='127.0.0.1',advertise='127.0.0.1')
        try:
            with tempfile.TemporaryDirectory() as folder:
                app=Launcher.__new__(Launcher)
                app.lobby_host=host;app.lobby_client=None
                app.menu_output_path=Path(folder)/'cursor.state'
                app.menu_output_path.write_text('38 1 2 1\n')
                self.assertTrue(read_choice(app.menu_output_path)[3])
                self.assertTrue(host.snapshot()['players'][0]['ready'])
                app.finish_fighter_menu()
                self.assertFalse(host.snapshot()['players'][0]['ready'])
                self.assertIsNone(read_choice(app.menu_output_path))
                with self.assertRaisesRegex(ValueError,'Ready'):host.start()
        finally:host.close()

    def test_closing_remote_selector_withdraws_ready_over_real_lobby(self):
        host=Host({},lambda *_:None,'sonic',dict(humans=2,fighters=32),
                  bind='127.0.0.1',advertise='127.0.0.1')
        client=Client(host.code,{},'link')
        try:
            self.wait(lambda:len(host.snapshot()['players'])==2)
            client.ready(True)
            self.wait(lambda:host.snapshot()['players'][1]['ready'])
            with tempfile.TemporaryDirectory() as folder:
                app=Launcher.__new__(Launcher)
                app.lobby_host=None;app.lobby_client=client;app.lobby_state=host.snapshot(1)
                app.menu_output_path=Path(folder)/'cursor.state'
                app.menu_output_path.write_text('6 1 2 1\n')
                app.finish_fighter_menu()
                self.wait(lambda:not host.snapshot()['players'][1]['ready'])
                self.assertIsNone(read_choice(app.menu_output_path))
        finally:client.close();host.close()

    def test_started_room_keeps_readiness_for_native_handoff(self):
        app=Launcher.__new__(Launcher)
        app.lobby_host=None;app.lobby_client=Mock()
        app.lobby_state=dict(running=True)
        app.menu_output_path=Mock()
        app.finish_fighter_menu()
        app.lobby_client.ready.assert_not_called()
        app.menu_output_path.unlink.assert_not_called()

    def test_fighter_grid_opens_once_and_only_for_a_room(self):
        app = Launcher.__new__(Launcher)
        app.start = Mock(side_effect=AssertionError('must not start'))
        # No other state is needed: even profile files must remain untouched.
        app.busy, app.lobby_host, app.lobby_client = True, Mock(), None
        app.choose_fighter()
        app.busy, app.lobby_host = False, None
        app.choose_fighter()


class NativeMenuBridge(unittest.TestCase):
    def test_native_options_are_bounded_and_ignore_truncated_writes(self):
        from player_menu import read_options,read_request
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'state'
            path.write_text('1 3 4 32\n')
            self.assertEqual(read_options(path),dict(mode='survival',items='high',seconds=900,humans=32))
            for bad in ('1 3 4 33\n','4 0 0 2\n','0 4 0 2\n','0 0 5 2\n','0 0 0 1\n','0 0 0 2','host 0 0 0 2\n'):
                path.write_text(bad);self.assertIsNone(read_options(path),bad)
            path.write_text('host 2 1 2 16\n')
            self.assertEqual(read_request(path),dict(action='host',mode='coin',items='low',seconds=300,humans=16))
            for bad in ('exec 0 0 0 2\n','host 0 0 0 64\n','host 0 0 0 2','quit 0 0 0 2\nextra'):
                path.write_text(bad);self.assertIsNone(read_request(path),bad)

    def test_main_menu_choices_reach_the_right_place(self):
        for action, handler in (('host', 'host_lobby'), ('join', 'ask_for_code'), ('files', 'setup')):
            app = Launcher.__new__(Launcher)
            app.root = Mock()
            setattr(app, handler, Mock())
            app.native_request(dict(action=action))
            getattr(app, handler).assert_called_once_with()
            app.root.destroy.assert_not_called()
        app.native_request(dict(action='quit'))
        app.root.destroy.assert_called_once_with()


class Window(Launcher):
    """The real launcher with a pretend window, so its decisions can be checked."""

    def build_window(self):
        self.heading, self.status, self.progress, self.buttons, self.shown = Mock(), Mock(), MagicMock(), Mock(), []

    def set_buttons(self, *choices):
        self.shown = [text for text, _ in choices]


class LauncherTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name)
        environment = patch.dict(os.environ)
        environment.start()
        self.addCleanup(environment.stop)

    def spawn(self, *results):
        """Workers that have already ended with these results."""
        results, self.started = list(results), []

        def start(job, home):
            number = len(self.started)
            path = self.home / f'{number}.job.json'
            path.write_text(json.dumps(job))
            job.update(log=str(self.home / f'{number}.log'), result=str(self.home / f'{number}.result.json'))
            self.started.append((job, path))
            if results:
                Path(job['result']).write_text(json.dumps(results.pop(0)))
                return path, Mock(poll=Mock(return_value=0))
            return path, Mock(poll=Mock(return_value=None))
        return patch('player_launcher.spawn', side_effect=start)

    def imported(self):
        (self.home / 'game-data').mkdir()
        (self.home / 'game-data/player-install.json').write_text('{}')

    # Starting the game

    def test_playing_and_closing_the_game_never_opens_a_window(self):
        self.imported()
        result = dict(ok=True, choice=dict(character='falcon'), request=dict(action='quit'),
                      options=dict(mode='hill', items='off', seconds=600, humans=2))
        no_window = MagicMock(Tk=Mock(side_effect=AssertionError('a window was opened')))
        for outcome in (result, dict(result, request=None)):
            with self.spawn(outcome), patch.dict('sys.modules', tkinter=no_window):
                self.assertEqual(open_game(self.home), 0)
            self.assertEqual(len(self.started), 1, 'Closing the game must not start it again')
            self.assertFalse(self.started[0][1].exists())
        settings = json.loads((self.home / 'launcher.json').read_text())
        self.assertEqual((settings['character'], settings['mode'], settings['items'], settings['minutes']), ('Captain Falcon', 'Plaza Party', 'Off', 10))
        following = play_job(self.home, settings)
        self.assertEqual((following['character'], following['mode'], following['items'], following['seconds']), ('falcon', 'hill', 'off', 600))

    def test_first_start_goes_to_setup(self):
        with patch('player_launcher.open_setup', return_value=True) as setup, self.spawn():
            self.assertEqual(open_game(self.home), 0)
        setup.assert_called_once_with()
        self.assertEqual(self.started, [])

    def test_choices_damaged_on_disk_fall_back_to_a_playable_game(self):
        for settings in ({}, dict(character='Nobody', mode='?', items=3, minutes='soon', nickname='x' * 99, renderer='Magic')):
            job = play_job(self.home, settings)
            self.assertEqual((job['character'], job['mode'], job['items'], job['seconds'], job['name'], job['backend']),
                             ('sonic', 'survival', 'medium', 300, '', None))

    # Following a worker

    def follow(self, task, result):
        app = Window(Mock(), self.home, autoplay=False)
        app.autoplay = True
        path = self.home / 'finished.job.json'
        path.write_text('{}')
        job = dict(task=task, log=str(self.home / 'finished.log'), result=str(self.home / 'finished.result.json'))
        Path(job['result']).write_text(json.dumps(result))
        app.adopt(job, path, Mock(poll=Mock(return_value=0)))
        app.poll()
        self.assertFalse(path.exists(), 'A finished job file must be cleaned up')
        return app

    def test_a_finished_room_starts_the_game_again_with_its_own_job_file(self):
        with self.spawn():
            app = self.follow('room', dict(ok=True, options=dict(mode='survival', items='high', seconds=300, humans=4)))
            app.root.after.call_args.args[1]()  # The window's own "start playing" step.
            self.assertEqual([job['task'] for job, _ in self.started], ['play'])
            self.assertTrue(self.started[0][1].is_file(), 'The next worker still has to read this file')
        self.assertEqual((app.busy, app.humans), (True, 4))

    def test_problems_offer_what_can_fix_them(self):
        for platform, recovery, wanted in (('darwin', None, ['Save problem report…', 'Try again']),
                                           ('darwin', 'graphics', ['Save problem report…', 'Try again']),
                                           ('win32', 'graphics', ['Save problem report…', 'Use Vulkan instead', 'Try again']),
                                           ('win32', 'discs', ['Save problem report…', 'Open Setup'])):
            with self.subTest(platform=platform, recovery=recovery), patch('player_launcher.sys.platform', platform), patch('player_launcher.activate'):
                app = self.follow('play', dict(ok=False, error='It broke.', recovery=recovery))
                app.status.set.assert_called_with('It broke.')
                self.assertEqual(app.shown, wanted)

    def test_graphics_modes_are_offered_in_turn(self):
        app = Window(Mock(), self.home, autoplay=False)
        app.play, seen = Mock(), []
        for _ in RENDERERS:
            seen.append(app.next_renderer())
            app.use_renderer(seen[-1])
        self.assertEqual(seen, ['Vulkan', 'Direct3D 11', 'Direct3D 12'])
        self.assertEqual(json.loads((self.home / 'launcher.json').read_text())['renderer'], 'Direct3D 12')

    def test_half_written_progress_lines_wait_for_the_rest(self):
        path = self.home / 'worker.log'
        log = ProgressLog(path)
        self.assertEqual(log.read(), (0, ''))
        line = PROGRESS + json.dumps(dict(value=40, message='Building Peach’s Castle…')) + '\n'
        path.write_bytes(b'noise\n' + line.encode()[:30])
        self.assertEqual(log.read(), (0, ''))
        path.write_bytes(b'noise\n' + line.encode())
        self.assertEqual(log.read(), (40, 'Building Peach’s Castle…'))

    def test_players_never_see_raw_system_errors(self):
        for error, wanted in ((OSError(28, 'No space left on device'), 'This disk is full'),
                              (FileNotFoundError(2, 'No such file or directory', '/deep/folder/map.bin'), 'couldn’t read or write “map.bin”'),
                              (PermissionError(13, 'Permission denied', '/Applications/Smash Royale.app'), 'isn’t allowed to change “Smash Royale.app”'),
                              (TimeoutError('Preparing graphics stopped making progress.'), 'Preparing graphics stopped'),
                              (subprocess.CalledProcessError(2, ['/app/bin/xdelta3', '-d']), r'helper program \(xdelta3\) stopped with code 2'),
                              (UnicodeDecodeError('charmap', b'\x81', 0, 1, 'character maps to <undefined>'), r'unexpected went wrong \(UnicodeDecodeError\)'),
                              (json.JSONDecodeError('Expecting value', '', 0), r'unexpected went wrong \(JSONDecodeError\)'),
                              (KeyError('secret'), r'unexpected went wrong \(KeyError\)')):
            self.assertRegex(explain(error), wanted)
            self.assertNotRegex(explain(error), r'Errno|/deep|/app/|charmap|Expecting')


if __name__=='__main__':unittest.main()
