<p align="center"><img src="assets/icon.png" width="140" alt=""></p>

# Smash Royale

Super Smash Bros. Melee with 32 fighters at once, in full 3D, on the islands of Super Mario Sunshine.

It runs as its own game on Macs and Windows PCs, without an emulator. You bring your two discs, and
setup mixes them on your computer.

<p align="center"><img src="assets/readme/setup.png" width="600" alt="Smash Royale Setup with a Melee disc and a Sunshine disc side by side, ready to install"></p>

- **Battle Royale.** The safe area shrinks and goop closes in. The last fighter standing wins.
- **Plaza Party** (hold the hills), **Coin Battle**, and Melee's own Time, Stock and Bonus rules.
- **33 fighters.** Everyone from Melee, plus Sonic, Tails, Wolf, Diddy Kong, King Dedede, Lucas and Charizard.
- **Five maps.** Delfino Plaza, Bianco Hills, Sirena Beach, Pianta Village and Princess Peach's Castle.
- **Alone or with friends.** CPU fighters fill every empty place.

[Watch it on YouTube](https://www.youtube.com/channel/UCAYp2-Wbl_ivKwKO8FHGePw)

## Download

Get it from the **[latest release](https://github.com/memelees/smash-royale/releases/latest)**.

| | File | Needs |
|---|---|---|
| **Mac** | `Smash-Royale-0.6.0-Mac.dmg` | Apple Silicon (M1 or newer) and macOS 15 or newer |
| **Windows** | `Smash-Royale-0.6.0-Windows.exe` | 64-bit Windows 10 or 11 |

You also need about 8 GB of free space and disc images of your own two games:

- **Super Smash Bros. Melee**, USA, version 1.02 (often labelled "Rev 2")
- **Super Mario Sunshine**, USA

Any common format works: ISO, GCM, RVZ, GCZ, CISO, WIA, WBFS or TGC, also inside a ZIP or 7z file.
Dolphin's guide explains [how to make images of your discs](https://dolphin-emu.org/docs/guides/ripping-games/).
Smash Royale contains no game files and can't help you find any.

## Set up

1. Open **Smash Royale Setup**. On a Mac it's inside the disk image. On Windows, run the file you downloaded.
2. Drop both disc images on the window.
3. Click **Install**. It takes a few minutes.

Setup also downloads [Akaneia](https://github.com/akaneia/akaneia-build), the Melee expansion with the extra
fighters (246 MB), from its makers' page. Everything else happens on your computer, and your disc images
are only read, never changed.

### "Apple could not verify…" or "Windows protected your PC"

Smash Royale is a free fan project without a paid security certificate, so your computer asks about it once.

**Mac:** click **Done**. Open **System Settings > Privacy & Security**, scroll down to the line about Smash
Royale Setup, and click **Open Anyway**.

**Windows:** click **More info**, then **Run anyway**.

The release page lists a SHA-256 checksum for each file, if you'd like to check your download first.

## Play

| | Controller | Keyboard |
|---|---|---|
| Move, aim | Left stick | Arrow keys or WASD |
| Attack | Bottom button | X |
| Special | Right button | Z |
| Jump | Left or top button | C or V |
| Shield | Right trigger | E |
| Grab | Right shoulder button | Tab |
| Aim up | Left shoulder button | T |
| Aim down | Left trigger | Q |
| Turn the camera | Flick the right stick | J and L |
| Pause | Start | Enter |
| **Settings and button mapping** | Back or Select | F1 |

Xbox, PlayStation and Switch controllers work, and so does Nintendo's GameCube controller adapter. Hold
**Aim up** or **Aim down** with an attack or special to send it that way.

### With friends

Choose **Host match** in the game's menu and send the room code to your friends. They choose **Join match** and paste it.
It works on the same network, or over a VPN such as Tailscale or ZeroTier. Everyone needs the same version of
Smash Royale, and Macs and Windows PCs can't share a room. This part is still experimental.

## Update or remove

**Update:** download the new version and open it. It keeps your game files and settings, so you don't need
your discs again.

**Remove on a Mac:** open Smash Royale Setup and choose **Smash Royale Setup > Uninstall Smash Royale…** in
the menu bar. Or delete the Smash Royale app and the folder `~/Library/Application Support/Smash Royale` yourself.

**Remove on Windows:** use **Settings > Apps > Installed apps**. It asks whether to delete your game files too.

## If something goes wrong

Open **Smash Royale Setup** again (on Windows it's in the Start menu) and click **Save problem report…**. Then
attach the file to a [new issue](https://github.com/memelees/smash-royale/issues/new/choose). The report has
logs and computer details. It has no game files, and your name and folders are taken out.

- **"This is the European version…"**: the fighters and maps need the USA discs listed above.
- **The game doesn't open on Windows**: update your graphics driver, then open Smash Royale Setup and choose
  **Update**. It tries Direct3D 12, Vulkan and Direct3D 11 in turn and keeps the one that works.
- **The Windows version is new.** So far it has only been tested with CrossOver on a Mac, not on a real PC.
  There, a match with 32 fighters ran at about 40 frames a second (the Mac version: 60). If you try it, please say
  how it went, even if it just works.
- **The game closed right after it started**: click **Try again**. This happened once on Windows, at the very first
  start after installing, and not again in about 2,000 test starts. If it keeps happening, send a problem report.

## Build it yourself

[BUILDING.md](BUILDING.md) explains how to build the game and both downloads from this source.

## Credits

Smash Royale is made by **memelees**. It stands on the work of many others:

- [melee-pc](https://github.com/999sian/melee-pc), the native version of Melee it is built on, itself based on
  the [doldecomp](https://github.com/doldecomp/melee) decompilation
- [Melee-3D](https://github.com/walz0/Melee-3D) by walz0, the mod that first showed how Melee can work in three dimensions
- [Akaneia](https://github.com/akaneia/akaneia-build), the extra fighters
- [GurekamDhillon/melee](https://github.com/GurekamDhillon/melee), the basis for running Akaneia's fighter code
- [noclip.website](https://github.com/magcius/noclip.website) and [doldecomp/sms](https://github.com/doldecomp/sms),
  for understanding Sunshine's maps

The [notices folder](notices/README.md) lists everything that comes with the downloads.

## Licence

Smash Royale's own code is free software under the [GNU General Public License](LICENSE), version 3 or later.

That licence can't cover Nintendo's work. melee-pc contains decompiled Melee code that nobody but its owners
can license, and the changes in `native/mac/capacity.patch` quote parts of it. Melee's and Sunshine's
characters, maps and music belong to Nintendo, HAL Laboratory and the other rights holders. None of their
game files are in this repository or in the downloads.

Smash Royale is an unofficial fan project. It isn't connected to or approved by Nintendo or HAL Laboratory.
