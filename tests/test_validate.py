from __future__ import annotations

import pathlib

from renpy_pipeline import validate


def _codes(report: validate.Report) -> set[str]:
    return {issue.code for issue in report.issues}


def test_valid_pair_passes() -> None:
    report = validate.validate_text("Hello [name], {b}welcome{/b}.", "Bonjour [name], {b}bienvenue{/b}.")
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


def test_check_language_consistency_flags_directory_mismatch(tmp_path: pathlib.Path) -> None:
    tl = tmp_path / "tl"
    (tl / "French_AI").mkdir(parents=True)
    (tl / "French_AI" / "strings.rpy").write_text(
        'translate French strings:\n\n    old "Settings"\n    new "Paramètres"\n',
        encoding="utf-8",
    )

    report = validate.check_language_consistency(tl)
    assert not report.ok
    assert "WRONG_LANGUAGE" in _codes(report)


def test_check_language_consistency_accepts_matching_names(tmp_path: pathlib.Path) -> None:
    tl = tmp_path / "tl"
    (tl / "french").mkdir(parents=True)
    (tl / "french" / "strings.rpy").write_text(
        'translate french strings:\n\n    old "Settings"\n    new "Paramètres"\n',
        encoding="utf-8",
    )

    report = validate.check_language_consistency(tl)
    assert report.ok, report.to_dict()


def test_check_language_consistency_supports_apk_layout(tmp_path: pathlib.Path) -> None:
    tl = tmp_path / "assets" / "x-game" / "x-tl"
    (tl / "x-french").mkdir(parents=True)
    (tl / "x-french" / "x-script.rpy").write_text(
        'translate french strings:\n\n    old "Settings"\n    new "Paramètres"\n',
        encoding="utf-8",
    )

    report = validate.check_language_consistency(tl)
    assert report.ok, report.to_dict()


def test_check_tl_directory_walks_subdirectories(tmp_path: pathlib.Path) -> None:
    tl = tmp_path / "tl" / "french"
    (tl / "girls").mkdir(parents=True)
    (tl / "girls" / "gwen.rpy").write_text(
        'translate french strings:\n\n    old "Hi"\n    new "Salut"\n',
        encoding="utf-8",
    )

    report = validate.check_tl_directory(tl, "french")
    assert report.ok, report.to_dict()
    assert report.checked == 1
