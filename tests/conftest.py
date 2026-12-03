from __future__ import annotations

import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

FIXTURES = pathlib.Path(__file__).resolve().parent / "fixtures"


@pytest.fixture(scope="session")
def fixtures() -> pathlib.Path:
    return FIXTURES


@pytest.fixture(scope="session")
def sample_game(fixtures: pathlib.Path) -> pathlib.Path:
    return fixtures / "sample_game"


@pytest.fixture(scope="session")
def tl_skeleton(fixtures: pathlib.Path) -> pathlib.Path:
    return fixtures / "tl_skeleton"


@pytest.fixture(scope="session")
def apk_xgame(fixtures: pathlib.Path) -> pathlib.Path:
    return fixtures / "apk_xgame"
