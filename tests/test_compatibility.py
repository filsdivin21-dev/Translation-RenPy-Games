import json
import os
import tempfile

from renpy_pipeline.compatibility import classify, STATUSES


def test_godot_non_compatible():
    status, reasons = classify({"engine": "godot", "rpy_decompiled": 0})
    assert status == "NON_COMPATIBLE"


def test_downloader_adaptation():
    status, reasons = classify({"engine": "renpy", "rpy_decompiled": 5, "notes": ["APK downloader : le contenu du jeu n'est pas embarqué."], "apk_file": "x.apk"})
    assert status == "COMPATIBLE_AVEC_ADAPTATION"
    assert any("downloader" in r.lower() for r in reasons)


def test_renpy_with_sdk_compatible():
    status, reasons = classify({"engine": "renpy", "renpy_sdk_version": "8.5.1", "rpy_decompiled": 10})
    assert status == "COMPATIBLE"


def test_renpy_no_sdk_adaptation():
    status, reasons = classify({"engine": "renpy", "rpy_decompiled": 5})
    assert status == "COMPATIBLE_AVEC_ADAPTATION"


def test_no_scripts_non_teste():
    status, reasons = classify({"engine": "renpy", "rpy_decompiled": 0, "files_extracted": 0})
    assert status == "NON_TESTE"


def test_status_in_statuses():
    for m in [{"engine": "renpy", "rpy_decompiled": 1}, {"engine": "godot"}, {"engine": "renpy", "rpy_decompiled": 0, "files_extracted": 0}]:
        s, _ = classify(m)
        assert s in STATUSES
