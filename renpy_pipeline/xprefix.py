"""The ``x-`` path convention used by Ren'Py Android packages.

Inside ``assets/x-game/`` every path component is prefixed with ``x-`` (the
engine strips the prefix at runtime).  When reconstructing a project for the
desktop SDK, the prefix must be removed from *each component*; when writing
files back into an APK layout, it must be added to *each component*.

Reference: ``renpy/loader.py`` (``APK(prefix="assets/x-game/")`` and the
``x-`` stripping/adding code).
"""

from __future__ import annotations

import hashlib
import os
import shutil
from dataclasses import dataclass, field

SCRIPT_SUFFIXES = (".rpy",)


@dataclass
class PrepareStats:
    files_copied: int = 0
    bytes_copied: int = 0
    components_without_prefix: int = 0
    destination: str = ""
    files: list[str] = field(default_factory=list)


def strip_component(name: str) -> str:
    return name[2:] if name.startswith("x-") else name


def add_component(name: str) -> str:
    return name if name.startswith("x-") else "x-" + name


def strip_relpath(relpath: str) -> str:
    relpath = relpath.replace("\\", "/").lstrip("/")
    return "/".join(strip_component(part) for part in relpath.split("/"))


def add_relpath(relpath: str) -> str:
    relpath = relpath.replace("\\", "/").lstrip("/")
    return "/".join(add_component(part) for part in relpath.split("/"))


def find_xgame_root(path: str | os.PathLike[str]) -> str:
    """Return the ``assets/x-game`` directory for an extracted APK."""
    path = os.path.abspath(os.fspath(path))
    if os.path.basename(path) == "x-game":
        return path
    candidate = os.path.join(path, "assets", "x-game")
    if os.path.isdir(candidate):
        return candidate
    return path


def sha256_file(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def prepare_project(
    source: str | os.PathLike[str],
    out_dir: str | os.PathLike[str],
    *,
    force: bool = False,
    suffixes: tuple[str, ...] = SCRIPT_SUFFIXES,
) -> PrepareStats:
    """Copy scripts from an ``x-game`` tree into ``<out>/game`` (prefix removed).

    The source tree is only read.  The destination must not already contain a
    non-empty ``game`` directory unless ``force`` is set.
    """
    source_root = find_xgame_root(source)
    destination = os.path.abspath(os.path.join(os.fspath(out_dir), "game"))
    stats = PrepareStats(destination=destination)

    if os.path.abspath(source_root) == destination:
        raise ValueError("source and destination are the same directory")

    if os.path.isdir(destination) and os.listdir(destination) and not force:
        raise FileExistsError(
            f"destination already exists and is not empty: {destination} "
            "(use force=True to merge)"
        )

    for dirpath, dirnames, filenames in os.walk(source_root):
        dirnames.sort()
        for filename in sorted(filenames):
            if not filename.endswith(suffixes):
                continue

            absolute = os.path.join(dirpath, filename)
            relative = os.path.relpath(absolute, source_root).replace("\\", "/")
            for part in relative.split("/")[:-1]:
                if not part.startswith("x-"):
                    stats.components_without_prefix += 1

            target = os.path.join(destination, *strip_relpath(relative).split("/"))
            os.makedirs(os.path.dirname(target), exist_ok=True)
            shutil.copy2(absolute, target)

            stats.files_copied += 1
            stats.bytes_copied += os.path.getsize(absolute)
            stats.files.append(os.path.relpath(target, destination).replace("\\", "/"))

    return stats
