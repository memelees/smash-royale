#!/usr/bin/env python3
"""Regenerate the character tables in native/mac/generated.

    python3 tools/melee3d/native_mac.py stage
    python3 tools/melee3d/native_tables.py PATH/TO/akaneia/files

Only needed when the pinned engine or the Akaneia version changes: the results
are kept in the repository so that everyone else can build without game data.
Setup extracts that folder. It is akaneia/files inside the "installation" folder
that launcher.json names, in ~/Library/Application Support/Smash Royale.
"""
import argparse
from pathlib import Path

import native_bindings
import native_roster
from native_mac import MODULES


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("files", type=Path)
    parser.add_argument("--output", type=Path, default=MODULES / "generated")
    args = parser.parse_args()
    if not (args.files / "MxDt.dat").is_file():
        parser.error("That folder has no MxDt.dat; choose the extracted Akaneia files folder")
    args.output.mkdir(parents=True, exist_ok=True)
    native_roster.generate(args.files, args.output)
    native_bindings.generate(args.files, args.output)


if __name__ == "__main__":
    main()
