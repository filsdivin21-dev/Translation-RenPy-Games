import hashlib
import json
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "samples", "pc-installation"))
import installer


def make_pack(tmp):
    pack = os.path.join(tmp, "pack")
    french = os.path.join(pack, "french")
    os.makedirs(french)
    content = b"translate french strings:\n    old \"hi\"\n    new \"salut\"\n"
    open(os.path.join(french, "a.rpy"), "wb").write(content)
    h = hashlib.sha256(content).hexdigest()
    json.dump({"files": [{"path": "french/a.rpy", "sha256": h}]},
              open(os.path.join(pack, "manifest.json"), "w"))
    return pack


def make_game(tmp):
    game = os.path.join(tmp, "game")
    tl = os.path.join(game, "game", "tl", "french")
    os.makedirs(tl)
    open(os.path.join(tl, "old.rpy"), "w").write("old")
    return game


def test_install_backup_and_verify():
    tmp = tempfile.mkdtemp()
    try:
        pack = make_pack(tmp)
        game = make_game(tmp)
        rc = installer.install(pack, game)
        assert rc == 0
        target = os.path.join(game, "game", "tl", "french")
        assert os.path.isfile(os.path.join(target, "a.rpy"))
        backup = os.path.join(game, "game", "tl", "french.bak")
        assert os.path.isdir(backup)
        assert os.path.isfile(os.path.join(backup, "old.rpy"))
        ok, msgs = installer.verify(pack, game)
        assert ok
    finally:
        shutil.rmtree(tmp)


def test_uninstall_restore():
    tmp = tempfile.mkdtemp()
    try:
        pack = make_pack(tmp)
        game = make_game(tmp)
        installer.install(pack, game)
        installer.uninstall(game)
        target = os.path.join(game, "game", "tl", "french")
        assert os.path.isfile(os.path.join(target, "old.rpy"))
        assert not os.path.exists(os.path.join(game, "game", "tl", "french.bak"))
    finally:
        shutil.rmtree(tmp)


def test_verify_missing():
    tmp = tempfile.mkdtemp()
    try:
        pack = make_pack(tmp)
        game = os.path.join(tmp, "game2")
        os.makedirs(os.path.join(game, "game", "tl", "french"), exist_ok=True)
        ok, msgs = installer.verify(pack, game)
        assert not ok
    finally:
        shutil.rmtree(tmp)
