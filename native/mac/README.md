# The engine work

Smash Royale's engine is [melee-pc](https://github.com/999sian/melee-pc) at one pinned revision, with two
kinds of changes from this folder. The same source builds the Mac and the Windows version.
[BUILDING.md](../../BUILDING.md) has the commands.

- `capacity.patch` changes melee-pc's own files: room for 32 fighters, and places where the 3D game hooks in.
  `capacity.json` records the revision and the checksum of every patched file, so a build stops if
  something doesn't match.
- The `m3d_*` files are new and are copied into melee-pc by the build.

| Files | Part of the game |
|---|---|
| `world/m3d.c`, `m3d_move.c`, `m3d_native.c` | Camera, 3D movement and aiming |
| `world/m3d_cpu.c`, `m3d_delfino_nav.c`, `m3d_recovery.c` | How CPU fighters find their way, fight and get back on the map |
| `world/m3d_delfino.c`, `m3d_reference.c`, `m3d_surface.h` | The Sunshine maps and Peach's Castle: drawing, floors and walls |
| `world/m3d_party.c`, `m3d_goop_*`, `m3d_objective.h` | Battle Royale, Plaza Party, Coin Battle and the goop |
| `m3d_akaneia.c`, `m3d_vm.c`, `m3d_native_calls.c`, `m3d_guest_memory.c` | Running Akaneia's original fighter code next to the native game |
| `m3d_menu.c`, `m3d_css.inc`, `m3d_rules.inc`, `m3d_match.inc`, `m3d_title.inc` | Title, menus, rules and the 32-fighter selection, built on Melee's own screens |
| `m3d_room.c`, `m3d_room_io.c` | Rooms: every computer runs the same match and exchanges inputs |
| `m3d_photo.cpp` | Map pictures, taken during setup |
| `m3d_disc_convert.c` | Reading compressed disc images |
| `m3d_start.c` | Opening the right window when the engine is started on its own |
| `m3d_lab.c` | Starting test matches from the command line |

`generated/` holds tables made once from Akaneia's fighter list by `tools/melee3d/native_tables.py`: names,
numbers and which function belongs to which move. They contain no models, textures, animation or sound, and
they let the engine build without a disc.

Matches must play out identically on every computer in a room. Code that affects a match may not depend on
the frame rate, the clock, the camera of one player or memory addresses.
