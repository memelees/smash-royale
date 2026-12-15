#!/usr/bin/env python3
"""Build the Windows versions of setup's helper programs: 7-Zip, xdelta and the Sunshine music converter.

    python3 tools/melee3d/player_windows_tools.py

Run native_windows.py first; the converter shares its zlib. Every download is
pinned to one exact file. Needs curl, cmake, ninja, mingw-w64 and 7zz.
"""
import shutil
import subprocess
import tarfile
from native_compatibility import ROOT,WORK,sha
from native_windows import BUILD,SOURCE
from sunshine_music import PINS


def patch_tools():
    deps=WORK/'windows-deps';deps.mkdir(exist_ok=True)
    downloads=(
        ('xdelta-3.2.2.tar.gz','https://github.com/jmacd/xdelta/archive/refs/tags/v3.2.2.tar.gz',
         '995319ccb7fe721a523fb3142376f5813093685b1cc302d07018ca97d2584af2'),
        ('7z2605-extra.7z','https://github.com/ip7z/7zip/releases/download/26.05/7z2605-extra.7z',
         'f27a8f103c84785026edcba1f67faf1357225df9d19ddb0b7760d55947141bc7'),
        ('vc_redist.x64.exe','https://aka.ms/vc14/vc_redist.x64.exe',
         '843068991daaa1f73ad9f6239bce4d0f6a07a51f18c37ea2a867e9beca71295c'))
    for name,url,expected in downloads:
        target=deps/name
        if not target.exists():subprocess.run(['curl','-fL','--retry','2',url,'-o',str(target)],check=True)
        if sha(target)!=expected:raise ValueError('Dependency changed; review and update the pin: '+name)
    if not (deps/'xdelta-3.2.2').exists():
        with tarfile.open(deps/'xdelta-3.2.2.tar.gz') as t:t.extractall(deps,filter='data')
    if not (deps/'7zip/x64/7za.exe').is_file():
        subprocess.run(['7zz','x','-y','-o'+str(deps/'7zip'),str(deps/'7z2605-extra.7z')],check=True,stdout=subprocess.DEVNULL)
    if (deps/'xdelta-build/xdelta3.exe').is_file():return
    subprocess.run(['cmake','-S',str(deps/'xdelta-3.2.2/xdelta3'),'-B',str(deps/'xdelta-build'),'-G','Ninja',
        f'-DCMAKE_TOOLCHAIN_FILE={SOURCE}/cmake/x86_64-w64-mingw32.cmake','-DCMAKE_BUILD_TYPE=Release',
        f'-DCMAKE_C_FLAGS=-ffile-prefix-map={deps}=.',  # No folder names of this computer in the program.
        '-DXD3_ARMOR=OFF','-DXD3_LZMA_MODE=on','-DXD3_LZMA_FETCH=ON','-DXD3_BUILD_TESTS=OFF'],check=True)
    subprocess.run(['cmake','--build',str(deps/'xdelta-build'),'-j4'],check=True)


def build():
    patch_tools()
    from sunshine_music import fetch_tools
    fetch_tools()
    base=ROOT/'build/import-tools';out=WORK/'windows-import-tools';out.mkdir(exist_ok=True)
    # smssynth/phosg use narrow CRT file APIs. Match the game's UTF-8 process
    # code page so imported music also works in non-ASCII user directories.
    manifest=out/'utf8.rc';resource=out/'utf8.res.o'
    manifest.write_text('1 24 "'+(ROOT/'native/mac/m3d_windows.manifest').as_posix()+'"\n')
    subprocess.run(['x86_64-w64-mingw32-windres',str(manifest),'-o',str(resource)],check=True)
    zlib=BUILD/'_deps/zlib-build';libraries=out/'lib';libraries.mkdir(exist_ok=True)
    shutil.copy2(zlib/'libzlib.dll.a',libraries/'libz.a')
    prefix=out/'phosg-install'
    for name,revision in PINS.items():
        actual=subprocess.check_output(['git','rev-parse','HEAD'],cwd=base/name,text=True).strip()
        if actual!=revision:raise ValueError('Unexpected converter source: '+name)
    common=['-G','Ninja',f'-DCMAKE_TOOLCHAIN_FILE={SOURCE}/cmake/x86_64-w64-mingw32.cmake',
            '-DCMAKE_BUILD_TYPE=Release',f'-DCMAKE_CXX_FLAGS=-I{zlib} -I{prefix}/include -Wno-error=maybe-uninitialized -Wno-error=unused-parameter -Wno-error=unused-variable',
            f'-DCMAKE_EXE_LINKER_FLAGS=-L{libraries} -static-libgcc -static-libstdc++ "{resource}"']
    subprocess.run(['cmake','-S',str(base/'phosg'),'-B',str(out/'phosg'),
                    f'-DCMAKE_INSTALL_PREFIX={prefix}',*common],check=True)
    subprocess.run(['cmake','--build',str(out/'phosg'),'-j6','--target','phosg','bindiff','jsonformat','parse-data','phosg-png-conv'],check=True)
    subprocess.run(['cmake','--install',str(out/'phosg')],check=True)
    subprocess.run(['cmake','-S',str(base/'resource_dasm'),'-B',str(out/'resource_dasm'),
                    f'-Dphosg_DIR={prefix}/lib/cmake/phosg',f'-DCMAKE_INSTALL_PREFIX={prefix}',
                    '-DDISABLE_SDL=1',*common],check=True)
    subprocess.run(['cmake','--build',str(out/'resource_dasm'),'-j6','--target','smssynth'],check=True)
    print(out/'resource_dasm/smssynth.exe')


if __name__=='__main__':build()
