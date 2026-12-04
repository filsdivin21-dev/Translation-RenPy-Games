"""Optional engine-level test: lint generated files with a real Ren'Py SDK.

This test only runs when ``RENPY_SDK`` points to an unpacked SDK.  It is the
strongest check we can provide, because ``renpy lint`` parses the scripts with
the engine's own lexer and init system.

Example (PowerShell)::

    $env:RENPY_SDK = "C:\\path\\to\\renpy-8.5.3-sdk"
    python -m pytest tests/test_sdk_lint.py -v
"""

from __future__ import annotations

import os
import pathlib
import shutil
import subprocess

import pytest

from renpy_pipeline import generate, scan, validate

SDK = os.environ.get("RENPY_SDK")

pytestmark = pytest.mark.skipif(
    not SDK, reason="set RENPY_SDK to an unpacked Ren'Py SDK to run this test"
)


def _launcher(sdk: pathlib.Path) -> pathlib.Path | None:
    candidates = [
        sdk / "renpy.exe",
        sdk / "lib" / "py3-windows-x86_64" / "renpy.exe",
        sdk / "renpy.sh",
        sdk / "renpy.py",
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return None


def test_generated_files_pass_engine_lint(
    tmp_path: pathlib.Path, sample_game: pathlib.Path
) -> None:
    sdk = pathlib.Path(SDK)
    launcher = _launcher(sdk)
    assert launcher is not None, f"no Ren'Py launcher found in {sdk}"

    project = tmp_path / "project"
    shutil.copytree(sample_game, project)

    units = scan.scan_tree(project)
    translations = {unit.id: unit.source for unit in units.units}
    generate.write_strings_tree(units.units, translations, "french", str(project / "game"))

    result = subprocess.run(
        [str(launcher), str(project), "lint"],
        capture_output=True,
        text=True,
        timeout=600,
    )

    assert result.returncode == 0, f"STDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"


def test_comprehensive_constructs_pass_engine_lint(tmp_path: pathlib.Path) -> None:
    """Lint a project exercising screen text, monologue, _p and escapes."""
    sdk = pathlib.Path(SDK)
    launcher = _launcher(sdk)
    assert launcher is not None, f"no Ren'Py launcher found in {sdk}"

    project = tmp_path / "project"
    game = project / "game"
    game.mkdir(parents=True)
    (game / "script.rpy").write_text(
        'define e = Character("Eileen")\n'
        'default player_name = "Alex"\n'
        "\n"
        'define about_text = _p("""\n'
        "    This is about text.\n"
        "    On two lines.\n"
        '""")\n'
        "\n"
        'define wrapped_title = _("""Hello\n'
        'there""")\n'
        "\n"
        "screen test_screen():\n"
        "    vbox:\n"
        '        text "Hello [player_name]"\n'
        '        textbutton "Start" action Start()\n'
        '        label "Credits"\n'
        '        text "OK" substitute False\n'
        '        text _("Wrapped")\n'
        '        text "[config.name!t]"\n'
        '        text """A long about text\n'
        '        on two lines"""\n'
        "\n"
        "label start:\n"
        "\n"
        '    e """Hello there.\n'
        "\n"
        "    Second paragraph with [player_name] and {b}bold{/b}.\n"
        '    """\n'
        "\n"
        '    e "A literal brace: \\{ and bracket: \\[ and percent: \\%."\n'
        "\n"
        "    menu:\n"
        "\n"
        '        "What now?"\n'
        "\n"
        '        "Say hello":\n'
        '            e "Hello!"\n'
        "\n"
        '        "Leave":\n'
        "            return\n"
        "\n"
        "    return\n",
        encoding="utf-8",
    )

    units = scan.scan_tree(project)
    assert units.problems == []
    assert {unit.kind for unit in units.units} >= {
        scan.KIND_SAY,
        scan.KIND_MENU,
        scan.KIND_PYTHON,
        scan.KIND_SCREEN,
        scan.KIND_MONOLOGUE,
    }

    translations = {unit.id: "FR " + unit.source for unit in units.units}
    stats = generate.write_strings_tree(
        units.units, translations, "french", str(game)
    )
    assert stats.problems == []
    assert stats.skipped == 0

    report = validate.check_tl_directory(
        game / "tl" / "french", "french", sources={unit.source for unit in units.units}
    )
    assert report.ok, report.to_dict()

    result = subprocess.run(
        [str(launcher), str(project), "lint"],
        capture_output=True,
        text=True,
        timeout=600,
    )

    assert result.returncode == 0, f"STDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
