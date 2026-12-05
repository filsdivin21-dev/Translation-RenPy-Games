"""Compatibility classifier for Ren'Py translation packs.

Classifies a game (from its manifest dict or JSON file) into one of:
  COMPATIBLE              - Ren'Py engine, known version, structure supports tl/
  COMPATIBLE_AVEC_ADAPTATION - Ren'Py but needs adaptation (unknown version, downloader, etc.)
  NON_COMPATIBLE          - not Ren'Py (e.g. Godot) or no tl mechanism
  NON_TESTE               - insufficient information
"""
import json
import os
import sys


STATUSES = ("COMPATIBLE", "COMPATIBLE_AVEC_ADAPTATION", "NON_COMPATIBLE", "NON_TESTE")


def classify(manifest):
    """Return (status, reasons_list) for a manifest dict."""
    reasons = []
    engine = (manifest.get("engine") or "").lower()
    if engine != "renpy":
        reasons.append("engine is not Ren'Py: %s" % engine)
        return "NON_COMPATIBLE", reasons
    # Ren'Py: check version info
    rpy_decompiled = manifest.get("rpy_decompiled", 0) or 0
    files_extracted = manifest.get("files_extracted", 0) or 0
    notes = manifest.get("notes") or []
    note_text = " ".join(str(n) for n in notes).lower()
    apk = (manifest.get("apk_file") or "").lower()

    # downloader APK => content not embedded
    if "downloader" in note_text or "downloader" in apk:
        reasons.append("APK is a downloader; game content not embedded")
        return "COMPATIBLE_AVEC_ADAPTATION", reasons

    # unknown Ren'Py SDK version -> adaptation needed
    version = manifest.get("version_in_source")
    # We don't have SDK version in manifest; treat as unknown
    reasons.append("Ren'Py SDK version not recorded in manifest (to be confirmed)")

    if rpy_decompiled == 0 and files_extracted == 0:
        reasons.append("no decompiled scripts or extracted files")
        return "NON_TESTE", reasons

    sdk = manifest.get("renpy_sdk_version")
    if sdk and rpy_decompiled > 0:
        reasons.append("Ren'Py SDK version recorded: %s" % sdk)
        tdirs = manifest.get("translation_directories") or {}
        if tdirs:
            reasons.append("existing translation languages: %s" % ", ".join(sorted(tdirs.keys())))
        return "COMPATIBLE", reasons

    if rpy_decompiled > 0:
        reasons.append("decompiled .rpy scripts available: %d" % rpy_decompiled)
        # translation directories present?
        tdirs = manifest.get("translation_directories") or {}
        if tdirs:
            reasons.append("existing translation languages: %s" % ", ".join(sorted(tdirs.keys())))
        return "COMPATIBLE_AVEC_ADAPTATION", reasons

    reasons.append("insufficient structural information")
    return "NON_TESTE", reasons


def classify_file(path):
    with open(path, encoding="utf-8") as f:
        manifest = json.load(f)
    return classify(manifest)


def main():
    if len(sys.argv) < 2:
        print("Usage: python -m renpy_pipeline.compatibility <manifest.json>", file=sys.stderr)
        sys.exit(2)
    status, reasons = classify_file(sys.argv[1])
    print(status)
    for r in reasons:
        print(" - " + r)


if __name__ == "__main__":
    main()
