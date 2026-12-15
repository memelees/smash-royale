#include "pc/m3d_start.h"

#include <SDL3/SDL.h>
#include <stdio.h>
#include <string.h>

#if defined(_WIN32)
#include <process.h>
#include <windows.h>
#include <shobjidl.h>
#elif defined(__APPLE__)
#include <spawn.h>
#include <sys/wait.h>
extern char** environ;
#endif

int m3d_start_launcher(void) {
    const char* base = SDL_GetBasePath();
    const char* started = SDL_getenv("MELEE_USER_DIR");
#if defined(_WIN32)
    /* The Start menu shortcut has the same identity, so pinning the running
     * game to the taskbar pins that shortcut. */
    SetCurrentProcessExplicitAppUserModelID(L"SmashRoyale.Game");
    const char* inside = base ? strstr(base, "\\_internal\\payload\\bin\\") : NULL;
#else
    const char* inside = base ? strstr(base, ".app/Contents/Helpers/") : NULL;
#endif
    if ((started && *started) || !inside)
        return 0;
    char path[4096];
#if defined(_WIN32)
    snprintf(path, sizeof path, "%.*s\\Smash Royale.exe", (int)(inside - base), base);
    const char* arguments[] = {"\"Smash Royale.exe\"", NULL};
    return _spawnv(_P_NOWAIT, path, arguments) != -1;
#elif defined(__APPLE__)
    snprintf(path, sizeof path, "%.*s.app", (int)(inside - base), base);
    char* arguments[] = {"open", path, NULL};
    pid_t child;
    int status = 1;
    if (posix_spawn(&child, "/usr/bin/open", NULL, NULL, arguments, environ) == 0)
        waitpid(child, &status, 0);
    return status == 0;
#else
    (void)path;
    return 0;
#endif
}
