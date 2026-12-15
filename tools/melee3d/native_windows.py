#!/usr/bin/env python3
"""Cross-build the same engine for 64-bit Windows with MinGW-w64.

    python3 tools/melee3d/native_windows.py

Runs on macOS or Linux. Needs cmake, ninja, make and mingw-w64 (the POSIX
threads variant on Debian/Ubuntu). No disc image is needed.
"""
from pathlib import Path
import shutil
import subprocess
import tarfile

from native_compatibility import WORK, sha
from native_mac import SOURCE, jobs, record, stage, verify_record

PREFIX = WORK / "windows-deps"
BUILD = SOURCE / "build/windows-proof"
RECORD = WORK / "native-windows-build.json"
FFI_VERSION = "3.4.8"
FFI_SHA256 = "bc9842a18898bfacb0ed1252c4febcc7e78fa139fd27fdc7a3e30d9d9356119b"


def ffi():
    prefix = PREFIX / "libffi"
    if (prefix / "lib/libffi.a").is_file():
        return prefix
    PREFIX.mkdir(parents=True, exist_ok=True)
    name = "libffi-" + FFI_VERSION
    archive = PREFIX / (name + ".tar.gz")
    if not archive.exists():
        subprocess.run(["curl", "-fL", "--retry", "2", "https://github.com/libffi/libffi/releases/download/v%s/%s.tar.gz" % (FFI_VERSION, name), "-o", str(archive)], check=True)
    if sha(archive) != FFI_SHA256:
        raise ValueError("Unexpected libffi source archive: " + sha(archive))
    source = PREFIX / name
    if not source.exists():
        with tarfile.open(archive) as t:
            t.extractall(PREFIX, filter="data")
    subprocess.run(["./configure", "--host=x86_64-w64-mingw32", "--disable-shared", "--enable-static",
                    "--disable-docs", f"--prefix={prefix}"], cwd=source, check=True)
    subprocess.run(["make", "-j", jobs()], cwd=source, check=True)
    subprocess.run(["make", "install"], cwd=source, check=True)
    return prefix


def verify_build():
    return verify_record(RECORD, BUILD / "melee.exe")


def build():
    metadata = stage()
    prefix = ffi()
    subprocess.run(["cmake", "-S", str(SOURCE), "-B", str(BUILD), "-G", "Ninja",
                    "-DCMAKE_BUILD_TYPE=Release", f"-DCMAKE_TOOLCHAIN_FILE={SOURCE}/cmake/x86_64-w64-mingw32.cmake",
                    "-DAURORA_DAWN_PROVIDER=package", "-DAURORA_NOD_PROVIDER=package",
                    "-DAURORA_SDL3_PROVIDER=package", f"-DM3D_FFI_ROOT={prefix}"], check=True)
    subprocess.run(["ninja", "-C", str(BUILD), "-j", jobs(), "melee"], check=True)
    # MinGW's threads library is needed at run time even with a static libstdc++.
    threads = Path(subprocess.check_output(["x86_64-w64-mingw32-gcc", "-print-file-name=libwinpthread-1.dll"], text=True).strip())
    if not threads.is_file():
        sysroot = Path(subprocess.check_output(["x86_64-w64-mingw32-gcc", "-print-sysroot"], text=True).strip())
        threads = sysroot / "x86_64-w64-mingw32/bin/libwinpthread-1.dll"
    if threads.is_file():
        shutil.copy2(threads, BUILD / "libwinpthread-1.dll")
    # CMake renames the disc library; the engine asks for it by its own name.
    shutil.copy2(BUILD / "libnod.dll", BUILD / "nod.dll")
    record(RECORD, BUILD / "melee.exe", metadata, "Windows-x64")
    print(BUILD / "melee.exe")


if __name__ == "__main__":
    build()
