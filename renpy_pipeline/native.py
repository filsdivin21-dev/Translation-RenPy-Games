"""Read and fill the translation skeletons produced by ``renpy translate``.

``renpy translate <project> <language>`` writes ``game/tl/<language>/*.rpy``
files containing stable identifiers, a commented copy of the source line, and
an empty literal to fill::

    # game/script.rpy:12
    translate french start_abc123:

        # e "Hello there"
        e ""

This module never invents identifiers: it only fills the literals that the
engine generated.  A translation unit may contain several statements (Ren'Py
groups consecutive lines); every statement is tracked separately while the
block identifier is preserved untouched.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field

from . import scan, strings

_HEADER_RE = re.compile(r"^translate\s+(\S+)\s+(\S+)\s*:\s*$")
_OLD_RE = re.compile(r'^old\s+("(?:[^"\\\n]|\\.)*")\s*$')
_NEW_RE = re.compile(r'^new\s+("(?:[^"\\\n]|\\.)*")\s*$')

KIND_UNIT = "unit"
KIND_STRING = "string"
KIND_OTHER = "other"

# ``old``/``new`` are not statements: inside a non-strings block they are the
# signature of the PT3 ``auto_N`` bug, so they must stay visible to validation.
_NON_DIALOGUE = scan.NON_DIALOGUE_KEYWORDS - {"old", "new"}


@dataclass
class NativeUnit:
    file: str
    line: int
    language: str
    identifier: str
    kind: str
    source: str | None
    speaker: str | None
    translation: str | None
    literal_line: int
    literal_span: tuple[int, int]
    block_line: int = 0
    statement_index: int = 0
    single_statement: bool = True

    @property
    def key(self) -> str:
        """Preferred lookup key: the source string, else the identifier."""
        if self.kind == KIND_STRING:
            return self.source or ""
        if self.source is not None:
            return self.source
        if self.single_statement:
            return self.identifier
        return f"{self.identifier}#{self.statement_index}"

    @property
    def is_pending(self) -> bool:
        return not (self.translation or "").strip()


@dataclass
class NativeFile:
    path: str
    language: str
    units: list[NativeUnit] = field(default_factory=list)
    languages: set[str] = field(default_factory=set)
    problems: list[str] = field(default_factory=list)


@dataclass
class ApplyStats:
    applied: int = 0
    already_filled: int = 0
    pending: int = 0
    unknown_keys: list[str] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)


def find_literals(line: str) -> list[tuple[int, int]]:
    """Return (start, end) offsets of quoted literals, quotes included."""
    spans: list[tuple[int, int]] = []
    in_string = False
    escaped = False
    start = -1

    for index, char in enumerate(line):
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                spans.append((start, index + 1))
                in_string = False
        elif char == '"':
            in_string = True
            start = index

    return spans


def _speaker_and_source(comment: str) -> tuple[str | None, str | None]:
    text = comment.lstrip()
    if text.startswith("#"):
        text = text[1:].strip()
    spans = find_literals(text)
    if not spans:
        return None, None
    start, end = spans[0]
    speaker = text[:start].strip() or None
    literal = text[start:end]
    try:
        source = strings.parse_literal(literal)
    except strings.LiteralError:
        return speaker, None
    return speaker, source


def parse_file(path: str | os.PathLike[str]) -> NativeFile:
    path = os.fspath(path)
    with open(path, "r", encoding="utf-8-sig", errors="replace") as handle:
        lines = handle.read().splitlines()

    result = NativeFile(path=path, language="")

    block: dict | None = None
    statements: list[dict] = []
    last_comment: str | None = None
    pending_old: NativeUnit | None = None

    def flush() -> None:
        nonlocal statements
        if block is None or not statements:
            return
        single = len(statements) == 1
        for index, statement in enumerate(statements):
            result.units.append(
                NativeUnit(
                    file=path,
                    line=statement["line"],
                    language=block["language"],
                    identifier=block["identifier"],
                    kind=KIND_UNIT,
                    source=statement["source"],
                    speaker=statement["speaker"],
                    translation=statement["translation"],
                    literal_line=statement["literal_line"],
                    literal_span=statement["literal_span"],
                    block_line=block["line"],
                    statement_index=index,
                    single_statement=single,
                )
            )
        statements = []

    for index, line in enumerate(lines):
        stripped = line.strip()

        header = _HEADER_RE.match(line)
        if header:
            flush()
            language, identifier = header.groups()
            result.languages.add(language)
            if not result.language:
                result.language = language
            block = {
                "language": language,
                "identifier": identifier,
                "line": index + 1,
                "indent": len(line) - len(line.lstrip()),
                "kind": (
                    KIND_STRING
                    if identifier == "strings"
                    else KIND_OTHER
                    if identifier in {"python", "style"}
                    else KIND_UNIT
                ),
            }
            last_comment = None
            pending_old = None
            continue

        if block is None:
            continue

        indent = len(line) - len(line.lstrip())
        if stripped and indent <= block["indent"]:
            flush()
            block = None
            continue

        if not stripped:
            continue

        if stripped.startswith("#"):
            last_comment = stripped
            continue

        if block["kind"] == KIND_STRING:
            old_match = _OLD_RE.match(stripped)
            if old_match:
                spans = find_literals(line)
                start, end = spans[0]
                try:
                    source = strings.parse_literal(old_match.group(1))
                except strings.LiteralError:
                    result.problems.append(f"{path}:{index + 1}: invalid old literal")
                    pending_old = None
                    continue
                pending_old = NativeUnit(
                    file=path,
                    line=index + 1,
                    language=block["language"],
                    identifier="",
                    kind=KIND_STRING,
                    source=source,
                    speaker=None,
                    translation=None,
                    literal_line=index,
                    literal_span=(start, end),
                    block_line=block["line"],
                )
                continue

            new_match = _NEW_RE.match(stripped)
            if new_match and pending_old is not None:
                spans = find_literals(line)
                start, end = spans[0]
                try:
                    pending_old.translation = strings.parse_literal(new_match.group(1))
                except strings.LiteralError:
                    pending_old.translation = None
                pending_old.literal_line = index
                pending_old.literal_span = (start, end)
                result.units.append(pending_old)
                pending_old = None
            continue

        if block["kind"] == KIND_OTHER:
            continue

        # --- dialogue statement -------------------------------------------
        first_word = stripped.split(None, 1)[0]
        if first_word in _NON_DIALOGUE:
            last_comment = None
            continue

        spans = find_literals(line)
        if not spans:
            continue
        start, end = spans[0]
        try:
            translation = strings.parse_literal(line[start:end])
        except strings.LiteralError:
            result.problems.append(f"{path}:{index + 1}: invalid literal")
            continue

        speaker, source = _speaker_and_source(last_comment) if last_comment else (None, None)
        statements.append(
            {
                "line": index + 1,
                "literal_line": index,
                "literal_span": (start, end),
                "speaker": speaker,
                "source": source,
                "translation": translation,
            }
        )
        last_comment = None

    flush()

    if len(result.languages) > 1:
        result.problems.append(
            f"{path}: mixed languages in one file: {sorted(result.languages)}"
        )

    return result


def parse_directory(directory: str | os.PathLike[str]) -> tuple[list[NativeUnit], list[str]]:
    units: list[NativeUnit] = []
    problems: list[str] = []
    paths: list[str] = []
    for dirpath, dirnames, filenames in os.walk(os.fspath(directory)):
        dirnames[:] = sorted(name for name in dirnames if name not in {"__pycache__", "saves"})
        for filename in sorted(filenames):
            if filename.endswith(".rpy"):
                paths.append(os.path.join(dirpath, filename))

    for path in sorted(paths):
        parsed = parse_file(path)
        units.extend(parsed.units)
        problems.extend(parsed.problems)
    return units, problems


def _lookup(translations: dict[str, str], unit: NativeUnit) -> str | None:
    if unit.key in translations:
        return translations[unit.key]
    if unit.single_statement and unit.identifier in translations:
        return translations[unit.identifier]
    return None


def apply_translations(
    source_path: str | os.PathLike[str],
    translations: dict[str, str],
    *,
    out_path: str | os.PathLike[str],
    language: str | None = None,
) -> ApplyStats:
    """Write a copy of ``source_path`` with matching literals filled.

    ``translations`` maps a source string (or, for single-statement blocks, a
    unit identifier) to a logical translation.
    """
    source_path = os.fspath(source_path)
    out_path = os.fspath(out_path)
    parsed = parse_file(source_path)
    stats = ApplyStats()

    if language is not None and parsed.languages and parsed.languages != {language}:
        stats.problems.append(
            f"{source_path}: language mismatch {sorted(parsed.languages)} != {language!r}"
        )
        return stats

    with open(source_path, "r", encoding="utf-8-sig", errors="replace") as handle:
        lines = handle.read().splitlines()

    consumed: set[str] = set()

    for unit in parsed.units:
        translation = _lookup(translations, unit)
        if translation is None:
            stats.pending += 1
            continue

        consumed.add(unit.key)
        if unit.single_statement and unit.identifier in translations and unit.key not in translations:
            consumed.add(unit.identifier)

        if not (translation or "").strip():
            stats.pending += 1
            continue

        if not unit.is_pending:
            stats.already_filled += 1
            continue

        line = lines[unit.literal_line]
        start, end = unit.literal_span
        lines[unit.literal_line] = (
            line[:start] + strings.render_literal(translation) + line[end:]
        )
        stats.applied += 1

    used = set(translations) - consumed
    stats.unknown_keys = sorted(used)

    with open(out_path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write("\n".join(lines) + "\n")

    return stats
