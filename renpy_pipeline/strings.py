"""Ren'Py string-literal handling.

The unescaping rules mirror ``renpy/lexer.py`` (``Lexer.string``) so that the
text we extract is exactly the value the engine uses as the key of a string
translation.  This matters: Ren'Py collapses runs of spaces/newlines *before*
expanding escapes, therefore ``"a  b"`` and ``"a b"`` are the same key.

Reference (Ren'Py 8.5.3): ``renpy/lexer.py`` lines 976-1031.
"""

from __future__ import annotations

import ast
import re

# Same escape grammar as the engine: \uXXXX, or \ followed by one character.
_ESCAPE_RE = re.compile(r"\\(u([0-9a-fA-F]{1,4})|.)", re.S)
_WHITESPACE_RE = re.compile(r"[ \n]+")

# A single-line Ren'Py string literal (optionally a raw string).
# Ren'Py accepts double quotes, single quotes and backticks (lexer.py:986-992).
LITERAL_RE = re.compile(
    r"r?(?:"
    r'"(?:[^"\\\n]|\\.)*"'
    r"|'(?:[^'\\\n]|\\.)*'"
    r'|`(?:[^`\\\n]|\\.)*`'
    r")"
)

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


def dequote(body: str) -> str:
    """Expand Ren'Py escapes without touching whitespace."""
    return _ESCAPE_RE.sub(_dequote, body)


def unescape(body: str, *, raw: bool = False) -> str:
    """Return the logical value of a literal body (without its quotes)."""
    if raw:
        return body
    body = _WHITESPACE_RE.sub(" ", body)
    return dequote(body)


def monologue_parts(
    body: str,
    delimiter: str = "\n\n",
    *,
    raw: bool = False,
) -> list[str]:
    """Split a triple-quoted body exactly like ``Lexer.triple_string``.

    ``delimiter`` is ``"\\n\\n"`` (default), ``"\\n"`` after
    ``rpy monologue single``, or ``""`` after ``rpy monologue none``.  A raw
    triple-quoted string is returned as a single, untouched string by the
    engine, so it is returned as a one-item list here.
    """
    if raw:
        return [body]

    body = re.sub(r" *\n *", "\n", body)
    chunks = body.split(delimiter) if delimiter else [body]

    parts: list[str] = []
    for chunk in chunks:
        chunk = chunk.strip()
        if not chunk:
            continue
        if delimiter:
            chunk = re.sub(r"[ \n]+", " ", chunk)
        else:
            chunk = re.sub(r" +", " ", chunk)
        parts.append(dequote(chunk))
    return parts


def reformat_p(text: str) -> str:
    '''Mirror ``renpy.minstore._p`` for multi-line ``_p("""...""")`` values.

    Lines are stripped and joined with single spaces.  A blank line separates
    paragraphs with ``\\n\\n``; a line ending in a ``{p}`` tag breaks the line
    without adding a blank one.  The engine applies this before looking up the
    string translation, so the extracted key must be the reformatted value.
    '''
    lines = [line.strip() for line in text.split("\n")]

    if lines and not lines[0]:
        lines.pop(0)
    if lines and not lines[-1]:
        lines.pop()

    out = ""
    paragraph: list[str] = []

    for line in lines:
        if not line:
            out += " ".join(paragraph) + "\n\n"
            paragraph = []
        elif re.search(r"\{p[^}]*\}$", line):
            paragraph.append(line)
            out += " ".join(paragraph)
            paragraph = []
        else:
            paragraph.append(line)

    out += " ".join(paragraph)
    return out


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
    quote = body[0]
    if body[-1] != quote:
        raise LiteralError(f"mismatched quote in literal: {literal!r}")
    return unescape(body[1:-1], raw=raw)


def parse_python_literal(literal: str) -> str:
    """Parse a triple-quoted *Python* string used in a ``_p``/``_`` call.

    Ren'Py's Python expressions follow Python literal rules (no whitespace
    collapsing, ``\\t`` is a tab, ...), unlike ``Lexer.string``.  Only string
    literals are accepted; ``ast.literal_eval`` never executes code.
    """
    try:
        value = ast.literal_eval(literal.strip())
    except (SyntaxError, ValueError) as exc:
        raise LiteralError(f"not a Python string literal: {literal!r}") from exc

    if not isinstance(value, str):
        raise LiteralError(f"not a Python string literal: {literal!r}")
    if "\x00" in value:
        raise LiteralError("NUL character cannot be written in a Ren'Py string")
    return value


def is_raw_literal(literal: str) -> bool:
    return literal.strip().startswith(RAW_PREFIX)


def looks_like_literal(fragment: str) -> bool:
    return LITERAL_RE.fullmatch(fragment.strip()) is not None
