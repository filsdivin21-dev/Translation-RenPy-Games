"""Ren'Py string-literal handling.

The unescaping rules mirror ``renpy/lexer.py`` (``Lexer.string``) so that the
text we extract is exactly the value the engine uses as the key of a string
translation.  This matters: Ren'Py collapses runs of spaces/newlines *before*
expanding escapes, therefore ``"a  b"`` and ``"a b"`` are the same key.

Reference (Ren'Py 8.5.3): ``renpy/lexer.py`` lines 976-1031.
"""

from __future__ import annotations

import re

# Same escape grammar as the engine: \uXXXX, or \ followed by one character.
_ESCAPE_RE = re.compile(r"\\(u([0-9a-fA-F]{1,4})|.)", re.S)
_WHITESPACE_RE = re.compile(r"[ \n]+")

# A single-line Ren'Py string literal (optionally a raw string).
LITERAL_RE = re.compile(r'r?"(?:[^"\\\n]|\\.)*"')

RAW_PREFIX = "r"


class LiteralError(ValueError):
    """Raised when a fragment is not a valid single-line Ren'Py literal."""


def _dequote(match: re.Match[str]) -> str:
    """Mirror of the ``dequote`` helper in ``renpy/lexer.py``."""
    char = match.group(1)

    if char == "{":
        return "{{"
    if char == "[":
        return "[["
    if char == "%":
        return "%%"
    if char == "n":
        return "\n"
    if char[0] == "u" and match.group(2):
        return chr(int(match.group(2), 16))
    return char


def unescape(body: str, *, raw: bool = False) -> str:
    """Return the logical value of a literal body (without its quotes)."""
    if raw:
        return body
    body = _WHITESPACE_RE.sub(" ", body)
    return _ESCAPE_RE.sub(_dequote, body)


def escape(text: str) -> str:
    """Escape a logical string so it can be written between double quotes."""
    out: list[str] = []
    for char in text:
        if char == "\\":
            out.append("\\\\")
        elif char == '"':
            out.append('\\"')
        elif char == "\n":
            out.append("\\n")
        elif char == "\r":
            out.append("\\n")
        elif char == "\x00":
            raise LiteralError("NUL character cannot be written in a Ren'Py string")
        else:
            out.append(char)
    return "".join(out)


def render_literal(text: str) -> str:
    """Render a logical string as a quoted Ren'Py literal."""
    return '"' + escape(text) + '"'


def parse_literal(literal: str) -> str:
    """Parse a quoted Ren'Py literal and return its logical value."""
    literal = literal.strip()
    match = LITERAL_RE.fullmatch(literal)
    if match is None:
        raise LiteralError(f"not a single-line Ren'Py string literal: {literal!r}")

    raw = literal.startswith(RAW_PREFIX)
    body = literal[1:] if raw else literal
    return unescape(body[1:-1], raw=raw)


def is_raw_literal(literal: str) -> bool:
    return literal.strip().startswith(RAW_PREFIX)


def looks_like_literal(fragment: str) -> bool:
    return LITERAL_RE.fullmatch(fragment.strip()) is not None
