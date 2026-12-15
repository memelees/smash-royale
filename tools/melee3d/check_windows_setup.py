#!/usr/bin/env python3
"""Install, update and uninstall with the real Windows installer script and a stand-in game.

    python tools/melee3d/check_windows_setup.py --iscc PATH-TO-ISCC.exe --report result.json

Run it on Windows from an x64 Visual Studio command prompt, with Python 3.12 and
Inno Setup 6.7.4. Without Visual Studio, --programs names a folder that already
has launcher.exe and stub.exe. It covers installing, not graphics or controllers.
"""
import argparse
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import winreg

from player_release_metadata import BUILD, VERSION, WINDOWS_DOWNLOAD
from player_windows_install import publication_guard
from player_windows_installer import inno_arguments

ROOT=Path(__file__).resolve().parents[2]
UNINSTALL=r'Software\Microsoft\Windows\CurrentVersion\Uninstall\{1040FA39-C886-4289-A15C-BD6C4EE8C43E}_is1'


def run(command, **kwargs):
    print('RUN',ascii(command),flush=True)
    return subprocess.run([str(x) for x in command], check=True, timeout=90, **kwargs)


def blocked(command):
    """A running-app prompt may remain open even in silent mode."""
    print('EXPECT BLOCKED',ascii(command),flush=True)
    with subprocess.Popen([str(x) for x in command]) as process:
        try:
            code=process.wait(timeout=10)
            assert code!=0, 'A live game must block installer changes'
        except subprocess.TimeoutExpired:
            run(['taskkill','/PID',process.pid,'/T','/F'])
            process.wait(timeout=10)


STUB='''#include <windows.h>
#include <string>
int WINAPI wWinMain(HINSTANCE,HINSTANCE,PWSTR arguments,int){
 wchar_t p[32768];GetModuleFileNameW(nullptr,p,32768);std::wstring s(p);
 s=s.substr(0,s.find_last_of(L"\\\\"))+L"\\\\called.txt";
 HANDLE f=CreateFileW(s.c_str(),GENERIC_WRITE,0,nullptr,CREATE_ALWAYS,0,nullptr);
 if(f==INVALID_HANDLE_VALUE)return 1;CloseHandle(f);return 0;
}
'''


