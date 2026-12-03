"""Extraction of translatable units from decompiled Ren'Py scripts.

Supported sources:

* say statements, with or without a speaker: ``e "Hello"`` / ``"Hello"``
* menu choices: ``"Say hello":``
* ``translate <lang> strings:`` ``old``/``new`` pairs (when scanning tl files)
* strings wrapped in ``_()`` (including inside ``python:`` blocks)

The scanner is line based on purpose: Ren'Py say/menu strings cannot span
physical lines (a newline must be written ``\\n``), so a line scanner is exact
for those constructs and much easier to audit than a full parser.
"""

from __future__ import annotations

import os
import re
from dataclasses import asdict, dataclass, field

from . import strings

KIND_SAY = "say"
KIND_MENU = "menu"
KIND_STRING = "string"
KIND_PYTHON = "python_string"

_PY_OPEN_RE = re.compile(
    r"^(?:init(?:\s+-?\d+)?\s+)?python"
    r"(?:\s+(?:hide|early|in\s+[A-Za-z_][\w.]*))?\s*:\s*$"
)
_TRANSLATE_RE = re.compile(r"^translate\s+(\S+)\s+(\S+)\s*:\s*$")
_OLD_NEW_RE = re.compile(r'^(old|new)\s+("(?:[^"\\\n]|\\.)*")\s*$')
_MENU_RE = re.compile(r'^("(?:[^"\\\n]|\\.)*")\s*(?:if\s+.+)?\s*:\s*$')
_SAY_WHO_RE = re.compile(
    r'^([A-Za-z_][\w.]*(?:\s+(?:@|[A-Za-z_][\w.]*))*)\s+'
    r'("(?:[^"\\\n]|\\.)*")\s*(.*)$'
)
_SAY_BARE_RE = re.compile(r'^("(?:[^"\\\n]|\\.)*")\s*(.*)$')
_CALL_RE = re.compile(r'_\s*\(\s*("(?:[^"\\\n]|\\.)*")\s*\)')

# Statements that take a string literal but are *not* dialogue.
NON_DIALOGUE_KEYWORDS = {
    "add",
    "at",
    "bar",
    "button",
    "call",
    "camera",
    "contains",
    "default",
    "define",
    "effect",
    "elif",
    "else",
    "for",
    "frame",
    "grid",
    "hide",
    "hotspot",
    "hbox",
    "if",
    "image",
    "imagebutton",
    "imagemap",
    "init",
    "input",
    "jump",
    "key",
    "label",
    "layer",
    "menu",
    "movie",
    "music",
    "new",
    "null",
    "old",
    "on",
    "pass",
    "pause",
    "play",
    "python",
    "queue",
    "return",
    "scene",
    "screen",
    "show",
    "showif",
    "sound",
    "stop",
    "style",
    "testcase",
    "text",
    "textbutton",
    "timer",
    "transform",
    "translate",
    "use",
    "viewport",
    "voice",
    "while",
    "window",
    "with",
}


@dataclass
class Unit:
    id: str
    kind: str
    file: str
    line: int
    source: str
    literal: str
    speaker: str | None = None
    identifier: str | None = None
    language: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Unit":
        return cls(**data)


@dataclass
class ScanResult:
    units: list[Unit] = field(default_factory=list)
    files: int = 0
    skipped_files: int = 0
    problems: list[str] = field(default_factory=list)

    @property
    def count(self) -> int:
        return len(self.units)

    def counts_by_kind(self) -> dict[str, int]:
        result: dict[str, int] = {}
        for unit in self.units:
            result[unit.kind] = result.get(unit.kind, 0) + 1
        return dict(sorted(result.items()))


def strip_comment(line: str) -> str:
    """Remove a trailing ``#`` comment, ignoring ``#`` inside string literals."""
    in_string = False
    escaped = False
    for index, char in enumerate(line):
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
        else:
            if char == '"':
                in_string = True
            elif char == "#":
                return line[:index]
    return line


def _valid_tail(tail: str) -> bool:
    """Accept the optional clauses of a say statement.

    Ren'Py allows ``with <transition>``, ``id <name>``, ``nointeract`` and a
    trailing argument list, in any order (``parser.py`` ``finish_say``).  We
    only need to reject a second string literal or a block opener.
    """
    tail = tail.strip()
    if not tail:
        return True
    if '"' in tail or tail.endswith(":"):
        return False
    return True


def _is_tl_component(name: str) -> bool:
    return name == "tl" or name.startswith(("x-tl", "tl_", "tl-"))


class _Emitter:
    def __init__(self, relpath: str) -> None:
        self.relpath = relpath
        self.units: list[Unit] = []
        self._used_ids: dict[str, int] = {}

    def add(
        self,
        *,
        kind: str,
        line: int,
        literal: str,
        source: str,
        speaker: str | None = None,
        identifier: str | None = None,
        language: str | None = None,
    ) -> None:
        base = f"{self.relpath}:{line}"
        seen = self._used_ids.get(base, 0) + 1
        self._used_ids[base] = seen
        unit_id = base if seen == 1 else f"{base}#{seen}"
        self.units.append(
            Unit(
                id=unit_id,
                kind=kind,
                file=self.relpath,
                line=line,
                source=source,
                literal=literal,
                speaker=speaker,
                identifier=identifier,
                language=language,
            )
        )


