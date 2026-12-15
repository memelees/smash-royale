"""The setup window, and on Windows its real screens and dropped files."""
import ctypes
from pathlib import Path
import struct
import sys
import tempfile
import time
import unittest
from unittest.mock import Mock, patch

from player_launcher import Launcher
from player_setup import Setup, remaining


class TimeLeft(unittest.TestCase):
    def test_waits_until_it_can_judge(self):
        self.assertEqual(remaining(5, 40), '')
        self.assertEqual(remaining(60, 3), '')
        self.assertEqual(remaining(60, 20), 'About 4 minutes left')
        self.assertEqual(remaining(60, 40), 'About a minute left')
        self.assertEqual(remaining(200, 90), 'Less than a minute left')


def texts(widget):
    """Every text on screen inside a window, whether or not the window itself is shown."""
    found = [str(widget.cget('text'))] if 'text' in widget.keys() else []
    for child in widget.winfo_children():
        if child.winfo_manager() not in ('', 'wm'):
            found += texts(child)
    return found


def drop(window, paths):
    """What Windows sends when files are dropped from a folder window."""
    from ctypes import wintypes
    kernel, user = ctypes.windll.kernel32, ctypes.windll.user32
    kernel.GlobalAlloc.argtypes, kernel.GlobalAlloc.restype = [wintypes.UINT, ctypes.c_size_t], wintypes.HANDLE
    kernel.GlobalLock.argtypes, kernel.GlobalLock.restype = [wintypes.HANDLE], ctypes.c_void_p
    kernel.GlobalUnlock.argtypes = [wintypes.HANDLE]
    user.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    data = struct.pack('<IiiII', 20, 10, 10, 0, 1) + '\0'.join(paths).encode('utf-16-le') + bytes(4)
    handle = kernel.GlobalAlloc(0x42, len(data))
    ctypes.memmove(kernel.GlobalLock(handle), data, len(data))
    kernel.GlobalUnlock(handle)
    user.PostMessageW(window, 0x233, handle, 0)


@unittest.skipUnless(sys.platform == 'win32', 'These windows belong to the Windows version')
class RealWindows(unittest.TestCase):
    def setUp(self):
        import tkinter as tk
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.root = tk.Tk()
        self.addCleanup(self.root.destroy)
        self.root.withdraw()

    def shows(self, *wanted):
        self.root.update()
        shown = texts(self.root)
        for text in wanted:
            self.assertTrue(any(text in line for line in shown), f'“{text}” is not in {shown}')

    def test_setup_opens_and_shows_every_step(self):
        app = Setup(self.root, self.home)
        self.shows('Drop your two GameCube discs', 'USA, version 1.02', 'Akaneia', 'Install')
        self.assertIn('disabled', app.main.state())
        app.discs = {key: dict(name=f'{key}.rvz', archive='', format='rvz', size=10**9) for key in ('melee', 'sunshine')}
        app.show()
        self.shows('melee.rvz', 'sunshine.rvz', 'Needs 10 GB free')
        self.assertNotIn('disabled', app.main.state())
        app.process = Mock()
        app.show()
        self.shows('Building your game', 'Cancel')
        app.process, app.app = None, Path('C:/Game')
        app.show()
        self.shows('Ready to play', 'Play')
        app.app = None
        app.show('This disk is full.')
        self.shows('This disk is full.', 'Save problem report…')
        app.reuse = True
        app.show()
        self.shows('already on this computer', 'Is something wrong with the game?', 'Use other discs…', 'Update')
        with patch('player_report.save_report', return_value=Path('C:/Users/Player/Desktop/report.zip')):
            app.report()
        self.shows('Saved “report.zip” in your Desktop folder')

    def test_dropped_files_arrive_with_their_full_names(self):
        paths = ['C:\\Spiele für Ægir\\メレー.rvz', 'D:\\Super Mario Sunshine.iso']
        with patch.object(Setup, 'add') as add:
            Setup(self.root, self.home)
            drop(self.root._drop_handler[2], paths)
            deadline = time.monotonic() + 10
            while not add.called and time.monotonic() < deadline:
                self.root.update()
        add.assert_called_once_with(paths)

    def test_launcher_shows_problems_and_room_codes(self):
        self.root.clipboard_clear, self.root.clipboard_append = Mock(), Mock()
        app = Launcher(self.root, self.home, autoplay=False)
        app.problem('The game closed unexpectedly (code 5).', 'graphics')
        self.shows('closed unexpectedly', 'Use Vulkan instead', 'Try again', 'Save problem report…')
        app.lobby_host, seen = Mock(code='smashroyale://example', address='192.168.1.2'), []

        def look():
            window = next(w for w in self.root.winfo_children() if w.winfo_class() == 'Toplevel')
            seen.extend(texts(window))
            window.destroy()
        self.root.after(300, look)
        with patch('player_lobby.addresses', return_value=['192.168.1.2', '100.64.0.1']):
            app.share_code()
        self.assertIn('Choose your fighter', seen)
        self.assertIn('Friends connect to', seen)
        self.root.clipboard_append.assert_called_with('smashroyale://example')


if __name__ == '__main__':
    unittest.main()
