from __future__ import annotations

import pathlib

import pytest

from renpy_pipeline import xprefix


def test_strip_and_add_relpath() -> None:
    assert xprefix.strip_relpath("x-girls/x-gwen.rpy") == "girls/gwen.rpy"
    assert xprefix.add_relpath("girls/gwen.rpy") == "x-girls/x-gwen.rpy"
    assert xprefix.add_relpath("x-tl/x-french/x-script.rpy") == "x-tl/x-french/x-script.rpy"
    assert xprefix.strip_relpath(xprefix.add_relpath("a/b/c.rpy")) == "a/b/c.rpy"


def test_find_xgame_root(apk_xgame: pathlib.Path) -> None:
    assert xprefix.find_xgame_root(apk_xgame) == str(
        (apk_xgame / "assets" / "x-game").resolve()
    )


def test_prepare_project_strips_each_component(
    apk_xgame: pathlib.Path, tmp_path: pathlib.Path
) -> None:
    destination = tmp_path / "project"
    stats = xprefix.prepare_project(apk_xgame, destination)

    assert stats.files_copied == 2
    assert stats.components_without_prefix == 0
    assert (destination / "game" / "script.rpy").is_file()
    assert (destination / "game" / "girls" / "gwen.rpy").is_file()

    # The source tree is never modified.
    assert (apk_xgame / "assets" / "x-game" / "x-girls" / "x-gwen.rpy").is_file()


def test_prepare_project_refuses_non_empty_destination(
    apk_xgame: pathlib.Path, tmp_path: pathlib.Path
) -> None:
    destination = tmp_path / "project"
    (destination / "game").mkdir(parents=True)
    (destination / "game" / "existing.rpy").write_text("label start:\n", encoding="utf-8")

    with pytest.raises(FileExistsError):
        xprefix.prepare_project(apk_xgame, destination)

    stats = xprefix.prepare_project(apk_xgame, destination, force=True)
    assert stats.files_copied == 2
