r'''Extraction of translatable units from decompiled Ren'Py scripts.

Supported sources:

* say statements, with or without a speaker: ``e "Hello"`` / ``"Hello"``
* menu choices: ``"Say hello":``
* ``translate <lang> strings:`` ``old``/``new`` pairs (when scanning tl files)
* strings wrapped in ``_()`` (including inside ``python:`` blocks)
* literal strings in screen language (``text``, ``textbutton``, ``label``)
* triple-quoted monologue say statements (``e """..."""``), split into
  paragraphs exactly like the engine

The scanner is line based for ordinary statements: Ren'Py say/menu strings
cannot span physical lines (a newline must be written ``\n``), so a line
scanner is exact for those constructs.  Triple-quoted strings are the one
multi-line construct and get a dedicated pre-pass.
'''

from __future__ import annotations

import os
import re
from dataclasses import asdict, dataclass, field

from . import strings

KIND_SAY = "say"
KIND_MENU = "menu"
KIND_STRING = "string"
KIND_PYTHON = "python_string"
KIND_SCREEN = "screen_string"
KIND_MONOLOGUE = "monologue"

# One Ren'Py string literal, with any of the three accepted delimiters.
_STRING = (
    r"r?(?:"
    r'"(?:[^"\\\n]|\\.)*"'
    r"|'(?:[^'\\\n]|\\.)*'"
    r"|`(?:[^`\\\n]|\\.)*`"
    r")"
)

_PY_OPEN_RE = re.compile(
    r"^(?:init(?:\s+-?\d+)?\s+)?python"
    r"(?:\s+(?:hide|early|in\s+[A-Za-z_][\w.]*))?\s*:\s*$"
)
_TRANSLATE_RE = re.compile(r"^translate\s+(\S+)\s+(\S+)\s*:\s*$")
_OLD_NEW_RE = re.compile(rf"^(old|new)\s+({_STRING})\s*$")
_MENU_RE = re.compile(rf"^({_STRING})\s*(?:if\s+.+)?\s*:\s*$")
_SAY_WHO_RE = re.compile(
    rf"^([A-Za-z_][\w.]*(?:\s+(?:@|[A-Za-z_][\w.]*))*)\s+"
    rf"({_STRING})\s*(.*)$"
)
_SAY_BARE_RE = re.compile(rf"^({_STRING})\s*(.*)$")
_CALL_RE = re.compile(rf"_\s*\(\s*({_STRING})\s*\)")
_SCREEN_OPEN_RE = re.compile(
    r"^(?:init(?:\s+-?\d+)?\s+)?screen\s+"
    r"[A-Za-z_]\w*\s*(?:\(.*\))?\s*:\s*$"
)
_SCREEN_RE = re.compile(rf"^(text|textbutton|label)\s+({_STRING})(.*)$")
_SUBSTITUTE_FALSE_RE = re.compile(r"\bsubstitute\s*\(?\s*False\b")
_RPY_MONOLOGUE_RE = re.compile(r"^rpy\s+monologue\s+(none|single|double)\s*$")
_TRIPLE_DELIMITERS = ('"""', "'''", "```")
_MONOLOGUE_DELIMITERS = {"none": "", "single": "\n", "double": "\n\n"}
# A triple-quoted string passed to one of Ren'Py's translation functions.
_P_TRIPLE_CALL_RE = re.compile(r"(?<![\w.])(?:_p|__|___|_)\s*\(\s*$")
_LETTER_RE = re.compile(r"[^\W\d_]", re.UNICODE)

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
    quote = None
    escaped = False
    for index, char in enumerate(line):
        if quote is not None:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
        else:
            if char in "\"'`":
                quote = char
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
    if any(quote in tail for quote in "\"'`") or tail.endswith(":"):
        return False
    return True


