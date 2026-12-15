# Building Smash Royale

You need an Apple Silicon Mac with macOS 15. The Windows version is built on it too. Building needs no disc
images; you only need those to play.

## What is where

| Folder | Contents |
|---|---|
| `native/mac` | The engine work. `capacity.patch` changes files that belong to melee-pc, and the `m3d_*` files are added to it. `world/` has 3D movement, camera, CPU navigation, maps and modes. |
| `native/gd-runtime` | The interpreter that runs Akaneia's fighter code, adapted from GurekamDhillon/melee |
| `native/windows` | The Windows start program and installer script |
| `tools/melee3d` | Python: reading discs, converting maps, setup, launcher, rooms, packaging and tests |
| `assets` | The icon and setup pictures, drawn by `player_icon.py` |
| `notices` | Licences of everything that comes with the downloads |

Everything made by a build goes into `build/`, which git ignores. Never commit anything from a game disc.

## Build and play on a Mac

Install Xcode's command-line tools, [Homebrew](https://brew.sh) and
[Python 3.12 from python.org](https://www.python.org/downloads/macos/). Then:

```sh
brew install cmake ninja gcc sdl3 libffi sevenzip xdelta
python3 tools/melee3d/native_mac.py build      # downloads the pinned melee-pc and builds the engine
python3 tools/melee3d/sunshine_music.py        # builds the Sunshine music converter
```

Import your discs once, then play:

```sh
python3 tools/melee3d/player_install.py prepare --melee MELEE.iso --sunshine SUNSHINE.iso
python3 tools/melee3d/player_play.py
```

The imported game goes to `~/Library/Application Support/Smash Royale`. Set `SMASH_ROYALE_HOME` to keep a
development copy somewhere else. `player_play.py --help` lists options for skipping the menus.

## Change the engine

Edit the `m3d_*` files in `native/mac` and run `native_mac.py build` again.

To change one of melee-pc's own files, edit it in `build/native-proof/melee-pc`, then record it in the patch
before you build:

```sh
python3 tools/melee3d/native_patch.py
python3 tools/melee3d/native_mac.py build
```

The map converters are checked byte for byte against `sunshine_accepted.py`, because routes and spawn points
were tested on exactly those maps. If you change a converter on purpose, play the map and update its entry.

## Test

```sh
python3 -m unittest discover -s tools/melee3d -p 'test_*.py'
```

Tests that need an imported game or a built engine are skipped without one. GitHub runs the rest on a Mac and
on Windows for every push, and installs, updates and removes the Windows version with a stand-in game.

## Make the downloads

**Mac.** Use Python 3.12 from python.org here. Homebrew's Python only runs on the macOS version it was built for.

```sh
/Library/Frameworks/Python.framework/Versions/3.12/bin/python3 -m venv build/player-tools-venv
build/player-tools-venv/bin/pip install pyinstaller==6.16.0
python3 tools/melee3d/player_installer.py build/release-mac
```

**Windows.** The engine and the helper programs are cross-compiled. PyInstaller and Inno Setup are Windows
programs, so the packager runs them in [CrossOver](https://www.codeweavers.com/crossover). Prepare that once:

1. Make a 64-bit Windows 10 bottle called `Smash Royale Build`.
2. Install Python 3.12 for Windows in it, to `C:\SmashRoyaleBuildTools\Python312`.
3. Run `C:\SmashRoyaleBuildTools\Python312\python.exe -m pip install pyinstaller==6.16.0` in it.

The packager installs the right Inno Setup there itself. `SMASH_ROYALE_BOTTLE` and
`SMASH_ROYALE_WINDOWS_PYTHON` can point to another bottle or Python.

```sh
brew install mingw-w64
python3 tools/melee3d/native_windows.py
python3 tools/melee3d/player_windows_tools.py
python3 tools/melee3d/player_windows_installer.py build/release-windows
```

Both packagers stop if a download would contain a file they don't know, a library without a licence notice, or
the name of your home folder.

## Publish a version

1. Set `VERSION` and `BUILD` in `tools/melee3d/player_release_metadata.py`, and the file names in `README.md`.
2. Add the changes to `CHANGELOG.md`.
3. Run the tests, make both downloads, and install each on a computer that has never had Smash Royale.
4. Tag the commit `v` + version. The licence notices in the downloads link to that tag as their source code.
5. Make a GitHub release with both files and their SHA-256 checksums.
