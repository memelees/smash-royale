"""Shared paths, pinned revisions and small file helpers for the build and setup code."""
import hashlib
import json
import os
from pathlib import Path
import shutil

from player_paths import payload

ROOT = payload()
WORK = ROOT / "build/native-proof"
# CrossOver bottle with the Windows packaging tools, for building on a Mac.
BOTTLE = os.environ.get("SMASH_ROYALE_BOTTLE", "Smash Royale Build")
# The engine is a separate public project. Fetch it at exactly this revision;
# native/mac/capacity.patch applies to nothing else.
ENGINE_REPOSITORY = "https://github.com/999sian/melee-pc.git"
ENGINE_REVISION = "0cc24fee6b8e7dd7a9233daa126829d374fe1f40"


def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def stage_module(source, destination):
    """Copy a changed source file; leave identical ones alone so builds stay incremental."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not destination.exists() or sha(source) != sha(destination):
        shutil.copyfile(source, destination)


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(value, indent=2) + "\n")
    temporary.replace(path)


def windows_path(path):
    """The name a Wine/CrossOver program sees for a file on this Mac."""
    return "Z:" + str(Path(path).resolve()).replace("/", "\\")


def crossover():
    for parent in (Path.home() / "Applications", Path("/Applications")):
        path = parent / "CrossOver.app/Contents/SharedSupport/CrossOver/bin"
        if (path / "wine").is_file():
            return path
    raise RuntimeError("CrossOver was not found in Applications")
