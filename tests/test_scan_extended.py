"""Phase 2 scanner coverage: monologues, screen text and multiline _p strings."""

from __future__ import annotations

import pytest

from renpy_pipeline import scan


def _sources(result: scan.ScanResult) -> list[str]:
    return [unit.source for unit in result.units]


def _kinds(result: scan.ScanResult) -> list[str]:
    return [unit.kind for unit in result.units]


# ---------------------------------------------------------------------------
# Triple-quoted monologues
# ---------------------------------------------------------------------------


def test_scan_monologue_splits_paragraphs_like_the_engine() -> None:
    text = (
        "label start:\n"
        '    e """Hello there.\n'
        "\n"
        "    Second paragraph with [name] and {b}bold{/b}.\n"
        '    """\n'
    )
    result = scan.scan_text(text, "script.rpy")

    assert result.problems == []
    assert _kinds(result) == [scan.KIND_MONOLOGUE, scan.KIND_MONOLOGUE]
    assert _sources(result) == [
        "Hello there.",
        "Second paragraph with [name] and {b}bold{/b}.",
    ]
    assert result.units[0].speaker == "e"


def test_scan_monologue_single_and_none_delimiters() -> None:
    single = scan.scan_text(
        'rpy monologue single\nlabel start:\n    e """Line one\n    line two"""\n',
        "script.rpy",
    )
    assert _sources(single) == ["Line one", "line two"]

    none = scan.scan_text(
        'rpy monologue none\nlabel start:\n    e """Line one\n    line two"""\n',
        "script.rpy",
    )
    assert _sources(none) == ["Line one\nline two"]


def test_scan_monologue_preserves_part_order_past_ten_parts() -> None:
    body = "\n\n".join(f"Part {index}" for index in range(12))
    result = scan.scan_text(f'label start:\n    e """{body}"""\n', "script.rpy")
    assert _sources(result) == [f"Part {index}" for index in range(12)]


def test_scan_monologue_skips_clear_and_raw_strings() -> None:
    text = (
        "label start:\n"
        '    e """First\n'
        "\n"
        "    {clear}\n"
        "\n"
        '    Last"""\n'
        "\n"
        '    e r"""Raw \\n text"""\n'
    )
    result = scan.scan_text(text, "script.rpy")

    assert _sources(result) == ["First", "Last"]


def test_scan_ignores_python_docstrings() -> None:
    text = (
        "init python:\n"
        "    def helper():\n"
        '        """This is documentation, not dialogue."""\n'
        "        return 1\n"
    )
    assert scan.scan_text(text, "script.rpy").units == []


def test_scan_ignores_triple_strings_inside_translate_blocks() -> None:
    text = (
        "translate french start_abc:\n"
        "\n"
        '    e """Bonjour\n'
        "\n"
        '    Monde"""\n'
    )
    result = scan.scan_text(text, "tl/french/script.rpy")
    assert result.units == []


def test_scan_ignores_bare_triple_in_translate_python_block() -> None:
    text = (
        "translate python start_abc:\n"
        '    """This is a translated python block, not a monologue."""\n'
    )
    result = scan.scan_text(text, "tl/french/script.rpy")
    assert result.units == []


# ---------------------------------------------------------------------------
# Screen text
# ---------------------------------------------------------------------------


def test_scan_extracts_static_screen_text() -> None:
    text = (
        "screen main_menu():\n"
        '    text "Hello [name]"\n'
        '    textbutton "Start" action Start()\n'
        '    label "Credits"\n'
        '    text "OK" size 20\n'
    )
    result = scan.scan_text(text, "screens.rpy")

    assert result.problems == []
    assert _kinds(result) == [scan.KIND_SCREEN] * 4
    assert _sources(result) == ["Hello [name]", "Start", "Credits", "OK"]


def test_scan_skips_dynamic_and_untranslatable_screen_text() -> None:
    text = (
        "screen hud():\n"
        '    text "Hi" + player_name\n'
        '    text "OK" substitute False\n'
        '    text "[config.name!t]"\n'
        '    text "[page]"\n'
        '    text "<"\n'
        '    text "v[config.version]"\n'
        '    text "([persistent.font_size]px)"\n'
        '    text _("Already wrapped")\n'
        '    text "{b}ok{/b}"\n'
    )
    result = scan.scan_text(text, "screens.rpy")

    # Only the _() call and the real lowercase prose are translatable units.
    # The others are runtime expressions, substitute-disabled, pure
    # interpolation/symbol noise, or a formatting residue like "(px)".
    assert _kinds(result) == [scan.KIND_PYTHON, scan.KIND_SCREEN]
    assert _sources(result) == ["Already wrapped", "{b}ok{/b}"]


def test_scan_screen_stack_ends_at_next_top_level_statement() -> None:
    text = (
        "screen first():\n"
        '    text "Inside first"\n'
        "\n"
        "label start:\n"
        '    "Dialogue, not screen text"\n'
    )
    result = scan.scan_text(text, "script.rpy")

    assert _sources(result) == ["Inside first", "Dialogue, not screen text"]
    assert _kinds(result) == [scan.KIND_SCREEN, scan.KIND_SAY]


def test_scan_extracts_triple_quoted_screen_text() -> None:
    text = (
        "screen about():\n"
        '    text """A long about text\n'
        '    on two lines"""\n'
    )
    result = scan.scan_text(text, "screens.rpy")

    assert _kinds(result) == [scan.KIND_SCREEN]
    assert _sources(result) == ["A long about text\n    on two lines"]


# ---------------------------------------------------------------------------
# Triple-quoted _p()/_() strings (multiline about text)
# ---------------------------------------------------------------------------


def test_scan_extracts_and_reformats_triple_p_string() -> None:
    text = (
        'define gui.about = _p("""\n'
        "    These two lines will be combined together\n"
        "    to form a long line.\n"
        "\n"
        "    This line will be separate.\n"
        '    """)\n'
    )
    result = scan.scan_text(text, "options.rpy")

    assert _kinds(result) == [scan.KIND_PYTHON]
    assert _sources(result) == [
        "These two lines will be combined together to form a long line."
        "\n\nThis line will be separate."
    ]


def test_scan_extracts_triple_underscore_string_as_python_string() -> None:
    text = 'define title = _("""Hello\nthere""")\n'
    result = scan.scan_text(text, "options.rpy")

    assert _kinds(result) == [scan.KIND_PYTHON]
    assert _sources(result) == ["Hello\nthere"]


def test_scan_skips_triple_p_string_inside_translate_block() -> None:
    text = (
        "translate french strings:\n"
        '    old "About"\n'
        '    new _p("""\n'
        "    À propos\n"
        '    """)\n'
    )
    result = scan.scan_text(text, "tl/french/strings.rpy")

    # Only the old key is a source unit; the new value is a translation.
    assert _sources(result) == ["About"]


def test_scan_reports_unclosed_triple_string() -> None:
    result = scan.scan_text('label start:\n    e """never closed\n', "script.rpy")
    assert result.problems
    assert "unclosed triple-quoted string" in result.problems[0]