def programs(work,ready):
    """The real bootstrap and a stand-in game that only notes it was started."""
    if ready:return ready/'launcher.exe',ready/'stub.exe'
    (work/'stub.cpp').write_text(STUB)
    for source,name in ((ROOT/'native/windows/launcher.cpp','launcher.exe'),(work/'stub.cpp','stub.exe')):
        run(['cl','/nologo','/std:c++17','/O1','/MT','/DUNICODE','/D_UNICODE',source,'/Fe:'+str(work/name),'/link','/SUBSYSTEM:WINDOWS','shell32.lib','user32.lib'],cwd=work)
    return work/'launcher.exe',work/'stub.exe'


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--iscc',type=Path,required=True)
    parser.add_argument('--report',type=Path,required=True)
    parser.add_argument('--programs',type=Path,help='folder with launcher.exe and stub.exe, instead of compiling them')
    args=parser.parse_args()
    with tempfile.TemporaryDirectory(prefix='Smash Royale Épreuve ') as folder:
        work=Path(folder);package=work/'package';template=package/'Setup';template.mkdir(parents=True)
        target=work/'Installed ゲーム';private=work/'Private data';private.mkdir()
        sentinel=private/'settings.json';sentinel.write_text('{"character":"Link","stocks":3}')
        original=sentinel.read_bytes()
        launcher,stub=programs(work,args.programs and args.programs.resolve())
        shutil.copy2(ROOT/'assets/SmashRoyale.ico',package/'Smash Royale.ico')
        shutil.copy2(launcher,package/'Smash Royale.exe')
        shutil.copy2(stub,template/'Smash Royale Setup.exe')
        internal=template/'_internal';internal.mkdir();(internal/'build.txt').write_text('new runtime')
        (template/'setup-package.json').write_text(json.dumps(dict(installer='inno',schema=1)))
        run([args.iscc]+inno_arguments(package,work))
        installer=work/WINDOWS_DOWNLOAD
        command=[installer,'/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART','/DIR='+str(target),'/TASKS=desktopicon']
        run(command)
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,UNINSTALL) as key:
            assert winreg.QueryValueEx(key,'DisplayName')[0]=='Smash Royale'
            assert winreg.QueryValueEx(key,'DisplayVersion')[0]==VERSION
            assert Path(winreg.QueryValueEx(key,'InstallLocation')[0])==target
        assert not (target/'Setup/called.txt').exists(), 'A silent installation must not open a window'
        menu=Path(os.environ['APPDATA'])/'Microsoft/Windows/Start Menu/Programs'
        assert (menu/'Smash Royale.lnk').is_file() and (menu/'Smash Royale Setup.lnk').is_file()
        run([target/'Smash Royale.exe'])
        assert (target/'Setup/called.txt').is_file(), 'First launch must open Setup'
        game=target/'Game';game.mkdir()
        shutil.copy2(template/'Smash Royale Setup.exe',game/'Smash Royale.exe')
        (game/'game-app.json').write_text('{"version":1}')
        (game/'_internal').mkdir();(game/'_internal/build.txt').write_text('old runtime')
        (game/'_internal/gone.txt').write_text('a file the new version no longer has')
        # Verify the installer and uninstaller both respect live app handles.
        kernel=ctypes.WinDLL('kernel32',use_last_error=True)
        kernel.CreateMutexW.argtypes=[ctypes.c_void_p,wintypes.BOOL,wintypes.LPCWSTR]
        kernel.CreateMutexW.restype=wintypes.HANDLE
        kernel.CloseHandle.argtypes=[wintypes.HANDLE]
        handle=kernel.CreateMutexW(None,False,'Local\\SmashRoyale.Running')
        assert handle
        uninstall=[target/'unins000.exe','/VERYSILENT','/SUPPRESSMSGBOXES','/NORESTART']
        try:
            blocked(command)
            blocked(uninstall)
            assert (game/'_internal/build.txt').read_text()=='old runtime'
        finally:kernel.CloseHandle(handle)
        # Test publication/cancel exclusion across two real Windows processes.
        with publication_guard():
            run([sys.executable,'-c','from player_windows_install import publication_guard\nwith publication_guard(wait=False) as acquired: assert not acquired'],
                env=dict(os.environ,PYTHONPATH=str(ROOT/'tools/melee3d')))
        run(command)
        assert (game/'_internal/build.txt').read_text()=='new runtime'
        assert not (game/'_internal/gone.txt').exists(), 'An update must not leave old program files behind'
        assert not (game/'setup-package.json').exists() and not (game/'Smash Royale Setup.exe').exists()
        run([target/'Smash Royale.exe'])
        assert (game/'called.txt').is_file(), 'Installed launch must open Game'
        assert sentinel.read_bytes()==original
        run(uninstall)
        # Inno hands off to a temporary uninstaller so its original EXE can
        # be deleted. Waiting for the initial process alone is insufficient.
        deadline=time.monotonic()+30
        while target.exists() and time.monotonic()<deadline:time.sleep(.1)
        assert not target.exists(), 'Uninstall left app files: '+repr(list(target.rglob('*')))
        assert not (menu/'Smash Royale.lnk').exists()
        assert sentinel.read_bytes()==original
        try:
            winreg.OpenKey(winreg.HKEY_CURRENT_USER,UNINSTALL)
        except FileNotFoundError:pass
        else:raise AssertionError('Uninstall registration remains')
        report=dict(passed=True,platform=sys.platform,build=BUILD,synthetic_payload=True,
                    checks=['per-user registry','Unicode paths','Start menu shortcuts','bootstrap setup/game routing',
                            'update replaces the game and removes old files','running app blocks update and uninstall',
                            'publication excludes cancellation','uninstall removes app and registration',
                            'private data preserved'],gameplay_tested=False)
        args.report.parent.mkdir(parents=True,exist_ok=True)
        args.report.write_text(json.dumps(report,indent=2)+'\n')
        print(json.dumps(report,indent=2))


if __name__=='__main__':main()
