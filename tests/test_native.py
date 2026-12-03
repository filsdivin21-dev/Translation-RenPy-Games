from __future__ import annotations

import pathlib

from renpy_pipeline import native


def test_parse_skeleton(tl_skeleton: pathlib.Path) -> None:
    path = tl_skeleton / "french" / "script.rpy"
    parsed = native.parse_file(path)

    assert parsed.languages == {"french"}
    assert parsed.problems == []
    assert len(parsed.units) == 4

    dialogue = [unit for unit in parsed.units if unit.kind == native.KIND_UNIT]
    strings = [unit for unit in parsed.units if unit.kind == native.KIND_STRING]

    assert [unit.identifier for unit in dialogue] == ["start_abc123", "start_def456"]
    assert dialogue[0].speaker == "e"
    assert dialogue[0].source == "Hello, [player_name]!"
    assert dialogue[1].speaker is None
    assert dialogue[1].source == "A narrator line."

    assert [unit.source for unit in strings] == ["Settings", "Quit"]
    assert all(unit.is_pending for unit in parsed.units)


def test_parse_file_skips_non_dialogue_statements_inside_blocks(
    tmp_path: pathlib.Path,
) -> None:
    path = tmp_path / "script.rpy"
    path.write_text(
        "translate french start_abc:\n"
        "\n"
        '    play music "theme.ogg"\n'
        '    # e "Hello"\n'
        '    e ""\n',
        encoding="utf-8",
    )

    parsed = native.parse_file(path)
    assert [unit.source for unit in parsed.units] == ["Hello"]
    assert parsed.units[0].translation == ""


def test_apply_translations_fills_only_requested_literals(
    tl_skeleton: pathlib.Path, tmp_path: pathlib.Path
) -> None:
    source = tl_skeleton / "french" / "script.rpy"
    destination = tmp_path / "script.rpy"

    stats = native.apply_translations(
        source,
        {
            "Hello, [player_name]!": "Bonjour, [player_name] !",
            "Settings": "Paramètres",
            "Quit": "Quitter",
        },
        out_path=destination,
        language="french",
    )

    assert stats.applied == 3
    assert stats.pending == 1
    assert stats.problems == []

    content = destination.read_text(encoding="utf-8")
    assert '    e "Bonjour, [player_name] !"' in content
    assert '    old "Settings"' in content
    assert '    new "Paramètres"' in content
    assert '    new "Quitter"' in content
    assert '    ""' in content  # start_def456 still pending

    reparsed = native.parse_file(destination)
    filled = [unit for unit in reparsed.units if not unit.is_pending]
    assert {unit.identifier or unit.source for unit in filled} == {
        "start_abc123",
        "Settings",
        "Quit",
    }


def test_apply_translations_rejects_language_mismatch(
    tl_skeleton: pathlib.Path, tmp_path: pathlib.Path
) -> None:
    stats = native.apply_translations(
        tl_skeleton / "french" / "script.rpy",
        {},
        out_path=tmp_path / "out.rpy",
        language="French_AI",
    )

    assert stats.problems
    assert "language mismatch" in stats.problems[0]


def test_apply_translations_reports_unknown_keys(
    tl_skeleton: pathlib.Path, tmp_path: pathlib.Path
) -> None:
    stats = native.apply_translations(
        tl_skeleton / "french" / "script.rpy",
        {"does_not_exist": "x"},
        out_path=tmp_path / "out.rpy",
    )

    assert stats.unknown_keys == ["does_not_exist"]
    assert stats.pending == 4


def test_parse_directory(tl_skeleton: pathlib.Path) -> None:
    units, problems = native.parse_directory(tl_skeleton / "french")
    assert problems == []
    assert len(units) == 4


def test_parse_directory_walks_subdirectories(tmp_path: pathlib.Path) -> None:
    tl = tmp_path / "tl" / "french"
    (tl / "girls").mkdir(parents=True)
    (tl / "girls" / "gwen.rpy").write_text(
        'translate french strings:\n\n    old "Hi"\n    new "Salut"\n',
        encoding="utf-8",
    )

    units, problems = native.parse_directory(tl)
    assert problems == []
    assert [unit.source for unit in units] == ["Hi"]


def test_apply_accepts_identifier_for_single_statement_block(
    tl_skeleton: pathlib.Path, tmp_path: pathlib.Path
) -> None:
    stats = native.apply_translations(
        tl_skeleton / "french" / "script.rpy",
        {"start_abc123": "Bonjour"},
        out_path=tmp_path / "out.rpy",
        language="french",
    )

    assert stats.applied == 1
    assert (tmp_path / "out.rpy").read_text(encoding="utf-8").count("Bonjour") == 1


def test_multi_statement_block_keeps_identifier_and_uses_source_keys(
    tmp_path: pathlib.Path,
) -> None:
    skeleton = tmp_path / "skeleton.rpy"
    skeleton.write_text(
        "translate french start_multi:\n"
        "\n"
        '    # e "One"\n'
        '    e ""\n'
        "\n"
        '    # e "Two"\n'
        '    e ""\n',
        encoding="utf-8",
    )

    parsed = native.parse_file(skeleton)
    assert len(parsed.units) == 2
    assert {unit.identifier for unit in parsed.units} == {"start_multi"}
    assert {unit.single_statement for unit in parsed.units} == {False}
    assert [unit.key for unit in parsed.units] == ["One", "Two"]

    out = tmp_path / "out.rpy"
    stats = native.apply_translations(
        skeleton, {"One": "Un", "Two": "Deux"}, out_path=out, language="french"
    )

    assert stats.applied == 2
    content = out.read_text(encoding="utf-8")
    assert content.count("translate french start_multi:") == 1
    assert '    e "Un"' in content
    assert '    e "Deux"' in content
