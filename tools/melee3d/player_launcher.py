#!/usr/bin/env python3
"""The app's entry point: it opens the game, runs lobbies, and is setup's import worker."""
import argparse
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import signal
import subprocess
import sys
import time
import traceback
import uuid

from player_paths import APP, NewLines, game_command, installed_game, payload, tool_environment, use_home

NAMES = {'dk': 'Donkey Kong', 'falcon': 'Captain Falcon', 'iceclimbers': 'Ice Climbers',
         'drmario': 'Dr. Mario', 'younglink': 'Young Link', 'gamewatch': 'Mr. Game & Watch',
         'dedede': 'King Dedede', 'diddy': 'Diddy Kong', 'jigglypuff': 'Jigglypuff'}
MODES = {'Battle Royale': 'survival', 'Plaza Party': 'hill', 'Coin Battle': 'coin', 'Free Battle': 'battle',
         'Time': 'time', 'Stock': 'stock', 'Bonus': 'bonus'}
ITEMS = {'Off': 'off', 'Very Low': 'verylow', 'Low': 'low', 'Medium': 'medium', 'High': 'high', 'Very High': 'veryhigh'}
# Windows graphics modes in the order setup tries them, with the engine's names.
RENDERERS = {'Direct3D 12': 'd3d12', 'Vulkan': 'vulkan', 'Direct3D 11': 'd3d11'}
PROGRESS = 'SMASH_ROYALE_PROGRESS '


def load_settings(path):
    try:
        value = json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


