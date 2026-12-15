# Other people's work in Smash Royale

`components.json` lists everything in the Mac and Windows packages that other
people made, with its version, home page and licence. `texts/` has each licence
exactly as its authors wrote it.

`tools/melee3d/player_release_notices.py` joins these into one
`Third-party notices.txt` per package. It stops the build if a package holds a
library that isn't listed here, so update this folder whenever a dependency
changes.

`import-references.md` credits the projects whose file format research the map
and music importers rely on.

None of these licences cover Nintendo's game code or game files. See the
licence section of the [main README](../README.md).