def scan_text(text: str, relpath: str = "<memory>") -> ScanResult:
    result = ScanResult()
    emitter = _Emitter(relpath)

    python_stack: list[int] = []
    translate_stack: list[dict] = []

    for lineno, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.rstrip("\r\n")
        if not line.strip():
            continue
        stripped_full = line.lstrip()
        if stripped_full.startswith("#"):
            continue

        indent = len(line) - len(stripped_full)

        while python_stack and indent <= python_stack[-1]:
            python_stack.pop()
        while translate_stack and indent <= translate_stack[-1]["indent"]:
            translate_stack.pop()

        stripped = strip_comment(stripped_full).strip()
        if not stripped:
            continue

        # --- inside a python block -------------------------------------
        if python_stack:
            _scan_python_calls(emitter, stripped, lineno, result)
            continue

        # --- python block opener / one-line python ----------------------
        if _PY_OPEN_RE.match(stripped):
            python_stack.append(indent)
            continue
        if stripped.startswith("$"):
            _scan_python_calls(emitter, stripped, lineno, result)
            continue

        # --- translate blocks -------------------------------------------
        translate_match = _TRANSLATE_RE.match(stripped)
        if translate_match:
            language, identifier = translate_match.groups()
            translate_stack.append(
                {
                    "indent": indent,
                    "language": language,
                    "identifier": identifier,
                    "strings": identifier == "strings",
                }
            )
            continue

        if translate_stack:
            current = translate_stack[-1]
            if current["strings"]:
                old_new = _OLD_NEW_RE.match(stripped)
                if old_new and old_new.group(1) == "old":
                    literal = old_new.group(2)
                    if not strings.is_raw_literal(literal):
                        emitter.add(
                            kind=KIND_STRING,
                            line=lineno,
                            literal=literal,
                            source=strings.parse_literal(literal),
                            identifier=current["identifier"],
                            language=current["language"],
                        )
            continue

        # --- menu choices ------------------------------------------------
        menu_match = _MENU_RE.match(stripped)
        if menu_match:
            literal = menu_match.group(1)
            if not strings.is_raw_literal(literal):
                emitter.add(
                    kind=KIND_MENU,
                    line=lineno,
                    literal=literal,
                    source=strings.parse_literal(literal),
                )
            continue

        # --- say statements ----------------------------------------------
        say_match = _SAY_WHO_RE.match(stripped)
        if say_match:
            candidate_speaker, literal, tail = say_match.groups()
            if (
                candidate_speaker.split()[0] not in NON_DIALOGUE_KEYWORDS
                and _valid_tail(tail)
                and not strings.is_raw_literal(literal)
            ):
                identifier = None
                id_match = re.search(r"\bid\s+([A-Za-z_][\w.]*)", tail)
                if id_match:
                    identifier = id_match.group(1)
                emitter.add(
                    kind=KIND_SAY,
                    line=lineno,
                    literal=literal,
                    source=strings.parse_literal(literal),
                    speaker=candidate_speaker,
                    identifier=identifier,
                )
        else:
            bare_match = _SAY_BARE_RE.match(stripped)
            if bare_match:
                literal, tail = bare_match.groups()
                if _valid_tail(tail) and not strings.is_raw_literal(literal):
                    emitter.add(
                        kind=KIND_SAY,
                        line=lineno,
                        literal=literal,
                        source=strings.parse_literal(literal),
                    )

        # --- _("...") anywhere on a statement line ------------------------
        _scan_python_calls(emitter, stripped, lineno, result)

    result.units = emitter.units
    return result


def _scan_python_calls(
    emitter: _Emitter, text: str, lineno: int, result: ScanResult
) -> None:
    for match in _CALL_RE.finditer(text):
        literal = match.group(1)
        if strings.is_raw_literal(literal):
            continue
        emitter.add(
            kind=KIND_PYTHON,
            line=lineno,
            literal=literal,
            source=strings.parse_literal(literal),
        )


def scan_file(path: str | os.PathLike[str], root: str | os.PathLike[str] | None = None) -> ScanResult:
    path = os.fspath(path)
    root = os.fspath(root) if root is not None else os.path.dirname(path)
    relpath = os.path.relpath(path, root).replace("\\", "/")
    with open(path, "r", encoding="utf-8-sig", errors="replace") as handle:
        text = handle.read()
    try:
        return scan_text(text, relpath)
    except Exception as exc:  # pragma: no cover - defensive
        return ScanResult(problems=[f"{relpath}: {exc}"])


def scan_tree(root: str | os.PathLike[str], *, include_tl: bool = False) -> ScanResult:
    root = os.fspath(root)
    combined = ScanResult()

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(
            name
            for name in dirnames
            if name not in {".git", "__pycache__", "saves"}
            and (include_tl or not _is_tl_component(name))
        )
        for filename in sorted(filenames):
            if not filename.endswith(".rpy"):
                continue
            path = os.path.join(dirpath, filename)
            file_result = scan_file(path, root)
            combined.units.extend(file_result.units)
            combined.problems.extend(file_result.problems)
            if file_result.problems:
                combined.skipped_files += 1
            else:
                combined.files += 1

    combined.units.sort(key=lambda unit: (unit.file, unit.line, unit.id))
    return combined
