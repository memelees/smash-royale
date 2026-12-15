"""Smash Royale Setup for Windows: two discs in, one game out."""
import ctypes
from math import ceil
import os
from pathlib import Path
import queue
import shutil
import subprocess
import sys
import threading
import time
import uuid

from player_discs import DISC_SIZE, GAMES, survey
from player_launcher import ProgressLog, load_settings, pixels, spawn, use_real_pixels
from player_paths import APP, installed_game, payload, tool_environment, use_home
from prepare_akaneia import ARCHIVE_SIZE

NEEDED = {'melee': 'USA, version 1.02', 'sunshine': 'USA'}
SPACE = 6 * 1024**3
INK, QUIET, LINE, PAPER, TILE, ALERT = '#1a1a1a', '#5f6368', '#d8dadf', '#ffffff', '#f7f8fa', '#b3261e'
FONT, STRONG = 'Segoe UI', 'Segoe UI Semibold'


def remaining(elapsed, value):
    """Roughly how long is left, once there is enough progress to judge by."""
    if elapsed < 15 or value < 6:
        return ''
    minutes = elapsed * (100 - value) / value / 60
    return 'Less than a minute left' if minutes < 1 else 'About a minute left' if minutes < 1.75 else f'About {round(minutes)} minutes left'


def accept_files(root, receive):
    """Files dropped anywhere on the window, through Windows' own messages.

    The message arrives while Tk is busy delivering it, and calling Tk at that
    moment ends the program. So it is only noted, and picked up shortly after.
    """
    from ctypes import wintypes
    root.update_idletasks()
    user, shell = ctypes.windll.user32, ctypes.windll.shell32
    user.GetAncestor.argtypes, user.GetAncestor.restype = [wintypes.HWND, wintypes.UINT], wintypes.HWND
    window = user.GetAncestor(root.winfo_id(), 2)
    prototype = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
    setter = user.SetWindowLongPtrW
    setter.argtypes, setter.restype = [wintypes.HWND, ctypes.c_int, ctypes.c_void_p], ctypes.c_void_p
    user.CallWindowProcW.argtypes = [ctypes.c_void_p, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    user.CallWindowProcW.restype = ctypes.c_ssize_t
    shell.DragAcceptFiles.argtypes = [wintypes.HWND, wintypes.BOOL]
    shell.DragQueryFileW.argtypes = [wintypes.HANDLE, wintypes.UINT, wintypes.LPWSTR, wintypes.UINT]
    shell.DragFinish.argtypes = [wintypes.HANDLE]
    previous, dropped = None, queue.SimpleQueue()

    def callback(handle, message, wparam, lparam):
        if message != 0x233:  # WM_DROPFILES
            return user.CallWindowProcW(previous, handle, message, wparam, lparam)
        try:
            paths = []
            for index in range(shell.DragQueryFileW(wparam, 0xffffffff, None, 0)):
                buffer = ctypes.create_unicode_buffer(shell.DragQueryFileW(wparam, index, None, 0) + 1)
                shell.DragQueryFileW(wparam, index, buffer, len(buffer))
                paths.append(buffer.value)
            dropped.put(paths)
        finally:
            shell.DragFinish(wparam)
        return 0
    handler = prototype(callback)
    previous = setter(window, -4, ctypes.cast(handler, ctypes.c_void_p))
    if not previous:
        raise OSError('Windows did not accept the drop handler')
    shell.DragAcceptFiles(window, True)
    root._drop_handler = (handler, previous, window)  # Must live as long as the window.

    def collect():
        while not dropped.empty():
            receive(dropped.get())
        root.after(100, collect)
    collect()


class Setup:
    def __init__(self, root, home):
        self.root, self.home = root, Path(home)
        self.discs, self.problems, self.patch = {}, [], None
        self.process = self.job = self.log = self.app = None
        self.started = 0
        self.answers = queue.Queue()
        self.checking = 0
        self.reuse = (installed_game(self.home) / 'player-install.json').is_file()
        self.build()
        self.show()
        if sys.platform == 'win32':
            accept_files(root, self.add)

    # What the player gives us

    def add(self, paths):
        """Look at dropped or chosen files without holding up the window."""
        if self.process or not paths:
            return
        self.reuse, self.problems = False, []
        archives = [p for p in paths if Path(p).suffix.lower() == '.7z' and 'akaneia' in Path(p).name.lower()]
        if archives:
            self.patch = archives[0]
        discs = [p for p in paths if p not in archives]
        if discs:
            self.checking += 1
            threading.Thread(target=lambda: self.answers.put(survey(discs)), daemon=True).start()
            self.root.after(50, self.collect)
        self.show()

    def collect(self):
        while not self.answers.empty():
            report = self.answers.get()
            self.checking -= 1
            self.discs.update(report['discs'])
            self.problems += report['problems']
        if self.checking:
            self.root.after(50, self.collect)
        self.show()

    def choose(self):
        from tkinter import filedialog
        self.add(filedialog.askopenfilenames(parent=self.root, title='Choose your Melee and Sunshine discs', filetypes=[
            ('Game discs', '*.iso *.gcm *.rvz *.gcz *.ciso *.cso *.wia *.wbfs *.tgc *.zip *.7z'), ('All files', '*')]))

    def choose_patch(self):
        from tkinter import filedialog
        path = filedialog.askopenfilename(parent=self.root, title='Choose Akaneia.Builder.1.0.1.7z', filetypes=[('Akaneia builder', '*.7z'), ('All files', '*')])
        if path:
            self.patch = path
            self.show()

    def ready(self):
        return self.reuse or (set(self.discs) == set(GAMES) and not self.checking)

    # The window

    def build(self):
        import tkinter as tk
        from tkinter import ttk
        root = self.root
        px = self.px = pixels(root)
        root.title('Smash Royale Setup')
        root.configure(background=PAPER)
        if sys.platform == 'win32':
            root.iconbitmap(default=str(payload() / 'assets/SmashRoyale.ico'))
        root.resizable(False, False)
        root.protocol('WM_DELETE_WINDOW', self.close)
        style = ttk.Style()
        if 'vista' in style.theme_names():
            style.theme_use('vista')
        style.configure('TButton', font=(FONT, 9), padding=(px(10), px(3)))
        style.configure('Main.TButton', font=(STRONG, 10), padding=(px(18), px(5)))

        def text(parent, value='', size=9, color=INK, font=FONT, **options):
            return tk.Label(parent, text=value, font=(font, size), foreground=color, background=parent['background'], **options)
        page = tk.Frame(root, background=PAPER, padx=px(28), pady=px(24))
        page.pack(fill='both', expand=True)
        tk.Frame(page, width=px(528), height=0, background=PAPER).pack()  # One width for every step.
        head = tk.Frame(page, background=PAPER)
        head.pack(fill='x')
        tk.Label(head, image=self.picture('coin', 48), background=PAPER).pack(side='left', padx=(0, px(14)))
        words = tk.Frame(head, background=PAPER)
        words.pack(side='left')
        text(words, APP, 18, font=STRONG).pack(anchor='w')
        self.lead = text(words, color=QUIET, size=10)
        self.lead.pack(anchor='w')

        self.slots = tk.Frame(page, background=PAPER)
        self.tiles = {}
        for column, (key, game) in enumerate(GAMES.items()):
            if column:
                text(self.slots, '+', 22, QUIET).grid(row=0, column=1, padx=px(12))
            tile = tk.Frame(self.slots, background=TILE, highlightbackground=LINE, highlightthickness=1, padx=px(14), pady=px(16))
            tile.grid(row=0, column=column * 2, sticky='nsew')
            self.slots.columnconfigure(column * 2, weight=1, uniform='tile', minsize=px(240))
            disc = tk.Label(tile, background=TILE)
            disc.pack()
            text(tile, game.title, 10, font=STRONG).pack(pady=(px(10), px(2)))
            detail = text(tile, color=QUIET, wraplength=px(210), height=2, anchor='n')
            detail.pack()
            ttk.Button(tile, text='Choose…', command=self.choose).pack(pady=(px(8), 0))
            self.tiles[key] = (disc, detail)
        # The same two discs while setup works, and the game they make.
        self.mix = tk.Frame(page, background=PAPER)
        for name in ('melee', '+', 'sunshine', '=', 'coin'):
            part = text(self.mix, name, 22, QUIET) if len(name) == 1 else tk.Label(self.mix, image=self.picture(name, 84), background=PAPER)
            part.pack(side='left', padx=px(10))
        self.result = self.mix.winfo_children()[3:]
        self.alert = text(page, color=ALERT, wraplength=px(520), justify='left')

        self.extra = tk.Frame(page, background=PAPER)
        self.patch_text = text(self.extra, color=QUIET, justify='left', anchor='w')
        self.patch_text.pack(side='left')
        self.patch_button = text(self.extra, 'I already have it…', color='#0b57d0', cursor='hand2')
        self.patch_button.bind('<Button-1>', lambda event: self.report() if self.reuse else self.choose_patch())
        self.patch_button.pack(side='left', padx=px(6))

        self.work = tk.Frame(page, background=PAPER)
        self.step = text(self.work, justify='left', anchor='w', wraplength=px(520))
        self.step.pack(fill='x')
        self.bar = ttk.Progressbar(self.work, maximum=100, length=px(520))
        self.bar.pack(fill='x', pady=px(8))
        self.time = text(self.work, color=QUIET, anchor='w')
        self.time.pack(fill='x')

        foot = tk.Frame(root, background='#f1f2f4', padx=px(28), pady=px(14))
        foot.pack(fill='x', side='bottom')
        self.note = text(foot, color=QUIET, justify='left')
        self.note.pack(side='left')
        self.main = ttk.Button(foot, style='Main.TButton')
        self.main.pack(side='right')
        self.side = ttk.Button(foot)

    def picture(self, name, size):
        """The sharpest size of a setup picture for this display."""
        import tkinter as tk
        self.pictures = getattr(self, 'pictures', {})
        if (name, size) not in self.pictures:
            folder = payload() / 'assets/setup'
            sizes = sorted(int(p.stem.rsplit('-', 1)[1]) for p in folder.glob(f'{name}-*.png'))
            best = min(sizes, key=lambda s: abs(s - self.px(size)))
            self.pictures[name, size] = tk.PhotoImage(master=self.root, file=str(folder / f'{name}-{best}.png'))
        return self.pictures[name, size]

    def show(self, problem=None, saved=None):
        """Bring the window in line with where setup is."""
        px = self.px
        for part in (self.slots, self.alert, self.extra, self.work, self.side, self.mix, *self.result):
            part.pack_forget()
        if self.app:
            self.lead.configure(text='Ready to play. You’ll find it in your Start menu too.')
            for part in self.result:
                part.pack(side='left', padx=px(10))
            self.mix.pack(pady=(px(30), px(26)))
            self.note.configure(text='You can delete this setup file. Keep your discs.')
            self.main.configure(text='Play', command=self.play)
        elif self.process:
            self.lead.configure(text='Building your game. You can keep using your computer.')
            self.mix.pack(pady=(px(26), 0))
            self.work.pack(fill='x', pady=(px(22), px(6)))
            self.note.configure(text='Nothing from your discs is uploaded.')
            self.main.configure(text='Cancel', command=self.cancel)
        else:
            if self.reuse:
                self.lead.configure(text='Your game files are already on this computer.')
            else:
                self.lead.configure(text='Drop your two GameCube discs anywhere in this window.')
                for key, (picture, detail) in self.tiles.items():
                    disc = self.discs.get(key)
                    picture.configure(image=self.picture(key if disc else 'empty', 84))
                    detail.configure(text=disc['name'] if disc else 'Checking…' if self.checking else NEEDED[key])
                self.slots.pack(fill='x', pady=(px(22), px(14)))
            lines = [saved] if saved else [f'{p["name"]}: {p["message"]}' for p in self.problems[:3]] + ([problem] if problem else [])
            if lines:
                self.alert.configure(text='\n'.join(lines), foreground=QUIET if saved else ALERT)
                self.alert.pack(anchor='w', pady=(px(22) if self.reuse else 0, px(10)))
            if self.reuse:
                self.patch_text.configure(text='Is something wrong with the game?')
                self.patch_button.configure(text='Save problem report…')
                if not lines:
                    self.extra.pack(fill='x', pady=(px(22), 0))
            else:
                self.patch_text.configure(text=f'Using {Path(self.patch).name}.' if self.patch else
                                          f'Setup also downloads Akaneia, a free fan expansion ({ARCHIVE_SIZE / 1e6:.0f} MB).')
                self.patch_button.configure(text='Change…' if self.patch else 'I already have it…')
                self.extra.pack(fill='x')
            free, needed = self.free_space(), 1e9 if self.reuse else self.space_needed()
            short = free is not None and free < needed
            self.note.configure(text='' if free is None else f'Needs {ceil(needed / 1e9)} GB free. You have {free // 10**9} GB.',
                                foreground=ALERT if short else QUIET)
            self.main.configure(text='Update' if self.reuse else 'Install', command=self.start)
            self.main.state(['!disabled' if self.ready() else 'disabled'])
            if problem:
                self.side.configure(text='Save problem report…', command=self.report)
                self.side.pack(side='right', padx=px(8))
            elif self.reuse:
                self.side.configure(text='Use other discs…', command=self.change_discs)
                self.side.pack(side='right', padx=px(8))
        if self.app or self.process:
            self.main.state(['!disabled'])
            self.note.configure(foreground=QUIET)

    def change_discs(self):
        self.reuse = False
        self.show()

    def space_needed(self):
        """The same sum as the import itself makes, for what has been chosen so far."""
        extra = sum((d['size'] if d['archive'] else 0) + DISC_SIZE for d in self.discs.values() if d['format'] != 'iso')
        return SPACE + extra

    def free_space(self):
        folder = self.home
        while not folder.exists() and folder != folder.parent:
            folder = folder.parent
        try:
            return shutil.disk_usage(folder).free
        except OSError:
            return None

    # Building the game

    def start(self):
        if self.process or not self.ready():
            return
        from player_windows_install import setup_layout
        template, target = setup_layout(sys.executable, self.home)
        self.job = dict(task='install-game', reuse=self.reuse, template_app=str(template), target_app=str(target),
                        patch=self.patch or '', import_id=uuid.uuid4().hex[:12],
                        **{key: disc['path'] for key, disc in self.discs.items()})
        try:
            self.jobfile, self.process = spawn(self.job, self.home)
        except OSError as error:
            self.show(str(error))
            return
        self.log, self.started, self.problems = ProgressLog(self.job['log']), time.monotonic(), []
        self.step.configure(text='Starting…')
        self.bar['value'] = 0
        self.show()
        self.root.after(100, self.poll)

    def poll(self):
        if not self.process:
            return
        value, message = self.log.read()
        self.bar['value'] = value
        self.step.configure(text=message or 'Starting…')
        self.time.configure(text=remaining(time.monotonic() - self.started, value))
        if self.process.poll() is None:
            self.root.after(150, self.poll)
            return
        self.process = None
        self.jobfile.unlink(missing_ok=True)
        result = load_settings(self.job['result'])
        if result.get('ok'):
            self.app = Path(result['app'])
            self.show()
        else:
            if result.get('recovery') == 'discs':
                self.reuse = False
            self.show(result.get('error') or 'Setup stopped unexpectedly. Try again.')

    def play(self):
        os.startfile(self.app / 'Smash Royale.exe')
        self.root.destroy()

    def report(self):
        from player_report import save_report
        try:
            path = save_report(self.home)
        except OSError as error:
            self.show(f'The report couldn’t be saved: {error}')
            return
        self.show(saved=f'Saved “{path.name}” in your {path.parent.name} folder. It has logs and computer details, no game files. '
                  'Attach it to a new issue on the Smash Royale GitHub page.')

    def cancel(self):
        """Stop the import, unless it has already reached its last, very short step."""
        if not self.process:
            return True
        from player_windows_install import publication_guard
        with publication_guard(wait=False) as cancellable:
            if not cancellable:
                self.step.configure(text='Finishing…')
                return False
            subprocess.run(['taskkill', '/PID', str(self.process.pid), '/T', '/F'], capture_output=True)
            from player_deploy import cleanup_cancelled_install
            cleanup_cancelled_install(self.job, self.process.pid)
        self.process = None
        self.jobfile.unlink(missing_ok=True)
        self.show()
        return True

    def close(self):
        if self.cancel():
            self.root.destroy()


def main(home=None, smoke=None):
    import tkinter as tk
    use_real_pixels()
    home = use_home(home)
    tool_environment()
    root = tk.Tk()
    Setup(root, home)
    if smoke:
        def finish():
            from player_launcher import save_settings
            save_settings(smoke, dict(ok=True, screen='setup', native_file_drop=hasattr(root, '_drop_handler'),
                                      size=[root.winfo_width(), root.winfo_height()]))
            root.destroy()
        root.after(1500, finish)
    root.mainloop()
    return 0
