#!/usr/bin/env python3
"""Fetch the pinned engine, apply the Smash Royale overlay and build it for Apple Silicon.

    python3 tools/melee3d/native_mac.py build

Needs Xcode's command-line tools and: brew install cmake ninja gcc sdl3 libffi
No disc image is needed. Everything is written below build/native-proof.
"""
import argparse
import json
import os
import subprocess

from native_compatibility import ENGINE_REPOSITORY, ENGINE_REVISION, ROOT, WORK, sha, write_json, stage_module

SOURCE = WORK / "melee-pc"
MODULES = ROOT / "native/mac"
BUILD = SOURCE / "build/macos-proof"
GAME_MODULES = ("m3d_css_policy.h", "m3d_pause.h", "m3d_photo.h", "m3d_photo.cpp", "m3d_menu.h", "m3d_menu.c", "m3d_env.c", "m3d_css.inc", "m3d_rules.inc", "m3d_settings.h", "m3d_match.inc", "m3d_title.inc", "m3d_control_labels.h", "m3d_title_mesh.inc", "m3d_throw_flags.h", "m3d_wave_loop.h", "m3d_lab.c", "m3d_lab.h", "m3d_akaneia.c", "m3d_akaneia.h", "m3d_math.c", "m3d_effects.c", "m3d_items.c", "m3d_items.h", "m3d_targets.c", "m3d_targets.h", "m3d_scene.c", "m3d_scene.h", "m3d_scene_pool.h", "m3d_hitboxes.c", "m3d_hitboxes.h")
RUNTIME_MODULES = ("m3d_guest_memory.c", "m3d_guest_memory.h", "m3d_native_calls.c", "m3d_native_calls.h", "m3d_vm.c", "m3d_vm.h")
WORLD_MODULES=tuple('world/'+name for name in ('m3d.h','m3d.c','m3d_move.c','m3d_cpu.c','m3d_item.c','m3d_onett_traffic.c','m3d_onett_traffic_math.h','m3d_arena.c','m3d_arena_mesh.c','m3d_arena_visual.c','m3d_native.c','m3d_reference.c','m3d_recovery.c','m3d_delfino.c','m3d_delfino_nav.c','m3d_party.c','m3d_party_rules.h','m3d_goop_rules.h','m3d_goop_visual.inc','m3d_objective.h','m3d_combat_rules.h','m3d_surface.h','m3d_playable_regions.h','m3d_holes.h','m3d_tether.h'))
GAME_MODULES+=("m3d_features.h","m3d_stage_choices.h","m3d_respawn.h","m3d_sound.h","m3d_sonic_rules.h","m3d_audio.cpp","m3d_theater.h","m3d_theater.c","m3d_theater_timing.h")
GAME_MODULES+=WORLD_MODULES+("m3d_windows.manifest", "m3d_info.plist")
GAME_MODULES+=("m3d_room.c", "m3d_room.h", "m3d_room_io.c", "m3d_room_io.h", "m3d_disc_convert.c", "m3d_disc_convert.h", "m3d_start.c", "m3d_start.h")

# Tables derived once from the Akaneia roster by native_tables.py: names, ids
# and behaviour codes only. Keeping them here means a build needs no game data.
GENERATED = ("m3d_player_roster.inc", "m3d_roster_data.inc", "m3d_roster_tables.inc", "m3d_live_flags.inc",
             "m3d_effect_data.inc", "m3d_engine_calls.c", "world/m3d_reference_data.inc")

# The window, taskbar and Dock icon, staged into the engine's own folders.
ICONS = {"SmashRoyale.ico": "src/pc/m3d_icon.ico"}


def jobs():
    return os.environ.get("MELEE3D_BUILD_JOBS", str(os.cpu_count() or 4))


def fetch():
    """Clone the engine at its pinned revision, without touching an existing checkout."""
    if not SOURCE.exists():
        WORK.mkdir(parents=True, exist_ok=True)
        subprocess.run(["git", "clone", "--filter=blob:none", "--no-checkout", ENGINE_REPOSITORY, str(SOURCE)], check=True)
        subprocess.run(["git", "checkout", "--detach", ENGINE_REVISION], cwd=SOURCE, check=True)
        subprocess.run(["git", "submodule", "update", "--init", "--recursive", "--jobs", "8"], cwd=SOURCE, check=True)
    actual = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=SOURCE, text=True).strip()
    if actual != ENGINE_REVISION:
        raise ValueError("The engine checkout is at another revision: " + actual)


