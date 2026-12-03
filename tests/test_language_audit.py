"""Tests that encode the ``French`` / ``French_AI`` audit findings.

These are regression tests: the pipeline must reject the historical PT3
patterns (mixed language names, ``auto_`` identifiers carrying old/new pairs)
and accept the documented, engine-valid pattern.
"""

from __future__ import annotations

import pathlib

from renpy_pipeline import validate


def _write(path: pathlib.Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _codes(report: validate.Report) -> set[str]:
    return {issue.code for issue in report.issues}


def test_auto_identifier_is_rejected(tmp_path: pathlib.Path) -> None:
    tl = tmp_path / "tl" / "french"
    _write(
        tl / "script.rpy",
        "translate french auto_1:\n"
        "\n"
        '    old "Settings"\n'
        '    new "Paramètres"\n',
    )

    report = validate.check_tl_directory(tl, "french")
    assert not report.ok
    assert "FAKE_IDENTIFIER" in _codes(report)


def test_old_key_must_come_from_sources(tmp_path: pathlib.Path) -> None:
    tl = tmp_path / "tl" / "french"
    _write(
        tl / "strings.rpy",
        'translate french strings:\n\n    old "Hello"\n    new "Bonjour"\n',
    )

    lenient = validate.check_tl_directory(tl, "french", sources={"Other"})
    assert lenient.ok
    assert "OLD_NOT_IN_SOURCES" in _codes(lenient)

    strict = validate.check_tl_directory(
        tl, "french", sources={"Other"}, strict_sources=True
    )
    assert not strict.ok
    assert "OLD_NOT_IN_SOURCES" in _codes(strict)


def test_directory_language_must_match_block_language(tmp_path: pathlib.Path) -> None:
    tl = tmp_path / "tl"
    _write(
        tl / "French_AI" / "strings.rpy",
        'translate French strings:\n\n    old "Settings"\n    new "Paramètres"\n',
    )

    report = validate.check_language_consistency(tl)
    assert not report.ok
    assert "WRONG_LANGUAGE" in _codes(report)


def test_pt3_scenario_is_detected(tmp_path: pathlib.Path) -> None:
    """renpy_generator writes tl/French; apk_patcher forces French_AI."""
    root = tmp_path / "apk"
    _write(
        root / "assets" / "x-game" / "x-tl" / "x-French" / "x-script.rpy",
        'translate French strings:\n\n    old "Hello"\n    new "Bonjour"\n',
    )
    _write(
        root / "assets" / "x-game" / "x-tl" / "x-French_AI" / "x-language.rpy",
        'define config.language = "French_AI"\n',
    )

    report = validate.check_language_configuration(root)
    assert not report.ok
    assert "CONFIG_LANGUAGE_WITHOUT_TL" in _codes(report)


def test_matching_configuration_is_accepted(tmp_path: pathlib.Path) -> None:
    root = tmp_path / "project"
    _write(
        root / "game" / "tl" / "french" / "script.rpy",
        'translate french strings:\n\n    old "Hello"\n    new "Bonjour"\n',
    )
    _write(
        root / "game" / "tl" / "french" / "zz_language_force.rpy",
        'define config.language = "french"\n',
    )

    report = validate.check_language_configuration(root)
    assert report.ok, report.to_dict()


def test_default_language_none_is_not_an_error(tmp_path: pathlib.Path) -> None:
    root = tmp_path / "project"
    _write(
        root / "game" / "tl" / "french" / "script.rpy",
        'translate french strings:\n\n    old "Hello"\n    new "Bonjour"\n',
    )
    _write(root / "game" / "options.rpy", "define config.language = None\n")

    report = validate.check_language_configuration(root)
    assert report.ok, report.to_dict()
    assert "CONFIG_LANGUAGE_WITHOUT_TL" not in _codes(report)


def test_translate_none_blocks_are_not_a_selectable_language(tmp_path: pathlib.Path) -> None:
    root = tmp_path / "project"
    _write(
        root / "game" / "tl" / "french" / "script.rpy",
        'translate french strings:\n\n    old "Hello"\n    new "Bonjour"\n',
    )
    _write(
        root / "game" / "tl" / "None" / "common.rpy",
        'translate None strings:\n\n    old "Hello"\n    new "Hello"\n',
    )
    _write(root / "game" / "options.rpy", 'define config.language = "spanish"\n')

    report = validate.check_language_configuration(root)
    assert not report.ok
    assert "CONFIG_LANGUAGE_WITHOUT_TL" in _codes(report)
    assert "['french']" in report.errors[0].message
