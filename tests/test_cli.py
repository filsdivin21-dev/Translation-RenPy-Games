from __future__ import annotations

import json
import pathlib

from renpy_pipeline import cli


def _scan(sample_game: pathlib.Path, tmp_path: pathlib.Path) -> tuple[pathlib.Path, dict]:
    units_json = tmp_path / "units.json"
    code = cli.main(["scan", str(sample_game), "--json", str(units_json)])
    assert code == 0
    return units_json, json.loads(units_json.read_text(encoding="utf-8"))


def _translations(units: list[dict], tmp_path: pathlib.Path) -> pathlib.Path:
    payload = {unit["id"]: "FR " + unit["source"] for unit in units}
    path = tmp_path / "translations.json"
    path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    return path


def test_scan_writes_json(sample_game: pathlib.Path, tmp_path: pathlib.Path) -> None:
    _, payload = _scan(sample_game, tmp_path)

    assert payload["counts"] == {"menu": 3, "python_string": 2, "say": 7}
    assert len(payload["units"]) == 12


def test_generate_pc_layout_end_to_end(sample_game: pathlib.Path, tmp_path: pathlib.Path) -> None:
    units_json, payload = _scan(sample_game, tmp_path)
    translations = _translations(payload["units"], tmp_path)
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
            "--layout",
            "pc",
            "--out",
            str(project),
        ]
    )

    assert code == 0
    generated = project / "tl" / "french" / "script.rpy"
    assert generated.is_file()
    content = generated.read_text(encoding="utf-8")
    assert "translate french strings:" in content
    assert 'old "Welcome to the sample game."' in content

    check = cli.main(["check", str(project / "tl" / "french"), "--language", "french"])
    assert check == 0


def test_check_catches_removed_token(sample_game: pathlib.Path, tmp_path: pathlib.Path) -> None:
    units_json, payload = _scan(sample_game, tmp_path)
    translations = _translations(payload["units"], tmp_path)
    project = tmp_path / "project"
    assert (
        cli.main(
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
        == 0
    )

    generated = project / "tl" / "french" / "script.rpy"
    content = generated.read_text(encoding="utf-8")
    generated.write_text(content.replace("{b}", "{i}", 1), encoding="utf-8")

    assert cli.main(["check", str(project / "tl" / "french"), "--language", "french"]) == 1


def test_generate_apk_layout(sample_game: pathlib.Path, tmp_path: pathlib.Path) -> None:
    units_json, payload = _scan(sample_game, tmp_path)
    translations = _translations(payload["units"], tmp_path)
    apk = tmp_path / "apk"

    code = cli.main(
        [
            "generate",
            "--units",
            str(units_json),
            "--translations",
            str(translations),
            "--language",
            "french",
            "--layout",
            "apk",
            "--out",
            str(apk),
            "--force-language",
        ]
    )

    assert code == 0
    assert (apk / "assets" / "x-game" / "x-tl" / "x-french" / "x-script.rpy").is_file()
    assert (apk / "assets" / "x-game" / "x-tl" / "x-french" / "x-zz_language_force.rpy").is_file()


def test_validate_command_exit_code(tmp_path: pathlib.Path) -> None:
    pairs = tmp_path / "pairs.json"
    pairs.write_text(
        json.dumps(
            [
                {"id": "ok", "source": "Hello [x]", "translation": "Bonjour [x]"},
                {"id": "bad", "source": "Hello [x]", "translation": "Bonjour"},
            ]
        ),
        encoding="utf-8",
    )

    assert cli.main(["validate", str(pairs)]) == 1


def test_native_parse_command(tl_skeleton: pathlib.Path, tmp_path: pathlib.Path) -> None:
    out = tmp_path / "native.json"
    code = cli.main(["native-parse", str(tl_skeleton / "french"), "--json", str(out)])

    assert code == 0
    payload = json.loads(out.read_text(encoding="utf-8"))
    assert len(payload) == 4
    assert all(item["pending"] for item in payload)


def test_check_missing_directory_fails(tmp_path: pathlib.Path) -> None:
    assert cli.main(["check", str(tmp_path / "nope"), "--language", "french"]) == 1


def test_generate_without_translations_fails(
    sample_game: pathlib.Path, tmp_path: pathlib.Path
) -> None:
    units_json, _ = _scan(sample_game, tmp_path)
    empty = tmp_path / "empty.json"
    empty.write_text("{}", encoding="utf-8")

    code = cli.main(
        [
            "generate",
            "--units",
            str(units_json),
            "--translations",
            str(empty),
            "--out",
            str(tmp_path / "project"),
        ]
    )
    assert code == 1