def _static_screen_expression(tail: str) -> bool:
    """Reject screen text built from a literal plus an operator.

    ``text "Hello"`` and ``text "Hello" size 20`` are static; ``text "Hello" +
    name`` is a runtime expression whose full value (not the literal alone) is
    the translation key, so extracting the literal would be wrong.
    """
    rest = tail.lstrip()
    if not rest:
        return True
    return rest[0] not in "+-*/%.([{"


def _strip_protected(text: str) -> str:
    """Remove balanced tags/interpolations, including nested ``[...]``."""
    out: list[str] = []
    index = 0
    length = len(text)

    while index < length:
        if text.startswith(("{{", "[[", "%%"), index):
            out.append(" ")
            index += 2
            continue

        char = text[index]
        if char in "{[":
            closing = "}" if char == "{" else "]"
            depth = 1
            cursor = index + 1
            while cursor < length and depth:
                if text[cursor] == char:
                    depth += 1
                elif text[cursor] == closing:
                    depth -= 1
                cursor += 1
            if depth == 0:
                out.append(" ")
                index = cursor
                continue

        out.append(char)
        index += 1

    return "".join(out)


def _has_translatable_prose(text: str) -> bool:
    """Return true when a screen string contains more than interpolation noise.

    ``text "[config.name!t]"`` and ``text "<"`` are valid Ren'Py displayables
    but translating them is meaningless and risks breaking UI lookups.  We
    require at least two letters after removing tags, interpolations and
    doubled escapes, and reject formatting residues such as ``(px)``.
    """
    prose = _strip_protected(text)
    letters = _LETTER_RE.findall(prose)
    if len(letters) < 2:
        return False

    residue = prose.strip()
    if (
        residue.startswith("(")
        and residue.endswith(")")
        and len(letters) <= 3
        and not any(char.isupper() for char in letters)
    ):
        return False

    return True


def _first_triple(
    line: str, start: int = 0
) -> tuple[int, str, bool] | None:
    """Find the first triple-quoted string start at or after ``start``.

    Returns ``(start, delimiter, raw)``.  Single-quoted strings and comments
    are skipped so a ``\"\"\"`` inside ``"..."`` or after ``#`` is not treated as
    a monologue.
    """
    index = start
    length = len(line)
    quote: str | None = None
    escaped = False

    while index < length:
        char = line[index]

        if quote is not None:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                quote = None
            index += 1
            continue

        if char == "#":
            return None

        if char in "\"'`":
            for delimiter in _TRIPLE_DELIMITERS:
                if line.startswith(delimiter, index):
                    return index, delimiter, False
            quote = char
            index += 1
            continue

        if (
            char == "r"
            and index + 1 < length
            and (index == 0 or not (line[index - 1].isalnum() or line[index - 1] in "_."))
        ):
            for delimiter in _TRIPLE_DELIMITERS:
                if line.startswith(delimiter, index + 1):
                    return index, delimiter, True

        index += 1

    return None


def _find_triple_end(
    text: str, content_start: int, delimiter: str
) -> tuple[int, int] | None:
    """Return ``(content_end, after_closing_delimiter)`` for a triple string."""
    index = content_start
    length = len(text)
    while index < length:
        if text[index] == "\\":
            index += 2
            continue
        if text.startswith(delimiter, index):
            return index, index + len(delimiter)
        index += 1
    return None


def _mask_spans(text: str, spans: list[tuple[int, int]]) -> str:
    """Blank out spans while preserving line numbers and indentation."""
    if not spans:
        return text

    parts: list[str] = []
    last = 0
    for start, end in sorted(spans):
        if start < last:
            continue
        parts.append(text[last:start])
        parts.append(re.sub(r"[^\n]", " ", text[start:end]))
        last = end
    parts.append(text[last:])
    return "".join(parts)


