"""Provider-neutral translation input formats.

The pipeline must not depend on OpenAI, Anthropic, DeepSeek, Qwen or any other
provider's response schema.  Agents normalize their output to a small neutral
shape; these tests lock that contract.
"""

from __future__ import annotations

import json
import pathlib

from renpy_pipeline import cli, generate, scan, validate


def test_normalize_plain_map() -> None:
    assert cli.normalize_translations({"a": "Bonjour", "b": "Salut"}) == {
        "a": "Bonjour",
        "b": "Salut",
    }


def test_normalize_list_with_aliases() -> None:
    payload = [
        {"id": "a", "translation": "Bonjour"},
        {"unit_id": "b", "text": "Salut"},
        {"key": "c", "target": "Au revoir"},
        {"id": "d", "output": "Bonsoir"},
        {"id": "e", "translation": {"text": "Nested"}},
        {"id": "f"},
        "ignored",
    ]
    assert cli.normalize_translations(payload) == {
        "a": "Bonjour",
        "b": "Salut",
        "c": "Au revoir",
        "d": "Bonsoir",
        "e": "Nested",
        "f": "",
    }


def test_normalize_wrapper() -> None:
    assert cli.normalize_translations(
        {"translations": [{"id": "a", "translation": "Bonjour"}]}
    ) == {"a": "Bonjour"}
    assert cli.normalize_translations({"results": {"a": "Bonjour"}}) == {
        "a": "Bonjour"
    }


def test_validate_accepts_neutral_aliases() -> None:
    report = validate.validate_pairs(
        [
            {"unit_id": "a", "original": "Hello [x]", "text": "Bonjour [x]"},
            {"key": "b", "source": "Bye", "target": "Salut"},
            {"id": "c", "source": "Hi", "output": "Salut"},
        ]
    )
    assert report.ok, report.to_dict()
    assert report.checked == 3


def test_generate_accepts_source_keyed_translations(
    sample_game: pathlib.Path, tmp_path: pathlib.Path
) -> None:
    units = scan.scan_tree(sample_game).units
    translations = {unit.source: "FR " + unit.source for unit in units}

    stats = generate.write_strings_tree(
        units, translations, "french", str(tmp_path)
    )

    assert stats.entries == len({unit.source for unit in units})
    assert stats.problems == []
    assert (tmp_path / "tl" / "french" / "script.rpy").is_file()


def test_cli_generate_accepts_list_with_text_key(
    sample_game: pathlib.Path, tmp_path: pathlib.Path
) -> None:
    units_json = tmp_path / "units.json"
    assert cli.main(["scan", str(sample_game), "--json", str(units_json)]) == 0
    payload = json.loads(units_json.read_text(encoding="utf-8"))

    translations = tmp_path / "translations.json"
    translations.write_text(
        json.dumps(
            [
                {"id": unit["id"], "text": "FR " + unit["source"]}
                for unit in payload["units"]
            ],
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    project = tmp_path / "project"
    code = cli.main(
        [
            "generate",
            "--units",
            str(units_json),
            "--translations",
            str(translations),
            "--language",
            "french",
            "--out",
            str(project),
        ]
    )

    assert code == 0
    assert (project / "tl" / "french" / "script.rpy").is_file()
