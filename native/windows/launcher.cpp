// Stable, native x64 entry point for the per-user Windows installation.
#ifndef UNICODE
#define UNICODE
#endif
#include <windows.h>
#include <shellapi.h>
#include <string>
#include <vector>

int WINAPI wWinMain(HINSTANCE, HINSTANCE, PWSTR, int) {
    HANDLE mutex = CreateMutexW(nullptr, FALSE, L"Local\\SmashRoyale.Running");
    std::vector<wchar_t> path(32768);
    DWORD length = GetModuleFileNameW(nullptr, path.data(), (DWORD)path.size());
    if (!length || length >= path.size()) return 1;
    std::wstring root(path.data(), length);
    root.resize(root.find_last_of(L"\\/"));
    int count = 0;
    LPWSTR* args = CommandLineToArgvW(GetCommandLineW(), &count);
    bool setup = count > 1 && std::wstring(args[1]) == L"--setup";
    LocalFree(args);
    std::wstring game = root + L"\\Game\\Smash Royale.exe";
    if (GetFileAttributesW(game.c_str()) == INVALID_FILE_ATTRIBUTES) setup = true;
    std::wstring exe = setup ? root + L"\\Setup\\Smash Royale Setup.exe" : game;
    std::wstring command = L"\"" + exe + L"\"" + (setup ? L" --setup" : L"");
    STARTUPINFOW start{}; start.cb = sizeof(start);
    PROCESS_INFORMATION child{};
    if (!CreateProcessW(exe.c_str(), command.data(), nullptr, nullptr, FALSE, 0,
                        nullptr, root.c_str(), &start, &child)) {
        MessageBoxW(nullptr, L"Smash Royale could not start. Run the Windows installer again to repair the application.",
                    L"Smash Royale", MB_OK | MB_ICONERROR);
        if (mutex) CloseHandle(mutex);
        return 1;
    }
    CloseHandle(child.hThread);
    WaitForSingleObject(child.hProcess, INFINITE);
    DWORD result = 1;
    GetExitCodeProcess(child.hProcess, &result);
    CloseHandle(child.hProcess);
    if (mutex) CloseHandle(mutex);
    return (int)result;
}
