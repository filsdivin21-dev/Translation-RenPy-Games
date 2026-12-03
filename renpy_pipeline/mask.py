"""Masking of Ren'Py text tags, interpolations and escapes.

A translator (human or LLM) must never rewrite ``{b}``, ``{color=#fff}``,
``[player_name]``, ``{{``, ``[[`` or ``\\n``.  We replace every protected
fragment with an opaque marker (``[[R0]]``, ``[[R1]]`` ...), translate the
remaining prose, then restore the fragments.

The marker syntax is deliberately the one recommended by the comparative
report.  It is *never* written to a ``.rpy`` file: markers are restored and
the result is re-escaped before generation.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field

MARKER_RE = re.compile(r"\[\[R(\d+)\]\]")

TAG = "tag"
INTERP = "interp"
ESCAPE = "escape"
NEWLINE = "newline"
PERCENT = "percent"


@dataclass(frozen=True)
class Token:
    kind: str
    text: str

    def __str__(self) -> str:  # pragma: no cover - debug helper
        return f"{self.kind}:{self.text!r}"


@dataclass
class MaskedText:
    masked: str
    tokens: list[Token] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)


class MaskError(ValueError):
    """Raised when a masked text cannot be restored safely."""


def _scan(text: str) -> tuple[list[tuple[str, str]], list[str]]:
    """Split ``text`` into (kind, fragment) pairs.

    ``kind`` is ``"text"`` for prose and one of the protected kinds otherwise.
    """
    parts: list[tuple[str, str]] = []
    problems: list[str] = []
    buffer: list[str] = []

    def flush() -> None:
        if buffer:
            parts.append(("text", "".join(buffer)))
            buffer.clear()

    i = 0
    length = len(text)

    while i < length:
        char = text[i]
        nxt = text[i + 1] if i + 1 < length else ""

        if char == "{" and nxt == "{":
            flush()
            parts.append((ESCAPE, "{{"))
            i += 2
            continue

        if char == "[" and nxt == "[":
            flush()
            parts.append((ESCAPE, "[["))
            i += 2
            continue

        if char == "%" and nxt == "%":
            flush()
            parts.append((PERCENT, "%%"))
            i += 2
            continue

        if char in "{[":
            closing = "}" if char == "{" else "]"
            end = text.find(closing, i + 1)
            if end == -1:
                problems.append(f"unclosed {'tag' if char == '{' else 'interpolation'} at offset {i}")
                buffer.append(char)
                i += 1
                continue
            flush()
            kind = TAG if char == "{" else INTERP
            parts.append((kind, text[i : end + 1]))
            i = end + 1
            continue

        if char == "\n":
            flush()
            parts.append((NEWLINE, "\n"))
            i += 1
            continue

        buffer.append(char)
        i += 1

    flush()
    return parts, problems


def mask(text: str) -> MaskedText:
    """Replace every protected fragment with a numbered marker."""
    parts, problems = _scan(text)
    tokens: list[Token] = []
    out: list[str] = []

    for kind, fragment in parts:
        if kind == "text":
            out.append(fragment)
        else:
            index = len(tokens)
            tokens.append(Token(kind=kind, text=fragment))
            out.append(f"[[R{index}]]")

    return MaskedText(masked="".join(out), tokens=tokens, problems=problems)


def unmask(masked: str, tokens: list[Token]) -> str:
    """Restore protected fragments in a translated, masked string."""

    def replace(match: re.Match[str]) -> str:
        index = int(match.group(1))
        if index >= len(tokens):
            raise MaskError(f"unknown mask marker [[R{index}]]")
        return tokens[index].text

    return MARKER_RE.sub(replace, masked)


def find_markers(text: str) -> list[str]:
    return [m.group(0) for m in MARKER_RE.finditer(text)]


def token_counter(text: str) -> Counter[tuple[str, str]]:
    """Multiset of protected fragments, used by the validation gate."""
    parts, _ = _scan(text)
    return Counter((kind, fragment) for kind, fragment in parts if kind != "text")


def token_sequence(text: str) -> list[tuple[str, str]]:
    """Ordered list of protected fragments (strict mode)."""
    parts, _ = _scan(text)
    return [(kind, fragment) for kind, fragment in parts if kind != "text"]


def split_prose(text: str) -> list[str]:
    """Return only the prose fragments (used for heuristics)."""
    parts, _ = _scan(text)
    return [fragment for kind, fragment in parts if kind == "text"]
