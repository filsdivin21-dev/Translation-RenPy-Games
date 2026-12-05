from __future__ import annotations

import pathlib

from renpy_pipeline import scan


def _sources(result: scan.ScanResult) -> list[str]:
    return [unit.source for unit in result.units]


def test_scan_fixture_counts(sample_game: pathlib.Path) -> None:
    result = scan.scan_tree(sample_game)

    assert result.problems == []
    assert result.files == 1
    assert result.counts_by_kind() == {
        scan.KIND_MENU: 3,
        scan.KIND_PYTHON: 2,
        scan.KIND_SAY: 7,
    }


def test_scan_captures_speaker_and_identifier() -> None:
    text = 'e happy "Hello" id greeting\n'
    result = scan.scan_text(text, "script.rpy")

    assert result.count == 1
    unit = result.units[0]
    assert unit.kind == scan.KIND_SAY
    assert unit.speaker == "e happy"
    assert unit.identifier == "greeting"


def test_scan_accepts_say_clauses_in_any_order() -> None:
    text = (
        'e "Hello" with dissolve id greeting nointeract\n'
        'e "Bye" id farewell with Dissolve(0.5)\n'
        'e @ happy "Temporary attributes"\n'
        'e "Args" (interact=False)\n'
    )
    result = scan.scan_text(text, "script.rpy")

    assert [unit.source for unit in result.units] == [
        "Hello",
        "Bye",
        "Temporary attributes",
        "Args",
    ]
    assert [unit.identifier for unit in result.units[:2]] == ["greeting", "farewell"]
    assert result.units[2].speaker == "e @ happy"


def test_scan_ignores_non_dialogue_statements() -> None:
    text = (
        'play music "theme.ogg"\n'
        'scene bg "room.png"\n'
        'show eileen "happy.png"\n'
        'voice "line.ogg"\n'
        'define e = Character("Eileen")\n'
        'image logo = "logo.png"\n'
    )
    result = scan.scan_text(text, "script.rpy")

    assert result.units == []


def test_scan_keeps_underscore_strings() -> None:
    text = (
        "init python:\n"
        "    def title():\n"
        '        return _("Sample Game")\n'
        "\n"
        'define e = Character(_("Eileen"))\n'
    )
    result = scan.scan_text(text, "script.rpy")

    assert [unit.kind for unit in result.units] == [scan.KIND_PYTHON, scan.KIND_PYTHON]
    assert _sources(result) == ["Sample Game", "Eileen"]


def test_scan_handles_menu_conditions_and_captions() -> None:
    text = (
        "menu:\n"
        '    "What now?"\n'
        '\n'
        '    "Yes":\n'
        "        pass\n"
        '\n'
        '    "Maybe" if unlocked:\n'
        "        pass\n"
    )
    result = scan.scan_text(text, "script.rpy")

    assert [unit.kind for unit in result.units] == [
        scan.KIND_SAY,
        scan.KIND_MENU,
        scan.KIND_MENU,
    ]


def test_scan_extracts_translate_strings_blocks() -> None:
    text = (
        "translate french strings:\n"
        "\n"
        '    old "Settings"\n'
        '    new "Paramètres"\n'
        "\n"
        '    old "Quit"\n'
        '    new "Quitter"\n'
    )
    result = scan.scan_text(text, "tl/french/strings.rpy")

    assert _sources(result) == ["Settings", "Quit"]
    assert {unit.language for unit in result.units} == {"french"}
    assert {unit.kind for unit in result.units} == {scan.KIND_STRING}


def test_scan_skips_translate_unit_bodies() -> None:
    text = (
        "translate french start_abc:\n"
        "\n"
        '    e "Bonjour"\n'
    )
    result = scan.scan_text(text, "tl/french/script.rpy")

    assert result.units == []


