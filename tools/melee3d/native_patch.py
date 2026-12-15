#!/usr/bin/env python3
"""Record edits to the native engine checkout into native/mac/capacity.patch.

Edit tracked files in build/native-proof/melee-pc, then run:
    python3 tools/melee3d/native_patch.py
It rewrites the patch from `git diff` and updates capacity.json's hashes so
native_mac.py build accepts the change. Untracked src/pc copies are ignored.
"""
import json
import subprocess
from native_compatibility import sha
from native_mac import SOURCE, MODULES


def main():
    meta_path = MODULES / "capacity.json"
    meta = json.loads(meta_path.read_text())
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=SOURCE, text=True).strip()
    if revision != meta["base_revision"]:
        raise SystemExit("Engine checkout is not at the recorded base revision")
    diff = subprocess.check_output(["git", "diff", "--binary"], cwd=SOURCE)
    names = subprocess.check_output(["git", "diff", "--name-only"], cwd=SOURCE, text=True).split()
    (MODULES / "capacity.patch").write_bytes(diff)
    added = sorted(set(names) - set(meta["patched_files"]))
    meta["patch_sha256"] = sha(MODULES / "capacity.patch")
    meta["patched_files"] = {name: sha(SOURCE / name) for name in names}
    meta_path.write_text(json.dumps(meta, indent=2) + "\n")
    print("patch updated: %d files%s" % (len(names), (", new: " + ", ".join(added)) if added else ""))


if __name__ == "__main__":
    main()
