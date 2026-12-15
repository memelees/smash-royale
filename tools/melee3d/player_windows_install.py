"""Native Windows setup layout and installer/update coordination."""
import ctypes
from contextlib import contextmanager
import json
from pathlib import Path
import sys

MUTEX = 'Local\\SmashRoyale.Running'
_mutex = None


@contextmanager
def publication_guard(*, wait=True):
    """Serialize Windows cancellation against the short app/settings swap."""
    if sys.platform != 'win32':
        yield True
        return
    from ctypes import wintypes
    kernel=ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.CreateMutexW.argtypes=[ctypes.c_void_p,wintypes.BOOL,wintypes.LPCWSTR]
    kernel.CreateMutexW.restype=wintypes.HANDLE
    kernel.WaitForSingleObject.argtypes=[wintypes.HANDLE,wintypes.DWORD]
    kernel.WaitForSingleObject.restype=wintypes.DWORD
    kernel.ReleaseMutex.argtypes=[wintypes.HANDLE]
    kernel.CloseHandle.argtypes=[wintypes.HANDLE]
    handle=kernel.CreateMutexW(None,False,'Local\\SmashRoyale.Publication')
    if not handle:raise ctypes.WinError(ctypes.get_last_error())
    owned=False
    try:
        result=kernel.WaitForSingleObject(handle,0xffffffff if wait else 0)
        owned=result in (0,0x80)  # acquired or abandoned by a crashed process
        if not owned and result!=0x102:raise ctypes.WinError(ctypes.get_last_error())
        yield owned
    finally:
        if owned:kernel.ReleaseMutex(handle)
        kernel.CloseHandle(handle)


def keep_installer_mutex():
    """Inno Setup refuses updates/uninstall while any launcher worker is alive."""
    global _mutex
    if sys.platform != 'win32' or _mutex is not None:
        return
    from ctypes import wintypes
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
    kernel.CreateMutexW.restype = wintypes.HANDLE
    _mutex = kernel.CreateMutexW(None, False, MUTEX)
    if not _mutex:
        raise ctypes.WinError(ctypes.get_last_error())
    # The OS closes this handle when the process exits, including after a crash.


def managed_layout(template):
    """Recognize only our fixed installer-owned Setup/Game sibling layout."""
    template = Path(template)
    try:
        marker = json.loads((template/'setup-package.json').read_text())
    except (OSError, ValueError):
        return None
    if marker != {'installer': 'inno', 'schema': 1} or template.name != 'Setup':
        return None
    if not (template.parent/'Smash Royale.exe').is_file():
        return None
    return template.parent/'Game'


def setup_layout(executable, home):
    template = Path(executable).parent
    if (template/'game-app.json').is_file():
        candidate = template.parent/'Setup'
        if managed_layout(candidate):
            template = candidate
    target = managed_layout(template)
    return template, target or Path(home).parent/'Programs/Smash Royale'