def stage():
    fetch()
    metadata = json.loads((MODULES / "capacity.json").read_text())
    if metadata["base_revision"] != ENGINE_REVISION or sha(MODULES / "capacity.patch") != metadata["patch_sha256"]:
        raise ValueError("capacity.patch does not match capacity.json")
    changed = set(subprocess.check_output(["git", "diff", "--name-only"], cwd=SOURCE, text=True).splitlines())
    if changed - set(metadata["patched_files"]):
        raise ValueError("The engine checkout has edits outside the recorded patch; save them with native_patch.py first")
    patch = str(MODULES / "capacity.patch")
    if not all(sha(SOURCE / name) == value for name, value in metadata["patched_files"].items()):
        subprocess.run(["git", "apply", "--check", patch], cwd=SOURCE, check=True)
        subprocess.run(["git", "apply", patch], cwd=SOURCE, check=True)
    for name, value in metadata["patched_files"].items():
        if sha(SOURCE / name) != value:
            raise ValueError("Patched source differs: " + name)
    for name in GAME_MODULES:
        stage_module(MODULES / name, SOURCE / "src/pc" / name)
    for name in GENERATED:
        stage_module(MODULES / "generated" / name, SOURCE / "src/pc" / name)
    for name, target in ICONS.items():
        stage_module(ROOT / "assets" / name, SOURCE / target)
    from native_bridge import prepare_bridge
    prepare_bridge(WORK / "mac-runtime")
    return metadata


def source_files():
    """Every source file of ours that ends up in the executable."""
    return ([MODULES / name for name in GAME_MODULES + RUNTIME_MODULES] +
            [MODULES / "generated" / name for name in GENERATED] + [ROOT / "assets" / name for name in ICONS] +
            sorted((ROOT / "native/gd-runtime").iterdir()) + [ROOT / "tools/melee3d/native_bridge.py"])


def record(path, executable, metadata, platform):
    write_json(path, {"platform": platform, "engine_revision": metadata["base_revision"],
                      "patch_sha256": metadata["patch_sha256"], "executable_sha256": sha(executable),
                      "sources": {p.relative_to(ROOT).as_posix(): sha(p) for p in source_files()}})


def verify_record(path, executable):
    """Refuse to package an executable that the current sources did not produce."""
    if not path.is_file():
        raise ValueError("Build the engine first")
    metadata = json.loads(path.read_text())
    if sha(MODULES / "capacity.patch") != metadata["patch_sha256"]:
        raise ValueError("The engine patch changed; build again")
    for name, value in metadata["sources"].items():
        if not (ROOT / name).is_file() or sha(ROOT / name) != value:
            raise ValueError("Source changed; build again: " + name)
    if sha(executable) != metadata["executable_sha256"]:
        raise ValueError("The engine differs from the recorded build; build again")
    return metadata


def verify_build():
    return verify_record(WORK / "native-mac-build.json", BUILD / "melee")


def build():
    metadata = stage()
    subprocess.run(["cmake", "-S", str(SOURCE), "-B", str(BUILD), "-G", "Ninja",
                    "-DCMAKE_BUILD_TYPE=RelWithDebInfo", "-DCMAKE_C_COMPILER=clang", "-DCMAKE_CXX_COMPILER=clang++",
                    "-DCMAKE_OSX_DEPLOYMENT_TARGET=15.0", "-DAURORA_DAWN_PROVIDER=package",
                    "-DAURORA_NOD_PROVIDER=package", "-DAURORA_SDL3_PROVIDER=system"], check=True)
    subprocess.run(["ninja", "-C", str(BUILD), "-j", jobs(), "melee"], check=True)
    subprocess.run(["clang++", "-std=c++20", "-DTARGET_PC=1", "-I" + str(SOURCE / "src"),
                    "-I" + str(SOURCE / "extern/aurora/include"), str(MODULES / "test_native_addresses.cpp"),
                    "-o", str(WORK / "native-address-test")], check=True)
    subprocess.run([str(WORK / "native-address-test")], check=True)
    record(WORK / "native-mac-build.json", BUILD / "melee", metadata, "macOS-arm64")
    print(BUILD / "melee")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["fetch", "stage", "build"])
    {"fetch": fetch, "stage": stage, "build": build}[parser.parse_args().command]()


if __name__ == "__main__":
    main()
