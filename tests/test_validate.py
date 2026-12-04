"""Validation gate tests.

The first group is the Phase 1 regression suite (token preservation, mask
markers, language consistency, duplicate detection).  The second group covers
Phase 2: direct AI translations, i.e. translations produced *without* masking,
must still preserve tags, interpolations, escapes and structure.
"""

from __future__ import annotations

import pathlib

from renpy_pipeline import validate


def _codes(report: validate.Report) -> set[str]:
    return {issue.code for issue in report.issues}


def _write(path: pathlib.Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


# ---------------------------------------------------------------------------
# Phase 1 regressions
# ---------------------------------------------------------------------------


def test_valid_pair_passes() -> None:
    report = validate.validate_text(
        "Hello [name], {b}welcome{/b}.", "Bonjour [name], {b}bienvenue{/b}."
    )
    assert report.ok
    assert report.checked == 1


def test_missing_token_is_an_error() -> None:
    report = validate.validate_text("Hello {b}world{/b}", "Bonjour le monde")
    assert not report.ok
    assert "TOKEN_MISSING" in _codes(report)


def test_extra_token_is_an_error() -> None:
    report = validate.validate_text("Hello", "Bonjour {b}")
    assert not report.ok
    assert "TOKEN_EXTRA" in _codes(report)


def test_empty_translation_is_an_error() -> None:
    report = validate.validate_text("Hello", "   ")
    assert not report.ok
    assert "EMPTY_TRANSLATION" in _codes(report)


def test_leftover_mask_marker_is_an_error() -> None:
    report = validate.validate_text("Hello [name]", "Bonjour [[R0]]")
    assert not report.ok
    assert "MASK_NOT_RESTORED" in _codes(report)


def test_identical_is_a_warning_by_default() -> None:
    report = validate.validate_text("Hello", "Hello")
    assert report.ok
    assert "IDENTICAL" in _codes(report)


def test_identical_can_be_an_error() -> None:
    report = validate.validate_text("Hello", "Hello", allow_identical=False)
    assert not report.ok
    assert "IDENTICAL" in _codes(report)


def test_strict_order_detects_swapped_tags() -> None:
    loose = validate.validate_text("{b}a{/b}", "{/b}a{b}")
    assert loose.ok
    assert "TOKEN_ORDER" in _codes(loose)

    strict = validate.validate_text("{b}a{/b}", "{/b}a{b}", strict_order=True)
    assert not strict.ok
    assert "TOKEN_ORDER" in _codes(strict)


def test_unbalanced_source_is_reported() -> None:
    report = validate.validate_text("a {b without end", "a {b sans fin")
    assert not report.ok
    assert "UNBALANCED" in _codes(report)


def test_validate_pairs_aggregates() -> None:
    report = validate.validate_pairs(
        [
            {"id": "a", "source": "Hello [x]", "translation": "Bonjour [x]"},
            {"id": "b", "source": "Hello [x]", "translation": "Bonjour"},
        ]
    )
    assert report.checked == 2
    assert [issue.unit_id for issue in report.errors] == ["b"]


def test_check_language_consistency_flags_directory_mismatch(
    tmp_path: pathlib.Path,
) -> None:
    tl = tmp_path / "tl"
    _write(
        tl / "French_AI" / "strings.rpy",
        'translate French strings:\n\n    old "Settings"\n    new "Paramètres"\n',
    )

    report = validate.check_language_consistency(tl)
    assert not report.ok
    assert "WRONG_LANGUAGE" in _codes(report)


def test_check_language_consistency_accepts_matching_names(
    tmp_path: pathlib.Path,
) -> None:
    tl = tmp_path / "tl"
    _write(
        tl / "french" / "strings.rpy",
        'translate french strings:\n\n    old "Settings"\n    new "Paramètres"\n',
    )

    report = validate.check_language_consistency(tl)
    assert report.ok, report.to_dict()


def test_check_language_consistency_supports_apk_layout(
    tmp_path: pathlib.Path,
) -> None:
    tl = tmp_path / "assets" / "x-game" / "x-tl"
    _write(
        tl / "x-french" / "x-script.rpy",
        'translate french strings:\n\n    old "Settings"\n    new "Paramètres"\n',
    )

    report = validate.check_language_consistency(tl)
    assert report.ok, report.to_dict()


def test_check_tl_directory_walks_subdirectories(tmp_path: pathlib.Path) -> None:
    tl = tmp_path / "tl" / "french"
    _write(
        tl / "girls" / "gwen.rpy",
        'translate french strings:\n\n    old "Hi"\n    new "Salut"\n',
    )

    report = validate.check_tl_directory(tl, "french")
    assert report.ok, report.to_dict()
    assert report.checked == 1


def test_check_tl_directory_detects_duplicate_identifier(
    tmp_path: pathlib.Path,
) -> None:
    tl = tmp_path / "tl" / "french"
    block = (
        "translate french start_abc:\n"
        "\n"
        '    # e "Hello"\n'
        '    e "{text}"\n'
    )
    _write(tl / "a.rpy", block.format(text="Bonjour"))
    _write(tl / "b.rpy", block.format(text="Salut"))

    report = validate.check_tl_directory(tl, "french")
    assert not report.ok
    assert "DUPLICATE_IDENTIFIER" in _codes(report)


def test_check_tl_directory_detects_conflicting_old(tmp_path: pathlib.Path) -> None:
    tl = tmp_path / "tl" / "french"
    _write(
        tl / "a.rpy",
        'translate french strings:\n\n    old "Hi"\n    new "Salut"\n',
    )
    _write(
        tl / "b.rpy",
        'translate french strings:\n\n    old "Hi"\n    new "Bonjour"\n',
    )

    report = validate.check_tl_directory(tl, "french")
    assert not report.ok
    assert "CONFLICTING_OLD" in _codes(report)


# ---------------------------------------------------------------------------
# Phase 2: direct (unmasked) translation validation
# ---------------------------------------------------------------------------


def test_direct_translation_preserves_tags_vars_and_escapes() -> None:
    # validate_text works on *logical* text: the scanner has already turned
    # \{ and \[ into {{ and [[ (see strings.unescape).
    source = (
        "Hello [name], {b}welcome{/b}. A literal brace: {{ and bracket: [[."
        "\nSecond line with a percent: %%."
    )
    translation = (
        "Bonjour [name], {b}bienvenue{/b}. Une accolade littérale : {{ "
        "et un crochet : [[."
        "\nDeuxième ligne avec un pourcentage : %%."
    )
    report = validate.validate_text(source, translation)
    assert report.ok, report.to_dict()
    assert report.checked == 1


def test_direct_translation_missing_variable_is_an_error() -> None:
    report = validate.validate_text(
        "Talk to [player_name] now.", "Parle maintenant."
    )
    assert not report.ok
    assert "TOKEN_MISSING" in _codes(report)


def test_direct_translation_extra_variable_is_an_error() -> None:
    report = validate.validate_text("Hello.", "Bonjour [player_name].")
    assert not report.ok
    assert "TOKEN_EXTRA" in _codes(report)


def test_direct_translation_swapped_variables_warn_by_default() -> None:
    source = "A [x] B [y] C"
    translation = "A [y] B [x] C"

    loose = validate.validate_text(source, translation)
    assert loose.ok
    assert "TOKEN_ORDER" in _codes(loose)

    strict = validate.validate_text(source, translation, strict_order=True)
    assert not strict.ok
    assert "TOKEN_ORDER" in _codes(strict)


def test_direct_translation_preserves_newlines() -> None:
    report = validate.validate_text("Line one\nLine two", "Ligne un\nLigne deux")
    assert report.ok, report.to_dict()

    dropped = validate.validate_text("Line one\nLine two", "Ligne un Ligne deux")
    assert not dropped.ok
    assert "TOKEN_MISSING" in _codes(dropped)


def test_direct_translation_control_character_is_an_error() -> None:
    report = validate.validate_text("Hello", "Bonjour\x07")
    assert not report.ok
    assert "CONTROL_CHAR" in _codes(report)


def test_direct_translation_nul_is_an_error() -> None:
    report = validate.validate_text("Hello", "Bonjour\x00")
    assert not report.ok
    assert "CONTROL_CHAR" in _codes(report)


def test_direct_translation_without_prose_is_a_warning() -> None:
    report = validate.validate_text("Hello {b}world{/b}", "{b}{/b}")
    assert report.ok  # warning only
    assert "NO_PROSE" in _codes(report)


def test_direct_translation_duplicate_ids_are_errors() -> None:
    report = validate.validate_pairs(
        [
            {"id": "same", "source": "Hello", "translation": "Bonjour"},
            {"id": "same", "source": "Bye", "translation": "Salut"},
        ]
    )
    assert not report.ok
    assert "DUPLICATE_ID" in _codes(report)
    assert report.checked == 2


def test_direct_translation_invalid_pair_is_reported() -> None:
    report = validate.validate_pairs(
        [
            "not an object",  # type: ignore[list-item]
            {"id": "bad", "source": 1, "translation": "Bonjour"},
        ]
    )
    assert not report.ok
    assert "INVALID_PAIR" in _codes(report)
    assert report.checked == 2


def test_direct_translation_length_ratio_is_a_warning() -> None:
    report = validate.validate_text("Bonjour le monde.", "B" * 200, max_ratio=3.0)
    assert report.ok
    assert "LENGTH_RATIO" in _codes(report)


def test_direct_translation_missing_closing_tag_is_an_error() -> None:
    report = validate.validate_text("A {b}bold{/b} word.", "Un mot {b}gras.")
    assert not report.ok
    assert "TOKEN_MISSING" in _codes(report)


def test_direct_translation_unbalanced_translation_tag_is_an_error() -> None:
    report = validate.validate_text("A {b}bold{/b} word.", "Un mot {b gras.")
    assert not report.ok
    assert "UNBALANCED" in _codes(report)


def test_direct_translation_literal_roundtrip() -> None:
    report = validate.validate_text(
        "Hello [name], {b}how are you?{/b}",
        "Bonjour [name], {b}comment vas-tu ?{/b}",
        unit_id="test_literal",
    )
    assert report.ok
    assert report.checked == 1


def test_direct_translation_does_not_require_masking() -> None:
    """A direct translation with all fragments intact must pass without mask()."""
    source = "Welcome, [player_name]! {i}Enjoy{/i} your stay.\nHave fun."
    translation = "Bienvenue, [player_name] ! {i}Profitez{/i} de votre séjour.\nAmusez-vous."
    report = validate.validate_text(source, translation)
    assert report.ok, report.to_dict()
    assert "MASK_NOT_RESTORED" not in _codes(report)