def save_settings(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix('.tmp')
    temporary.write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')
    temporary.replace(path)
    if os.name != 'nt':
        path.chmod(0o600)


def label(mapping, value, default):
    """The menu name for an engine value, such as 'Battle Royale' for 'survival'."""
    return next((name for name, known in mapping.items() if known == value), default)


# --- The worker process -----------------------------------------------------------

def engine_options(job):
    """What holds for every way of starting the engine on this computer."""
    options = {}
    if job.get('backend') in RENDERERS.values():
        options['MELEE_BACKEND'] = job['backend']
    if job.get('cache'):
        options['MELEE_CACHE_DIR'] = job['cache']
    if job.get('hidden'):  # Automatic checks play without a window or sound.
        options['MELEE_OFFSCREEN'] = '1'
    return options


def play_environment(job, installation, metadata, profile):
    from player_play import environment
    env = environment(installation, metadata, profile, int(job['fighters']), job['character'], job['mode'], job['items'],
                      seed=job.get('seed', 1), seconds=job.get('seconds', 300), name=job.get('name', ''), rules=job.get('rules'))
    if job.get('show_controls'):
        env['MELEE3D_OPEN_CONTROLS'] = '1'
    env.update(engine_options(job))
    return env


def play_match(job, installation, log, progress):
    """Open the game at its title screen, or straight at the fighter grid for a lobby."""
    from player_graphics import prepare_graphics
    from player_install import ready_install
    from player_menu import read_options, read_request
    from player_pictures import picture
    from player_play import binary_path
    from player_session import session_lock
    progress(5, 'Checking game files…')
    metadata = ready_install(installation)
    binary = binary_path(Path(job['binary']) if job.get('binary') else None)
    profile = Path(job['profile'])
    profile.mkdir(parents=True, exist_ok=True)
    env = play_environment(job, installation, metadata, profile)
    with session_lock(profile):
        prepare_graphics(binary, dict(env, MELEE_OFFSCREEN='1'), profile, progress)
    choosing = job['task'] == 'choose'
    env.update(MELEE_WINDOW_TITLE=APP, MELEE3D_NATIVE_MENUS='1', MELEE_BOOT_SCENE='melee' if choosing else 'title',
               MELEE_NO_ATTRACT='1', MELEE3D_NATIVE_STAGE_PREVIEW=str(picture(installation, 'delfino')))
    if choosing:
        env['MELEE3D_NATIVE_PICK_FILE'] = str(profile / 'choice.json')
        if job.get('menu_state'):
            env.update(MELEE3D_NATIVE_MENU_STATE=job['menu_state'], MELEE3D_NATIVE_MENU_OUTPUT=job['menu_output'])
    else:
        request = profile / 'menu-request.txt'
        request.unlink(missing_ok=True)
        env.update(MELEE3D_NATIVE_MENU_SETTINGS=job.get('menu_settings', str(profile / 'native-menu.state')),
                   MELEE3D_NATIVE_MENU_REQUEST=str(request))
    if job.get('frontend_check'):
        env.update(MELEE3D_NATIVE_FRONTEND_CHECK=job['frontend_check'], MELEE3D_NATIVE_MENU_CHECK='roster')
    if job.get('frames'):
        env['MELEE_EXIT_AFTER_FRAMES'] = str(job['frames'])
    progress(100, 'Playing')
    output = profile / 'stdout.txt'
    with session_lock(profile):
        with output.open('w', encoding='utf-8') as stream:
            code = subprocess.run(game_command(binary, metadata['melee_path']), cwd=profile, env=env,
                                  stdout=stream, stderr=subprocess.STDOUT).returncode
        # The profile is reused by the next launch; keep this session's own copy.
        shutil.copyfile(output, log.with_suffix('.game.log'))
    if code:
        error = RuntimeError(f'The game closed unexpectedly (code {code}).')
        error.recovery = 'graphics'
        raise error
    if choosing:
        return dict(choice=load_settings(profile / 'choice.json'))
    chosen = re.findall(r'M3D MENU CHOICE character=\d+ name=(\w+)', output.read_text(encoding='utf-8', errors='replace'))
    return dict(request=read_request(request), options=read_options(Path(env['MELEE3D_NATIVE_MENU_SETTINGS'])),
                choice={'character': chosen[-1]} if chosen else {})


def play_room(job, installation, progress):
    from player_multiplayer import configure_installation, run
    progress(5, 'Checking game files…')
    configure_installation(installation, Path(job['binary']) if job.get('binary') else None)
    progress(100, 'Connecting to the match…')
    report = {}
    if not run(job['invite'], job['host'], job['port'], job['seat'], script=job.get('script', False), report_callback=report.update,
               options=engine_options(job)):
        raise RuntimeError('The match stopped. Check that everyone is still connected, then try again.')
    return dict(options=report.get('options'))


def explain(error):
    """Words for the player; the traceback is in the log for a problem report."""
    if isinstance(error, subprocess.CalledProcessError):
        return f'A helper program ({Path(str(error.cmd[0])).stem}) stopped with code {error.returncode}. Try again; if it keeps happening, save a problem report.'
    if isinstance(error, OSError) and error.errno is not None:
        if error.errno == 28 or getattr(error, 'winerror', None) == 112:
            return 'This disk is full. Free some space and try again.'
        name = Path(str(error.filename)).name if error.filename else 'a file'
        if isinstance(error, PermissionError):
            return f'Smash Royale isn’t allowed to change “{name}”. Close programs that may be using it, then try again.'
        return f'Smash Royale couldn’t read or write “{name}”. Try again; if it keeps happening, save a problem report.'
    # These come from Python itself, so their words mean nothing to a player.
    internal = isinstance(error, (UnicodeError, json.JSONDecodeError))
    if not internal and isinstance(error, (ValueError, RuntimeError, TimeoutError, InterruptedError, OSError)) and str(error):
        return str(error)
    return f'Something unexpected went wrong ({type(error).__name__}). Try again; if it keeps happening, save a problem report.'


def worker(job_path):
    """Heavy work stays outside the window's process; failures keep the previous install."""
    job = load_settings(job_path)
    home = use_home(job.get('home'))
    if job['task'] == 'install-game' and os.name != 'nt':
        if os.getpgrp() != os.getpid():
            os.setsid()

        def cancel(signum, frame):
            signal.signal(signal.SIGTERM, signal.SIG_IGN)
            os.killpg(os.getpgrp(), signal.SIGTERM)
            raise InterruptedError('Setup was cancelled.')
        signal.signal(signal.SIGTERM, cancel)
    log = Path(job['log'])
    log.parent.mkdir(parents=True, exist_ok=True)
    result = {'ok': False}
    with log.open('w', encoding='utf-8', buffering=1) as stream:
        sys.stdout = sys.stderr = stream

        def progress(value, message):
            print(PROGRESS + json.dumps({'value': value, 'message': message}), flush=True)
        try:
            tool_environment()
            installation = Path(job.get('installation') or home / 'game-data')
            if job['task'] == 'install-game':
                from player_deploy import install_game
                result = dict(app=install_game(job, progress))
            elif job['task'] == 'room':
                result = play_room(job, installation, progress)
            elif job['task'] in ('play', 'choose'):
                result = play_match(job, installation, log, progress)
            elif job['task'] == 'verify':
                from player_install import verify_install
                verify_install(installation)
                result = {}
            else:
                raise ValueError('Unknown launcher task')
            result = dict(result, ok=True)
        except Exception as error:
            traceback.print_exc()
            result = dict(ok=False, error=explain(error), log=str(log), recovery=getattr(error, 'recovery', None))
        finally:
            save_settings(Path(job['result']), result)
    return 0 if result['ok'] else 1


# --- Starting the worker ------------------------------------------------------------

def spawn(job, home):
    """Start a worker for one job; returns the job file and the running process."""
    identity = time.strftime('%Y%m%d-%H%M%S') + '-' + uuid.uuid4().hex[:6]
    base = Path(home) / 'logs' / identity
    base.parent.mkdir(parents=True, exist_ok=True)
    tidy_logs(base.parent)
    path = base.with_suffix('.job.json')
    job.update(home=str(home), log=str(base.with_suffix('.log')), result=str(base.with_suffix('.result.json')))
    save_settings(path, job)
    command = [sys.executable] + ([] if getattr(sys, 'frozen', False) else [str(Path(__file__).resolve())])
    return path, subprocess.Popen(command + ['--worker', str(path)], stdin=subprocess.DEVNULL, start_new_session=os.name != 'nt')


def tidy_logs(directory, keep=60):
    """Keep recent logs for problem reports without letting them pile up."""
    files = sorted((p for p in directory.glob('*') if p.is_file()), key=lambda p: p.stat().st_mtime)
    for path in files[:-keep]:
        try:
            path.unlink()
        except OSError:
            pass


class ProgressLog:
    """Follow a worker's progress lines."""

    def __init__(self, path):
        self.log = NewLines(path)
        self.value, self.message = 0, ''

    def read(self):
        for line in self.log.read():
            if line.startswith(PROGRESS):
                try:
                    row = json.loads(line[len(PROGRESS):])
                except ValueError:
                    continue
                self.value, self.message = row['value'], row['message']
        return self.value, self.message


def play_job(home, settings, show_controls=False):
    """The game opens at its own title screen with the choices made last time."""
    from native_lineup import PLAYERS
    from player_lobby import player_name
    characters = {NAMES.get(name, name.title()): name for name, _, _ in PLAYERS}
    minutes = str(settings.get('minutes', 5))
    try:
        name = player_name(settings.get('nickname', ''))
    except ValueError:
        name = ''
    profile = home / 'profiles/offline'
    return dict(task='play', installation=str(settings.get('installation') or home / 'game-data'),
                profile=str(profile), cache=str(profile / 'cache'), menu_settings=str(home / 'native-menu.state'),
                character=characters.get(settings.get('character'), 'sonic'), fighters=32,
                mode=MODES.get(settings.get('mode'), 'survival'), items=ITEMS.get(settings.get('items'), 'medium'),
                seconds=int(minutes) * 60 if minutes.isdigit() and int(minutes) <= 99 else 300,
                backend=RENDERERS.get(settings.get('renderer')), rules=settings.get('rules'),
                name=name, seed=secrets.randbits(32), show_controls=show_controls)


def remember(settings, result):
    """Carry the fighter and rules picked inside the game over to the next launch."""
    chosen = (result.get('choice') or {}).get('character')
    if chosen:
        settings['character'] = NAMES.get(chosen, chosen.title())
    if options := result.get('options'):
        settings.update(mode=label(MODES, options['mode'], 'Battle Royale'), items=label(ITEMS, options['items'], 'Medium'),
                        minutes=options['seconds'] // 60)
        if 'rules' in options:
            from player_rules import validate
            settings['rules'] = validate(options['rules'])
    return settings


def setup_program():
    """The setup window that came with this copy of the game, if it is still there."""
    executable = Path(sys.executable)
    if not getattr(sys, 'frozen', False):
        return None
    if sys.platform == 'darwin':
        path = executable.parent.parent / 'Helpers/Smash Royale Setup.app'
        return ['open', str(path)] if path.is_dir() else None
    path = executable.parent.parent / 'Setup/Smash Royale Setup.exe'
    return [str(path), '--setup'] if path.is_file() else None


def open_setup():
    """Open setup to import or repair game files. False if it can't be found."""
    command = setup_program()
    if not command:
        return False
    subprocess.Popen(command, stdin=subprocess.DEVNULL, start_new_session=os.name != 'nt')
    return True


# --- The window ------------------------------------------------------------------------

def use_real_pixels():
    """Without this, Windows enlarges windows as blurry pictures on sharp displays."""
    if sys.platform != 'win32':
        return
    import ctypes
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        ctypes.windll.user32.SetProcessDPIAware()


def pixels(root):
    """A function from sizes at 100% to sizes on this display."""
    scale = root.winfo_fpixels('1i') / 96 if sys.platform == 'win32' else 1
    return lambda size: round(size * scale)


def activate():
    """Make this the active app on a Mac, where only the game itself has a Dock icon to click."""
    if sys.platform != 'darwin':
        return
    import ctypes
    from ctypes import CFUNCTYPE, c_bool, c_void_p
    runtime = ctypes.CDLL('/usr/lib/libobjc.A.dylib')
    runtime.objc_getClass.restype = runtime.sel_registerName.restype = c_void_p
    app = CFUNCTYPE(c_void_p, c_void_p, c_void_p)(('objc_msgSend', runtime))(
        runtime.objc_getClass(b'NSApplication'), runtime.sel_registerName(b'sharedApplication'))
    CFUNCTYPE(None, c_void_p, c_void_p, c_bool)(('objc_msgSend', runtime))(
        app, runtime.sel_registerName(b'activateIgnoringOtherApps:'), True)


def come_forward(window):
    window.deiconify()
    window.lift()
    activate()
    window.focus_force()


class Launcher:
    """A small window for waiting, problems and room codes. The game supplies every other screen."""

    def __init__(self, root, home=None, autoplay=True):
        from native_lineup import PLAYERS
        self.root, self.autoplay = root, autoplay
        self.home = use_home(home)
        self.config = self.home / 'launcher.json'
        self.settings = load_settings(self.config)
        self.installation = installed_game(self.home)
        self.fighters = [name for name, _, _ in PLAYERS]
        self.process = self.job = self.job_path = self.log = None
        self.busy = self.cancelled = False
        self.humans = 2
        self.lobby_host = self.lobby_client = self.lobby_state = None
        self.room_launched = self.native_lobby_started = False
        self.build_window()
        if autoplay:
            self.play_screen()

    def build_window(self):
        import tkinter as tk
        from tkinter import ttk
        root = self.root
        px = self.px = pixels(root)
        root.title(APP)
        if sys.platform == 'win32' and (payload() / 'assets/SmashRoyale.ico').is_file():
            root.iconbitmap(default=str(payload() / 'assets/SmashRoyale.ico'))
        root.resizable(False, False)
        root.protocol('WM_DELETE_WINDOW', self.close)
        style = ttk.Style()
        wanted = 'aqua' if sys.platform == 'darwin' else 'vista'
        if wanted in style.theme_names():
            style.theme_use(wanted)
        family = 'TkDefaultFont' if sys.platform == 'darwin' else 'Segoe UI'
        style.configure('Heading.TLabel', font=(family, 15, 'bold'))
        frame = ttk.Frame(root, padding=px(24))
        frame.pack(fill='both', expand=True)
        self.heading, self.status = tk.StringVar(value='Getting ready…'), tk.StringVar()
        ttk.Label(frame, textvariable=self.heading, style='Heading.TLabel').pack(anchor='w')
        ttk.Label(frame, textvariable=self.status, wraplength=px(420), justify='left', width=58).pack(anchor='w', pady=(px(8), px(12)))
        self.progress = ttk.Progressbar(frame, maximum=100, length=px(420))
        self.progress.pack(fill='x')
        self.buttons = ttk.Frame(frame)
        self.buttons.pack(fill='x', pady=(px(18), 0))

    def set_buttons(self, *choices):
        """Right-aligned buttons, the most useful one last."""
        from tkinter import ttk
        for widget in self.buttons.winfo_children():
            widget.destroy()
        for text, command in reversed(choices):
            ttk.Button(self.buttons, text=text, command=command).pack(side='right', padx=(self.px(8), 0))

    # Playing

    def play_screen(self):
        if not self.busy and self.autoplay:
            self.root.after(0, self.play)

    def play(self, show_controls=False):
        self.start(play_job(self.home, self.settings, show_controls))

    def start(self, job):
        if self.busy:
            return
        try:
            path, process = spawn(job, self.home)
        except OSError as error:
            self.problem(str(error))
            return
        self.adopt(job, path, process)

    def adopt(self, job, path, process):
        """Follow a worker, including one that was started before this window existed."""
        self.job, self.job_path, self.process = job, path, process
        self.log = ProgressLog(job['log'])
        self.busy, self.cancelled = True, False
        self.heading.set('Getting ready…')
        self.progress['value'] = 0
        self.progress.pack(fill='x', before=self.buttons)
        self.set_buttons(('Stop', self.stop))
        self.root.after(100, self.poll)

    def poll(self):
        value, message = self.log.read()
        self.progress['value'] = value
        self.status.set(message)
        if self.process.poll() is None:
            if value >= 100:
                self.root.withdraw()
            self.root.after(150, self.poll)
            return
        # The next step may start another worker straight away, so clean up
        # this one's job file by name rather than through self.job_path.
        finished, job = self.job_path, self.job
        self.busy = False
        result = load_settings(Path(job['result']))
        if job['task'] == 'choose' and job.get('menu_state'):
            self.finish_fighter_menu()
        if result.get('ok'):
            self.finished(job, result)
        else:
            if job['task'] in ('room', 'choose'):
                self.leave_lobby()
            if self.cancelled:
                self.root.destroy()
            else:
                self.problem(result.get('error') or 'The game stopped unexpectedly.', result.get('recovery'))
        finished.unlink(missing_ok=True)

    def finished(self, job, result):
        remember(self.settings, result)
        self.humans = (result.get('options') or {}).get('humans', self.humans)
        save_settings(self.config, self.settings)
        if job['task'] == 'room':
            self.leave_lobby()
            self.play_screen()
        elif job['task'] == 'choose':
            state = self.lobby_host.snapshot() if self.lobby_host else self.lobby_state or {}
            if not state.get('running'):
                self.leave_lobby()
                self.play_screen()
        elif result.get('request'):
            self.native_request(result['request'])
        else:
            self.root.destroy()

    def native_request(self, request):
        """What the player picked in the game's main menu before it closed."""
        action = request['action']
        if action == 'host':
            self.host_lobby()
        elif action == 'join':
            self.ask_for_code()
        elif action == 'files':
            self.setup()
        else:
            self.root.destroy()

    def problem(self, message, recovery=None):
        self.progress.pack_forget()
        come_forward(self.root)
        self.heading.set('Smash Royale couldn’t continue')
        self.status.set(message)
        choices = [('Save problem report…', self.report)]
        if recovery == 'discs':
            choices.append(('Open Setup', self.setup))
        else:
            if recovery == 'graphics' and sys.platform == 'win32':
                following = self.next_renderer()
                choices.append((f'Use {following} instead', lambda: self.use_renderer(following)))
            choices.append(('Try again', self.play))
        self.set_buttons(*choices)

    def next_renderer(self):
        names = list(RENDERERS)
        current = self.settings.get('renderer')
        return names[(names.index(current) + 1) % len(names)] if current in names else names[1]

    def use_renderer(self, name):
        self.settings['renderer'] = name
        save_settings(self.config, self.settings)
        self.play()

    def setup(self):
        if open_setup():
            self.root.destroy()
            return
        from tkinter import messagebox
        messagebox.showinfo(APP, 'Open Smash Royale Setup, the file you downloaded, to choose your game discs again.', parent=self.root)
        self.root.destroy()

    def report(self):
        from player_report import save_report
        try:
            path = save_report(self.home)
        except OSError as error:
            self.status.set(f'The report couldn’t be saved: {error}')
            return
        self.status.set(f'Saved {path.name} in your {path.parent.name} folder. It has logs and computer details, no game files. '
                        'Attach it to a new issue on the Smash Royale GitHub page.')

    # Lobbies

    def room_identity(self):
        from native_compatibility import sha
        from player_play import binary_path
        metadata = load_settings(self.installation / 'player-install.json')
        if not metadata:
            raise ValueError('Choose your game discs in Smash Royale Setup first.')
        return dict(executable=sha(binary_path()), melee=metadata['melee_sha256'],
                    game_files={k: v for k, v in metadata['files'].items() if not k.endswith(('.json', '.log', '.wav'))})

    def host_lobby(self):
        from player_lobby import Host
        from player_multiplayer import create
        job = play_job(self.home, self.settings)
        try:
            identity = self.room_identity()
            options = dict(humans=self.humans, fighters=job['fighters'], mode=job['mode'], items=job['items'],
                           seconds=job['seconds'], rules=job['rules'])

            def room(characters, settings):
                return create(settings['humans'], settings['fighters'], characters, settings['mode'], settings['items'],
                              seed=secrets.randbits(32), frames=0, identity=identity, seconds=settings['seconds'],
                              names=settings['names'], rules=settings.get('rules'), selection=settings.get('selection'))
            self.lobby_host = Host(identity, room, job['character'], options, nickname=job['name'])
        except (ValueError, OSError) as error:
            self.problem(str(error))
            return
        self.share_code()
        self.enter_lobby()

    def share_code(self):
        """Show the room code, with a choice of address when a VPN adds a second one."""
        import tkinter as tk
        from tkinter import ttk
        from player_lobby import addresses
        host, choices, px = self.lobby_host, addresses(), self.px
        self.root.withdraw()
        window = tk.Toplevel(self.root)
        window.title('Room code')
        window.resizable(False, False)
        frame = ttk.Frame(window, padding=px(24))
        frame.pack()
        ttk.Label(frame, text='Send this code to your friends', style='Heading.TLabel').pack(anchor='w')
        system = 'Macs' if sys.platform == 'darwin' else 'Windows PCs'
        ttk.Label(frame, text='It works on the same network, or over a VPN such as Tailscale or ZeroTier. '
                              f'Everyone needs the same version of Smash Royale, and only {system} can join this room.', wraplength=px(420), justify='left').pack(anchor='w', pady=(px(6), px(12)))
        code = tk.StringVar(value=host.code)

        def copy():
            self.root.clipboard_clear()
            self.root.clipboard_append(code.get())
            copied.set('Copied')
        ttk.Entry(frame, textvariable=code, state='readonly', width=58).pack(fill='x')
        if len(choices) > 1:
            row = ttk.Frame(frame)
            row.pack(fill='x', pady=(px(10), 0))
            ttk.Label(row, text='Friends connect to').pack(side='left')
            picker = ttk.Combobox(row, values=choices, state='readonly', width=18)
            picker.set(host.address)
            picker.pack(side='left', padx=px(8))

            def change(event=None):
                code.set(host.use_address(picker.get()))
                copy()
            picker.bind('<<ComboboxSelected>>', change)
        copied = tk.StringVar()
        row = ttk.Frame(frame)
        row.pack(fill='x', pady=(px(18), 0))
        ttk.Button(row, text='Choose your fighter', command=window.destroy).pack(side='right')
        ttk.Button(row, text='Copy code', command=copy).pack(side='right', padx=px(8))
        ttk.Label(row, textvariable=copied).pack(side='right')
        copy()
        come_forward(window)
        self.root.wait_window(window)

    def ask_for_code(self):
        from tkinter import simpledialog
        activate()
        code = simpledialog.askstring('Join a room', 'Paste the room code from your friend:', parent=self.root)
        if code:
            self.join_lobby(code)
        else:
            self.play_screen()

    def join_lobby(self, code):
        from player_lobby import Client
        job = play_job(self.home, self.settings)
        try:
            self.lobby_client = Client(code, self.room_identity(), job['character'], nickname=job['name'])
        except (ValueError, OSError) as error:
            self.problem(str(error))
            return
        self.enter_lobby()

    def enter_lobby(self):
        self.room_launched = self.native_lobby_started = False
        if self.lobby_host:
            self.lobby_host.set_ready(False)
        self.root.withdraw()
        self.root.after(150, self.poll_lobby)

    def choose_fighter(self):
        """Open the game's own fighter grid for a lobby."""
        if self.busy or not (self.lobby_host or self.lobby_client):
            return
        from player_menu import write_state
        profile = self.home / 'profiles/lobby-menu'
        profile.mkdir(parents=True, exist_ok=True)
        (profile / 'choice.json').unlink(missing_ok=True)
        self.native_lobby_started = True
        if self.lobby_host:
            self.lobby_host.set_ready(False)
        else:
            self.lobby_client.ready(False)
        self.menu_state_path, self.menu_output_path = profile / 'lobby.state', profile / 'cursor.state'
        self.menu_output_path.unlink(missing_ok=True)
        self.last_menu_choice = None
        write_state(self.menu_state_path, self.lobby_state)
        job = play_job(self.home, self.settings)
        job.update(task='choose', profile=str(profile), menu_state=str(self.menu_state_path), menu_output=str(self.menu_output_path))
        self.start(job)

    def finish_fighter_menu(self):
        """Closing the fighter grid withdraws Ready unless the room has started.

        The grid's last output must not make the player ready again on the
        next lobby update.
        """
        state = self.lobby_host.snapshot() if self.lobby_host else self.lobby_state
        if state and state.get('running'):
            return
        self.menu_output_path.unlink(missing_ok=True)
        self.last_menu_choice = None
        if self.lobby_host:
            self.lobby_host.set_ready(False)
        elif self.lobby_client:
            self.lobby_client.ready(False)

    def poll_lobby(self):
        if not self.lobby_host and not self.lobby_client:
            return
        state = self.lobby_host.snapshot() if self.lobby_host else self.lobby_state
        if self.lobby_client:
            while not self.lobby_client.events.empty():
                state = self.lobby_client.events.get()
        if state:
            self.lobby_state = state
            if state.get('error'):
                self.leave_lobby()
                self.problem(state['error'])
                return
            if not self.native_lobby_started and not self.busy and not state.get('running'):
                self.choose_fighter()
            if self.native_lobby_started:
                self.follow_fighter_menu(state)
            if state.get('running') and not self.room_launched and not self.busy:
                self.room_launched = True
                job = play_job(self.home, self.settings)
                self.start(dict(task='room', installation=str(self.installation), backend=job['backend'], cache=job['cache'],
                                invite=state['invite'], port=state['port'], seat=state['seat'],
                                host='127.0.0.1' if self.lobby_host else self.lobby_client.address))
        if not self.room_launched:
            self.root.after(100, self.poll_lobby)

    def follow_fighter_menu(self, state):
        """Pass cursors and choices between the game's fighter grid and the lobby."""
        from player_menu import read_selection, write_state
        write_state(self.menu_state_path, state)
        choice = read_selection(self.menu_output_path)
        if choice and choice != self.last_menu_choice and not state.get('running'):
            self.last_menu_choice = choice
            character, x, y = choice['character'], choice['x'], choice['y']
            if character in self.fighters:
                remember(self.settings, dict(choice=choice))
                save_settings(self.config, self.settings)
            if self.lobby_host:
                if choice['ready']:
                    self.lobby_host.set_ready(True, character, costume=choice['costume'], cpu=choice['cpu'])
                else:
                    self.lobby_host.choose(character, x, y, costume=choice['costume'], cpu=choice['cpu'])
            elif choice['ready']:
                self.lobby_client.ready(True, character, costume=choice['costume'])
            else:
                self.lobby_client.choose(character, x, y, costume=choice['costume'])
        players = state.get('players', [])
        if self.lobby_host and not state.get('running') and len(players) == state['options']['humans'] and all(p['ready'] for p in players):
            self.lobby_host.start()

    def leave_lobby(self):
        if self.lobby_client:
            self.lobby_client.close()
        if self.lobby_host:
            self.lobby_host.close()
        self.lobby_client = self.lobby_host = self.lobby_state = None
        self.room_launched = self.native_lobby_started = False

    # Leaving

    def stop(self):
        if not self.process or self.process.poll() is not None:
            return
        self.cancelled = True
        if os.name == 'nt':
            subprocess.run(['taskkill', '/PID', str(self.process.pid), '/T', '/F'], capture_output=True)
        else:
            try:
                os.killpg(self.process.pid, signal.SIGTERM)
            except ProcessLookupError:
                pass
        self.status.set('Stopping…')

    def close(self):
        self.stop()
        self.leave_lobby()
        self.root.destroy()


def continue_desktop(installation, request, character='sonic'):
    """Carry on with a menu choice when the game was started from the command line."""
    import tkinter as tk
    use_real_pixels()
    root = tk.Tk()
    app = Launcher(root, autoplay=False)
    root.withdraw()
    app.installation, app.autoplay = Path(installation), True
    remember(app.settings, dict(choice={'character': character}, options={k: v for k, v in request.items() if k != 'action'}))
    app.settings['installation'] = str(installation)
    app.humans = request.get('humans', 2)
    app.native_request(request)
    root.mainloop()


def open_game(home):
    """Start playing. A window appears only if that takes a while, fails, or needs an answer."""
    config = home / 'launcher.json'
    settings = load_settings(config)
    installed = (installed_game(home) / 'player-install.json').is_file()
    if not installed and open_setup():
        return 0
    job = path = process = None
    if installed:
        job = play_job(home, settings)
        path, process = spawn(job, home)
        log, patience = ProgressLog(job['log']), time.monotonic() + 2.5
        while process.poll() is None:
            if log.read()[0] >= 100:
                process.wait()
            elif time.monotonic() > patience:
                break
            else:
                time.sleep(.05)
        result = load_settings(job['result']) if process.poll() is not None else {}
        if result.get('ok') and (result.get('request') or {}).get('action', 'quit') == 'quit':
            save_settings(config, remember(settings, result))
            path.unlink(missing_ok=True)
            return 0
    import tkinter as tk
    use_real_pixels()
    root = tk.Tk()
    app = Launcher(root, home, autoplay=False)
    app.autoplay = True
    if installed:
        app.adopt(job, path, process)
        come_forward(root)
    else:
        app.problem('Your game files aren’t set up on this computer yet.', 'discs')
    root.mainloop()
    return 0


def main():
    from player_windows_install import keep_installer_mutex
    keep_installer_mutex()
    parser = argparse.ArgumentParser(description='Open Smash Royale.')
    parser.add_argument('--home', type=Path, help='keep game files, settings and logs in this folder instead')
    parser.add_argument('--game', action='store_true', help=argparse.SUPPRESS)
    parser.add_argument('--setup', action='store_true', help='open setup instead of the game')
    parser.add_argument('--worker', type=Path, help=argparse.SUPPRESS)
    parser.add_argument('--identify', nargs='+', type=Path, help=argparse.SUPPRESS)
    parser.add_argument('--report', type=Path, help=argparse.SUPPRESS)
    parser.add_argument('--smoke', type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args()
    home = use_home(args.home)
    if args.worker:
        return worker(args.worker)
    if args.identify:
        from player_discs import survey
        tool_environment()
        print(json.dumps(survey(args.identify)), flush=True)
        return 0
    if args.report:
        from player_report import save_report
        save_report(home, args.report)
        return 0
    program = Path(sys.executable).parent
    is_game = (program / 'game-app.json').exists() or (program.parent / 'Resources/game-app.json').exists()
    if args.setup or (getattr(sys, 'frozen', False) and not is_game and not args.game):
        from player_setup import main as setup_main
        return setup_main(home, args.smoke)
    if args.smoke:
        from native_lineup import PLAYERS
        import tkinter as tk
        root = tk.Tk()
        Launcher(root, home, autoplay=False)
        root.update()
        root.destroy()
        save_settings(args.smoke, dict(ok=True, frozen=bool(getattr(sys, 'frozen', False)), payload=str(payload()),
                                       characters=len(PLAYERS), python=sys.version.split()[0], platform=sys.platform, utf8=bool(sys.flags.utf8_mode)))
        return 0
    return open_game(home)


if __name__ == '__main__':
    raise SystemExit(main())
