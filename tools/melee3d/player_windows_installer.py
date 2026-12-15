#!/usr/bin/env python3
"""Build the Windows download: one setup program for Windows 10 and 11.

    python3 tools/melee3d/player_windows_installer.py OUTPUT-FOLDER

Run native_windows.py and player_windows_tools.py first (see BUILDING.md).
Two of the tools involved, PyInstaller and Inno Setup, are Windows programs.
They run in the CrossOver bottle named by SMASH_ROYALE_BOTTLE, with the Python
named by SMASH_ROYALE_WINDOWS_PYTHON.
"""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time

from native_compatibility import BOTTLE, ROOT, WORK, crossover, sha, windows_path
from native_windows import BUILD as ENGINE, verify_build
from player_release import WINDOWS_LIBRARIES, copy_resources, copy_tools, finish
from player_release_metadata import BUILD, REPOSITORY, VERSION, WINDOWS_DOWNLOAD

DEPENDENCIES = WORK / 'windows-deps'
INNO_VERSION = '6.7.4'
INNO_SHA256 = 'a549929319f9120716677c685535ca4671e4b937b5fdc87e2585f32d8eb30e8c'
INNO_URL = f'https://github.com/jrsoftware/issrc/releases/download/is-6_7_4/innosetup-{INNO_VERSION}.exe'
INNO = r'C:\SmashRoyaleBuildTools\InnoSetup6'
PYTHON = os.environ.get('SMASH_ROYALE_WINDOWS_PYTHON', r'C:\SmashRoyaleBuildTools\Python312\python.exe')
MICROSOFT = ('VCRUNTIME140.dll', 'VCRUNTIME140_1.dll', 'MSVCP140.dll', 'MSVCP140_ATOMIC_WAIT.dll')
# Libraries that are part of every supported Windows version.
WINDOWS = set('advapi32 avicap32 avrt bcrypt bcryptprimitives cfgmgr32 comctl32 comdlg32 crypt32 d3d11 d3d12 dbghelp dwmapi dxgi gdi32 '
              'hid imm32 iphlpapi kernel32 msimg32 msvcrt ncrypt netapi32 ntdll ole32 oleaut32 powrprof propsys rpcrt4 setupapi shell32 '
              'shlwapi ucrtbase user32 userenv uxtheme version winhttp winmm ws2_32'.split())


def check_libraries(directory):
    """Every DLL a program asks for must be in the package or part of Windows."""
    programs = [p for p in Path(directory).iterdir() if p.suffix.lower() in ('.exe', '.dll', '.pyd')]
    supplied, missing = {p.name.lower() for p in programs}, set()
    for program in programs:
        listing = subprocess.check_output(['x86_64-w64-mingw32-objdump', '-p', str(program)], text=True, errors='replace')
        for name in map(str.lower, re.findall(r'DLL Name:\s*(\S+)', listing)):
            if name not in supplied and name.removesuffix('.dll') not in WINDOWS and not name.startswith(('api-ms-win-', 'ext-ms-')):
                missing.add(f'{program.name} needs {name}')
    if missing:
        raise ValueError('Missing from the Windows package: ' + '; '.join(sorted(missing)))


def microsoft_runtime():
    """The Visual C++ files Microsoft allows programs to carry, from its own installer."""
    out = DEPENDENCIES / 'vcredist'
    out.mkdir(parents=True, exist_ok=True)
    wanted = {name.lower(): name for name in MICROSOFT}
    if all((out / name).is_file() for name in MICROSOFT):
        return out
    data = (DEPENDENCIES / 'vc_redist.x64.exe').read_bytes()
    with tempfile.TemporaryDirectory() as temporary:
        for number, start in enumerate(reversed([m.start() for m in re.finditer(b'MSCF', data)])):
            folder = Path(temporary) / str(number)
            folder.mkdir()
            cabinet = folder / 'part.cab'
            cabinet.write_bytes(data[start:])
            subprocess.run(['cabextract', '-q', '-d', str(folder), str(cabinet)], capture_output=True)
            for nested in list(folder.iterdir()):
                subprocess.run(['cabextract', '-q', '-d', str(folder), '-F', '*_amd64', str(nested)], capture_output=True)
            for path in folder.iterdir():
                if path.name.endswith('_amd64') and (name := wanted.get(path.name.removesuffix('_amd64').lower())):
                    shutil.copy2(path, out / name)
            if all((out / name).is_file() for name in MICROSOFT):
                return out
    raise ValueError('The Visual C++ runtime could not be unpacked')


