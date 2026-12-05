"""Tests for the SDK-free ``translate`` block generator.

The expected identifiers are not invented: they are the ones a real Ren'Py
8.5.3 engine produced for the same statements (they are present in the shipped
translation catalogue of the pilot game, ``07-UnspokenWords``).
"""

from __future__ import annotations

import os

import pytest

from renpy_pipeline import nativegen, scan


def test_encode_say_string_escapes() -> None:
    assert nativegen.encode_say_string("a:b") == '"a:b"'
    assert nativegen.encode_say_string('say "hi"') == '"say \\"hi\\""'
    assert nativegen.encode_say_string("a\nb") == '"a\\nb"'
    # Two consecutive spaces must not collapse in the code form.
    assert nativegen.encode_say_string("a  b") == '"a \\ b"'


def test_say_identifier_matches_engine() -> None:
    # Vectors taken from the engine-generated Chinese catalogue of the pilot.
    assert (
        nativegen.digest_identifier("start", [nativegen.say_code("a", "...")])
        == "start_bb8e4b4e"
    )
    assert (
        nativegen.digest_identifier(
            "start",
            [
                nativegen.say_code(
                    "e", "[mc_name]! Get up for breakfast. It's going to get cold."
                )
            ],
        )
        == "start_5b4e5946"
    )
    assert (
        nativegen.digest_identifier("start", [nativegen.say_code("a", "Mmm...")])
        == "start_4452b55b"
    )
    assert (
        nativegen.digest_identifier("start", [nativegen.say_code("e", "Son... get up...")])
        == "start_8a63c990"
    )


def test_with_clause_changes_identifier() -> None:
    plain = nativegen.digest_identifier("episode1", [nativegen.say_code("z", "Hi")])
    with_clause = nativegen.digest_identifier(
        "episode1", [nativegen.say_code("z", "Hi", "hpunch")]
    )
    assert plain != with_clause


def test_label_dots_are_replaced() -> None:
    identifier = nativegen.digest_identifier("chapter.one", [nativegen.say_code(None, "x")])
    assert identifier.startswith("chapter_one_")


def test_dialogue_units_skip_screen_context(tmp_path) -> None:
    game = tmp_path / "game"
    game.mkdir()
    (game / "script.rpy").write_text(
        "label start:\n"
        '    e "Hello there"\n'
        "    scene bg room\n"
        '    z "Hi" with hpunch\n'
        "\n"
        "screen demo:\n"
        '    text "Help"\n',
        encoding="utf-8",
    )

    units = scan.scan_text(
        (game / "script.rpy").read_text(encoding="utf-8"), "script.rpy"
    ).units
    by_source = {unit.source: unit for unit in units}
    translations = {
        "Hello there": "Bonjour",
        "Hi": "Salut",
        "Help": "Aide",
    }

    tree, problems = nativegen.dialogue_units(str(game), units, translations)
    assert not problems
    entries = tree["script.rpy"]
    assert {entry["source"] for entry in entries} == {"Hello there", "Hi"}
    # "Help" lives in a screen block: it must not get a translate block.
    assert all(entry["source"] != "Help" for entry in entries)
    assert entries[0]["identifier"].startswith("start_")


def test_consecutive_say_lines_get_one_block_each(tmp_path) -> None:
    """Ren'Py 8.5.3 keys each say statement separately (verified on the pilot)."""
    game = tmp_path / "game"
    game.mkdir()
    (game / "script.rpy").write_text(
        'label start:\n    e "One"\n    e "Two"\n', encoding="utf-8"
    )
    units = scan.scan_text(
        (game / "script.rpy").read_text(encoding="utf-8"), "script.rpy"
    ).units
    translations = {"One": "Un", "Two": "Deux"}
    tree, problems = nativegen.dialogue_units(str(game), units, translations)
    assert not problems
    identifiers = [entry["identifier"] for entry in tree["script.rpy"]]
    assert len(identifiers) == 2
    assert len(set(identifiers)) == 2


def test_write_dialogue_tree_round_trips(tmp_path) -> None:
    project = tmp_path / "project"
    game = project / "game"
    game.mkdir(parents=True)
    (game / "script.rpy").write_text('label start:\n    e "Hello"\n', encoding="utf-8")

    units = scan.scan_text(
        (game / "script.rpy").read_text(encoding="utf-8"), "script.rpy"
    ).units
    stats = nativegen.write_dialogue_tree(
        str(game), units, {"Hello": "Bonjour"}, "french", str(game)
    )
    assert stats.blocks == 1
    target = game / "tl" / "french" / "script.rpy"
    assert target.exists()
    text = target.read_text(encoding="utf-8")
    assert "translate french start_" in text
    assert 'e "Bonjour"' in text


def test_menu_units_do_not_produce_translate_blocks(tmp_path) -> None:
    """Menu captions/choices are `strings` entries, never identifiers.

    Verified against the real engine (Ren'Py 8.5.1): `renpy translate` writes no
    menu block for this game, and menus go through the string store.
    """
    game = tmp_path / "game"
    game.mkdir()
    (game / "script.rpy").write_text(
        'label start:\n    menu:\n        "Go left":\n            jump done\n'
        "label done:\n    return\n",
        encoding="utf-8",
    )
    units = scan.scan_text(
        (game / "script.rpy").read_text(encoding="utf-8"), "script.rpy"
    ).units
    assert any(unit.kind == scan.KIND_MENU for unit in units)

    tree, problems = nativegen.dialogue_units(str(game), units, {"Go left": "À gauche"})
    assert not problems
    assert not tree.get("script.rpy")