def _extract_triple_strings(
    text: str,
    emitter: "_Emitter",
    result: ScanResult,
    relpath: str,
) -> str:
    """Extract monologue/``_p`` triple strings and blank every triple span.

    Triple-quoted strings are the only multi-line construct in Ren'Py scripts.
    They are common as Python docstrings, so they are also blanked inside
    ``python:`` blocks to keep the line scanner from mistaking docstring prose
    for dialogue.  A triple string inside a ``translate`` block is a
    translation value, never a source unit.
    """
    lines = text.splitlines(keepends=True)
    if not lines:
        return text

    offsets: list[int] = []
    position = 0
    for line in lines:
        offsets.append(position)
        position += len(line)

    spans: list[tuple[int, int]] = []
    python_indent: int | None = None
    translate_indent: int | None = None
    screen_indent: int | None = None
    monologue_delimiter = "\n\n"
    index = 0
    column = 0

    while index < len(lines):
        raw_line = lines[index]
        line = raw_line.rstrip("\r\n")
        stripped_full = line.lstrip()
        indent = len(line) - len(stripped_full)

        if column == 0:
            if not stripped_full.strip() or stripped_full.startswith("#"):
                index += 1
                continue

            if python_indent is not None and indent <= python_indent:
                python_indent = None
            if translate_indent is not None and indent <= translate_indent:
                translate_indent = None
            if screen_indent is not None and indent <= screen_indent:
                screen_indent = None

            stripped = strip_comment(stripped_full).strip()

            if python_indent is None:
                if _PY_OPEN_RE.match(stripped):
                    python_indent = indent
                    index += 1
                    column = 0
                    continue
                if _TRANSLATE_RE.match(stripped):
                    translate_indent = indent
                    index += 1
                    column = 0
                    continue
                if _SCREEN_OPEN_RE.match(stripped):
                    screen_indent = indent
                    index += 1
                    column = 0
                    continue

                directive = _RPY_MONOLOGUE_RE.match(stripped)
                if directive:
                    monologue_delimiter = _MONOLOGUE_DELIMITERS[directive.group(1)]
                    index += 1
                    column = 0
                    continue
        else:
            stripped = stripped_full.strip()

        triple = _first_triple(line, column)
        if triple is None:
            index += 1
            column = 0
            continue

        start, delimiter, raw = triple
        absolute_start = offsets[index] + start
        content_start = absolute_start + (1 if raw else 0) + len(delimiter)
        found = _find_triple_end(text, content_start, delimiter)

        if found is None:
            result.problems.append(
                f"{relpath}:{index + 1}: unclosed triple-quoted string"
            )
            spans.append((absolute_start, len(text)))
            break

        content_end, after = found
        body = text[content_start:content_end]
        prefix = line[:start]

        # A triple-quoted string passed to _(), __(), ___() or _p() is a
        # Python string, not a Ren'Py monologue.  Extract its runtime value;
        # inside a translate block it is a translation, not a source string.
        call = _P_TRIPLE_CALL_RE.search(prefix)
        if call is not None and translate_indent is None:
            literal_text = text[absolute_start:after]
            try:
                value = strings.parse_python_literal(literal_text)
            except strings.LiteralError as exc:
                result.problems.append(f"{relpath}:{index + 1}: {exc}")
            else:
                if call.group(0).startswith("_p"):
                    value = strings.reformat_p(value)
                if value:
                    emitter.add(
                        kind=KIND_PYTHON,
                        line=index + 1,
                        literal=strings.render_literal(value),
                        source=value,
                    )
        elif (
            python_indent is None
            and translate_indent is None
            and screen_indent is not None
        ):
            # ``text """..."""`` is a Python expression in screen language.
            screen_prefix = re.match(
                r"^[ \t]*(?:text|textbutton|label)\s+$", prefix
            )
            if screen_prefix:
                literal_text = text[absolute_start:after]
                try:
                    value = strings.parse_python_literal(literal_text)
                except strings.LiteralError as exc:
                    result.problems.append(f"{relpath}:{index + 1}: {exc}")
                else:
                    newline = text.find("\n", after)
                    if newline == -1:
                        newline = len(text)
                    tail = text[after:newline]
                    if (
                        not _SUBSTITUTE_FALSE_RE.search(tail)
                        and _has_translatable_prose(value)
                    ):
                        emitter.add(
                            kind=KIND_SCREEN,
                            line=index + 1,
                            literal=strings.render_literal(value),
                            source=value,
                        )
        elif (
            python_indent is None
            and translate_indent is None
            and screen_indent is None
        ):
            say_prefix = re.match(
                r"^[ \t]*(?:(?P<who>[A-Za-z_][\w.]*"
                r"(?:\s+(?:@|[A-Za-z_][\w.]*))*)\s+)?$",
                prefix,
            )
            is_say = False
            speaker: str | None = None
            if say_prefix:
                who = say_prefix.group("who")
                if not who or who.split()[0] not in NON_DIALOGUE_KEYWORDS:
                    is_say = True
                    speaker = who

            if is_say and not raw:
                newline = text.find("\n", after)
                if newline == -1:
                    newline = len(text)
                tail = text[after:newline]
                id_match = re.search(r"\bid\s+([A-Za-z_][\w.]*)", tail)
                identifier = id_match.group(1) if id_match else None

                for part in strings.monologue_parts(body, monologue_delimiter):
                    if part == "{clear}":
                        continue
                    emitter.add(
                        kind=KIND_MONOLOGUE,
                        line=index + 1,
                        literal=strings.render_literal(part),
                        source=part,
                        speaker=speaker,
                        identifier=identifier,
                    )

        spans.append((absolute_start, after))
        new_line = text.count("\n", 0, after)
        new_column = after - offsets[new_line] if new_line < len(offsets) else 0
        if new_line >= len(lines):
            index = len(lines)
            column = 0
        else:
            # Avoid an infinite loop if no progress was made.
            if new_line == index and new_column <= column:
                index += 1
                column = 0
            else:
                index = new_line
                column = new_column

    return _mask_spans(text, spans)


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

    # Triple-quoted strings are multi-line: extract them first, then blank
    # them so the line scanner never sees their content as script.
    masked_text = _extract_triple_strings(text, emitter, result, relpath)

    python_stack: list[int] = []
    translate_stack: list[dict] = []
    screen_stack: list[int] = []

    for lineno, raw_line in enumerate(masked_text.splitlines(), start=1):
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
        while screen_stack and indent <= screen_stack[-1]:
            screen_stack.pop()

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

        # --- screen definitions and literal screen text ------------------
        if _SCREEN_OPEN_RE.match(stripped):
            screen_stack.append(indent)
            continue

        if screen_stack:
            screen_match = _SCREEN_RE.match(stripped)
            if screen_match:
                _, literal, tail = screen_match.groups()
                if (
                    not _SUBSTITUTE_FALSE_RE.search(tail)
                    and _static_screen_expression(tail)
                    and not strings.is_raw_literal(literal)
                ):
                    source = strings.parse_literal(literal)
                    if _has_translatable_prose(source):
                        emitter.add(
                            kind=KIND_SCREEN,
                            line=lineno,
                            literal=literal,
                            source=source,
                        )
                _scan_python_calls(emitter, tail, lineno, result)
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
            _scan_python_calls(emitter, tail, lineno, result)
            continue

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
            _scan_python_calls(emitter, tail, lineno, result)
            continue

        # --- _("...") anywhere else on a statement line -------------------
        _scan_python_calls(emitter, stripped, lineno, result)

    # Stable sort: the triple pre-pass emits monologue units before the line
    # scanner, so sort by line only and let emission order break ties.  This
    # keeps multi-paragraph monologues in source order even past 9 paragraphs.
    result.units = sorted(emitter.units, key=lambda unit: unit.line)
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

    combined.units.sort(key=lambda unit: (unit.file, unit.line))
    return combined