def make_payload(payload):
    """The engine and helper programs, ready to be frozen with the launcher."""
    verify_build()
    programs = payload / 'bin'
    programs.mkdir(parents=True)
    runtime = microsoft_runtime()
    for name in ('melee.exe',) + WINDOWS_LIBRARIES:
        shutil.copy2((runtime if name in MICROSOFT else ENGINE) / name, programs / name)
    shutil.copy2(WORK / 'windows-import-tools/resource_dasm/smssynth.exe', programs / 'smssynth.exe')
    shutil.copy2(DEPENDENCIES / 'xdelta-build/xdelta3.exe', programs / 'xdelta3.exe')
    shutil.copy2(DEPENDENCIES / '7zip/x64/7za.exe', programs / '7zz.exe')
    for name in ('melee.exe', 'smssynth.exe', 'xdelta3.exe'):
        subprocess.run(['x86_64-w64-mingw32-strip', str(programs / name)], check=True)
    check_libraries(programs)
    copy_resources(programs / 'resources', 'windows')
    copy_tools(payload, 'windows')
    finish(payload, 'windows')


def details(program, description):
    """What Windows shows for a program in its Properties and security prompts."""
    return {'CompanyName': 'Smash Royale', 'FileDescription': description, 'FileVersion': VERSION, 'InternalName': program,
            'OriginalFilename': program, 'ProductName': 'Smash Royale', 'ProductVersion': VERSION, 'LegalCopyright': REPOSITORY}


def numbers():
    return tuple(int(part) for part in VERSION.split('.')) + (int(BUILD),)


def freeze(work, payload, bottle):
    """Pack the launcher, importer, setup window and engine with their own Python."""
    version = work / 'version.txt'
    strings = ', '.join(f'StringStruct({key!r}, {value!r})' for key, value in details('Smash Royale.exe', 'Smash Royale').items())
    version.write_text(f'''VSVersionInfo(ffi=FixedFileInfo(filevers={numbers()}, prodvers={numbers()}, mask=0x3f, flags=0x0, OS=0x40004, fileType=0x1),
  kids=[StringFileInfo([StringTable('040904B0', [{strings}])]), VarFileInfo([VarStruct('Translation', [1033, 1200])])])
''', encoding='utf-8')
    subprocess.run(wine(bottle) + [PYTHON, '-m', 'PyInstaller', '--noconfirm', '--clean', '--windowed', '--log-level', 'WARN',
                    '--name', 'Smash Royale Setup', '--icon', windows_path(ROOT / 'assets/SmashRoyale.ico'), '--version-file', windows_path(version),
                    '--distpath', windows_path(work / 'dist'), '--workpath', windows_path(work / 'work'), '--specpath', windows_path(work),
                    '--python-option', 'X utf8', '--hidden-import', 'encodings.cp932', '--hidden-import', 'encodings.shift_jis',
                    windows_path(ROOT / 'tools/melee3d/player_launcher.py')], check=True, env=dict(os.environ, WINEDEBUG='-all'))
    frozen = work / 'dist/Smash Royale Setup'
    check_libraries(frozen / '_internal')
    # Added afterwards, so that PyInstaller doesn't collect the engine's libraries a second time.
    shutil.move(str(payload), frozen / '_internal/payload')
    return frozen


def bootstrap(work, target):
    """The small program behind the shortcuts; it opens the game, or setup until there is one."""
    strings = '\n'.join(f'      VALUE "{key}", "{value}"' for key, value in details('Smash Royale.exe', 'Smash Royale').items())
    version = ','.join(map(str, numbers()))
    resources = work / 'launcher.rc'
    resources.write_text(f'''1 24 "{ROOT / 'native/windows/launcher.manifest'}"
1 ICON "{ROOT / 'assets/SmashRoyale.ico'}"
1 VERSIONINFO
FILEVERSION {version}
PRODUCTVERSION {version}
FILEOS 0x40004
FILETYPE 0x1
BEGIN
  BLOCK "StringFileInfo"
  BEGIN
    BLOCK "040904b0"
    BEGIN
{strings}
    END
  END
  BLOCK "VarFileInfo"
  BEGIN
    VALUE "Translation", 0x409, 1200
  END
END
''')
    compiled = work / 'launcher-resources.o'
    subprocess.run(['x86_64-w64-mingw32-windres', str(resources), str(compiled)], check=True)
    subprocess.run(['x86_64-w64-mingw32-g++', '-std=c++17', '-Os', '-s', '-static', '-municode', '-mwindows',
                    str(ROOT / 'native/windows/launcher.cpp'), str(compiled), '-lshell32', '-o', str(target)], check=True)