def test_scan_tree_skips_tl_by_default(sample_game: pathlib.Path, tmp_path: pathlib.Path) -> None:
    tl_dir = sample_game / "game" / "tl" / "french"
    assert not tl_dir.exists()

    # Build an isolated copy so the session fixture is never modified.
    project = tmp_path / "project"
    (project / "game").mkdir(parents=True)
    (project / "game" / "script.rpy").write_text('label start:\n    "Hi"\n', encoding="utf-8")
    (project / "game" / "tl" / "french").mkdir(parents=True)
    (project / "game" / "tl" / "french" / "strings.rpy").write_text(
        'translate french strings:\n    old "Hi"\n    new "Salut"\n', encoding="utf-8"
    )

    default = scan.scan_tree(project)
    assert default.count == 1

    with_tl = scan.scan_tree(project, include_tl=True)
    assert with_tl.count == 2


def test_scan_text_handles_comments_and_escaped_quotes() -> None:
    text = (
        '    e "A \\"quoted\\" line"  # trailing comment\n'
        '    # "not dialogue"\n'
    )
    result = scan.scan_text(text, "script.rpy")

    assert _sources(result) == ['A "quoted" line']


# ---------------------------------------------------------------------------
# Phase 2: screen strings, monologues, multiline (Priority 4)
# ---------------------------------------------------------------------------


def test_scan_extracts_screen_text_without_underscore() -> None:
    text = 'screen hello:\n    text "Hello World"\n'
    result = scan.scan_text(text, "screens.rpy")
    assert any(unit.kind == scan.KIND_SCREEN for unit in result.units)
    screen_unit = next(u for u in result.units if u.kind == scan.KIND_SCREEN)
    assert screen_unit.source == "Hello World"


def test_scan_extracts_triple_quoted_monologue() -> None:
    text = 'label start:\n    e """Hello\nWorld"""\n'
    result = scan.scan_text(text, "script.rpy")
    assert any(unit.kind == scan.KIND_MONOLOGUE for unit in result.units)
    mono = [u for u in result.units if u.kind == scan.KIND_MONOLOGUE]
    assert len(mono) >= 1
    assert "Hello" in mono[0].source


def test_scan_multiline_screen_string() -> None:
    text = 'screen info:\n    text "Line one\\nLine two"\n'
    result = scan.scan_text(text, "screens.rpy")
    screen_units = [u for u in result.units if u.kind == scan.KIND_SCREEN]
    assert len(screen_units) == 1
    assert "Line one" in screen_units[0].source


def test_scan_rejects_short_screen_interpolation_only() -> None:
    """Screen text with only interpolation and <2 letters is not translatable."""
    text = 'screen hud:\n    text "[x]"\n'
    result = scan.scan_text(text, "screens.rpy")
    assert all(u.kind != scan.KIND_SCREEN for u in result.units)


def test_scan_single_quote_and_backtick_literals() -> None:
    text = "label start:\n    e 'Single quoted'\n    e `Backtick quoted`\n"
    result = scan.scan_text(text, "script.rpy")
    sources = _sources(result)
    assert "Single quoted" in sources
    assert "Backtick quoted" in sources


def test_scan_r_prefix_raw_literal_skipped() -> None:
    """Raw string literals (r\"...\") are skipped as non-translatable."""
    text = 'label start:\n    e r"raw \\n string"\n'
    result = scan.scan_text(text, "script.rpy")
    # Raw literals should not produce say units
    say_units = [u for u in result.units if u.kind == scan.KIND_SAY]
    assert len(say_units) == 0


def test_scan_handles_multiple_triple_strings_on_one_line() -> None:
    text = (
        'init python:\n'
        '    renpy.register_shader("x", variables="""\n'
        '        uniform float u;\n'
        '    """, fragment_functions="""\n'
        '        vec2 f() { return vec2(0.0); }\n'
        '    """)\n'
    )
    result = scan.scan_text(text, "shader.rpy")

    assert result.problems == []
    # No translatable units in a pure shader file.
    assert result.count == 0


def test_scan_handles_closing_and_opening_delimiter_on_same_line() -> None:
    text = (
        'init python:\n'
        '    class A:\n'
        '        """\n'
        '        Docstring body.\n'
        '        """\n'
        '        x = 1\n'
    )
    result = scan.scan_text(text, "doc.rpy")

    assert result.problems == []
