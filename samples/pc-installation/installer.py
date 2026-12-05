#!/usr/bin/env python3
"""Simple PC installer for French translation packs (Ren'Py games).

Usage:
  python installer.py install --pack <pack_dir> --game <game_dir>
  python installer.py uninstall --game <game_dir>
  python installer.py verify --pack <pack_dir> --game <game_dir>
  python installer.py update --pack <pack_dir> --game <game_dir>

A pack directory contains a `french/` folder with .rpy files and a manifest.json.
The installer copies the pack into <game_dir>/game/tl/french/, backing up any
existing content under <game_dir>/game/tl/french.bak/.
"""
import argparse
import hashlib
import json
import os
import shutil
import sys

TL_REL = os.path.join("game", "tl")
FRENCH = "french"
BACKUP = "french.bak"


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _manifest(pack_dir):
    # pack_dir may be the game-id dir (containing pc/french) or the french dir itself
    candidates = [
        os.path.join(pack_dir, "french", "manifest.json"),
        os.path.join(pack_dir, "manifest.json"),
        os.path.join(pack_dir, "pc", "french", "manifest.json"),
    ]
    for c in candidates:
        if os.path.isfile(c):
            with open(c, encoding="utf-8") as f:
                return json.load(f), os.path.dirname(c)
    raise FileNotFoundError("manifest.json not found in pack")


def _french_src_dir(pack_dir):
    for sub in ("french", os.path.join("pc", "french"), os.path.join("android", "french")):
        d = os.path.join(pack_dir, sub)
        if os.path.isdir(d):
            return d
    raise FileNotFoundError("french/ directory not found in pack")


def install(pack_dir, game_dir, force=False):
    src = _french_src_dir(pack_dir)
    tl_dir = os.path.join(game_dir, TL_REL)
    target = os.path.join(tl_dir, FRENCH)
    backup = os.path.join(tl_dir, BACKUP)
    os.makedirs(tl_dir, exist_ok=True)
    if os.path.exists(target):
        if os.path.exists(backup):
            shutil.rmtree(backup)
        shutil.move(target, backup)
        print("Backed up existing", target, "->", backup)
    shutil.copytree(src, target)
    print("Installed pack into", target)
    # verify
    ok, msgs = verify(pack_dir, game_dir)
    for m in msgs:
        print(m)
    if not ok:
        print("WARNING: verification failed", file=sys.stderr)
        return 1
    return 0


def uninstall(game_dir):
    tl_dir = os.path.join(game_dir, TL_REL)
    target = os.path.join(tl_dir, FRENCH)
    backup = os.path.join(tl_dir, BACKUP)
    if os.path.exists(target):
        shutil.rmtree(target)
        print("Removed", target)
    if os.path.exists(backup):
        shutil.move(backup, target)
        print("Restored backup ->", target)
    else:
        print("No backup to restore.")
    return 0


def verify(pack_dir, game_dir):
    try:
        manifest, _ = _manifest(pack_dir)
    except FileNotFoundError as e:
        return False, [str(e)]
    src = _french_src_dir(pack_dir)
    tl_dir = os.path.join(game_dir, TL_REL, FRENCH)
    msgs = []
    ok = True
    files = manifest.get("files", [])
    if not files:
        # verify all files present
        for root, _, fs in os.walk(src):
            for name in fs:
                rel = os.path.relpath(os.path.join(root, name), src)
                dst = os.path.join(tl_dir, rel)
                if not os.path.isfile(dst):
                    ok = False
                    msgs.append("MISSING " + rel)
        msgs.append("Verified presence of all pack files." if ok else "Missing files.")
        return ok, msgs
    for entry in files:
        rel = entry["path"]
        # path may include french/ prefix
        if rel.startswith("french/"):
            rel = rel[len("french/"):]
        src_file = os.path.join(src, rel)
        dst_file = os.path.join(tl_dir, rel)
        if not os.path.isfile(dst_file):
            ok = False
            msgs.append("MISSING " + rel)
            continue
        if "sha256" in entry:
            actual = _sha256(dst_file)
            if actual != entry["sha256"]:
                ok = False
                msgs.append("HASH MISMATCH " + rel)
            else:
                msgs.append("OK " + rel)
    return ok, msgs


def update(pack_dir, game_dir):
    # uninstall then install, keeping one backup
    uninstall(game_dir)
    return install(pack_dir, game_dir)


def main():
    ap = argparse.ArgumentParser(description="PC installer for French translation packs")
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("install", "verify", "update"):
        p = sub.add_parser(name)
        p.add_argument("--pack", required=True)
        p.add_argument("--game", required=True)
    u = sub.add_parser("uninstall")
    u.add_argument("--game", required=True)
    args = ap.parse_args()
    if args.cmd == "install":
        sys.exit(install(args.pack, args.game))
    elif args.cmd == "uninstall":
        sys.exit(uninstall(args.game))
    elif args.cmd == "verify":
        ok, msgs = verify(args.pack, args.game)
        for m in msgs:
            print(m)
        sys.exit(0 if ok else 1)
    elif args.cmd == "update":
        sys.exit(update(args.pack, args.game))


if __name__ == "__main__":
    main()