def wine(bottle):
    return [str(crossover() / 'wine'), '--bottle', bottle, '--no-gui']


def inno_compiler(bottle):
    """The pinned Inno Setup compiler, installed into the build bottle when it isn't there yet."""
    local = Path.home() / 'Library/Application Support/CrossOver/Bottles' / bottle / 'drive_c' / INNO[3:].replace('\\', '/') / 'ISCC.exe'
    if not local.is_file():
        installer = DEPENDENCIES / f'innosetup-{INNO_VERSION}.exe'
        if not installer.is_file():
            subprocess.run(['curl', '-fL', '--retry', '2', INNO_URL, '-o', str(installer)], check=True)
        if sha(installer) != INNO_SHA256:
            raise ValueError('Unexpected Inno Setup download')
        subprocess.run(wine(bottle) + [windows_path(installer), '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/CURRENTUSER', '/DIR=' + INNO],
                       check=True, env=dict(os.environ, WINEDEBUG='-all'))
        if not local.is_file():
            raise ValueError('Inno Setup could not be installed')
    return INNO + r'\ISCC.exe'


def inno_arguments(package, destination, path=str):
    """Options for setup.iss, shared with the installer check that runs on Windows."""
    return ['/Qp', '/DPackageDir=' + path(package), '/DOutputDir=' + path(destination), '/DArtDir=' + path(ROOT / 'assets/setup'),
            '/DOutputName=' + Path(WINDOWS_DOWNLOAD).stem, '/DAppVersion=' + VERSION, '/DAppBuild=' + BUILD, '/DHomePage=' + REPOSITORY,
            path(ROOT / 'native/windows/setup.iss')]


def check_windows(work, program, bottle):
    """Open both windows of the finished program once, on a desktop nobody sees."""
    quiet = dict(os.environ, WINEDEBUG='-all')
    for screen, options in (('setup', []), ('game', ['--game'])):
        report = work / f'{screen}-window.json'
        subprocess.run(wine(bottle) + ['explorer.exe', '/desktop=SmashRoyaleCheck,1400x1000,null', windows_path(program),
                                       '--home', windows_path(work / 'home'), '--smoke', windows_path(report)] + options, env=quiet)
        deadline = time.monotonic() + 60
        while not report.is_file() and time.monotonic() < deadline:
            time.sleep(.5)
        if not report.is_file():
            subprocess.run(wine(bottle) + ['taskkill', '/F', '/IM', program.name], env=quiet, capture_output=True)
            raise ValueError(f'The finished {screen} window doesn’t open')
        if screen == 'game' and not json.loads(report.read_text(encoding='utf-8'))['utf8']:
            raise ValueError('The finished program doesn’t use UTF-8 text')


def build(destination, bottle=BOTTLE):
    destination = Path(destination).expanduser().resolve()
    destination.mkdir(parents=True)
    with tempfile.TemporaryDirectory(prefix='.build-', dir=destination) as temporary:
        work = Path(temporary)
        make_payload(work / 'payload')
        package = work / 'package'
        package.mkdir()
        shutil.move(str(freeze(work, work / 'payload', bottle)), package / 'Setup')
        check_windows(work, package / 'Setup/Smash Royale Setup.exe', bottle)
        (package / 'Setup/setup-package.json').write_text(json.dumps(dict(installer='inno', schema=1)) + '\n')
        shutil.copy2(ROOT / 'assets/SmashRoyale.ico', package / 'Smash Royale.ico')
        bootstrap(work, package / 'Smash Royale.exe')
        check_libraries(package)
        subprocess.run(wine(bottle) + [inno_compiler(bottle)] + inno_arguments(package, destination, windows_path),
                       check=True, env=dict(os.environ, WINEDEBUG='-all'))
        shutil.move(str(package), destination / 'package')
    installer = destination / WINDOWS_DOWNLOAD
    report = dict(download=installer.name, sha256=sha(installer), bytes=installer.stat().st_size, version=VERSION, build=BUILD,
                  platform='Windows 10 version 1903 or newer, 64-bit', signed=False)
    (destination / 'windows-download.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, indent=2))
    return installer


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--bottle', default=BOTTLE, help='CrossOver bottle with Python and PyInstaller')
    args = parser.parse_args()
    sys.exit(0 if build(args.destination, args.bottle) else 1)
