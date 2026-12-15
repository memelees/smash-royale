"""OS-owned session locks automatically release after a crash or force quit."""
from contextlib import contextmanager
import os


@contextmanager
def session_lock(profile):
    profile.mkdir(parents=True,exist_ok=True)
    with (profile/'.session-lock').open('a+b') as stream:
        # Windows forbids writing a byte already locked by another process.
        # Initialize an empty file only; acquisition supplies the useful error.
        stream.seek(0,os.SEEK_END)
        if stream.tell()==0:stream.write(b'\0');stream.flush()
        stream.seek(0)
        try:
            if os.name=='nt':
                import msvcrt
                msvcrt.locking(stream.fileno(),msvcrt.LK_NBLCK,1)
            else:
                import fcntl
                fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except OSError as error:raise RuntimeError('Smash Royale is already open. Close it, then try again.') from error
        try:yield
        finally:
            if os.name=='nt':
                stream.seek(0);msvcrt.locking(stream.fileno(),msvcrt.LK_UNLCK,1)
            else:fcntl.flock(stream,fcntl.LOCK_UN)
