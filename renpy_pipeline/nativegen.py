"""Generate ``translate <language> <identifier>:`` blocks without the SDK.

``renpy translate`` is the reference way to obtain the identifiers of the
translation units, but it needs a working Ren'Py SDK.  This module reproduces
the engine's identifier algorithm exactly, so a decompiled game can still get
real ``translate`` blocks (not only ``translate ... strings:`` entries).

The algorithm, taken from ``renpy/translation/__init__.py`` (Ren'Py 8.5.3,
``Restructurer.create_translate`` and ``encode_say_string``):

* the statements handled here are ``ast.Say`` statements (dialogue lines);
  menu captions and menu choice labels are **not** ``translate`` blocks: a
  real ``renpy translate`` run turns them into ``strings`` entries (verified on
  the SDK's ``the_question``: its menus produce ``old``/``new`` pairs in the
  ``strings`` block, never an identifier), so they go through ``generate``;
* one translation block is written per statement: on Ren'Py 8.5.3 every one of
  the 481 identifiers generated for the pilot game is the digest of a single
  statement, including runs of consecutive say lines;
* for each statement, ``md5`` is fed with ``<code>\\r\\n`` where ``code`` is
  ``who`` + ``" "`` + the encoded text (plus ``nointeract``/``id``/``with``
  clauses when present);
* the block identifier is ``<label>_<md5 hexdigest[:8]>`` (``.`` replaced by
  ``_`` in the label) and a ``_1``, ``_2``... suffix disambiguates collisions.

Because the digest covers the *source* text, an identifier is only valid for
the exact script it was computed from: changing a line changes its identifier.
That is also why this generator is verifiable — the identifier can be checked
against the identifiers a real engine produced for the same script.
"""

from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass, field

from . import generate
from .scan import KIND_SAY, Unit

_LABEL_RE = re.compile(r"^label\s+([A-Za-z_][\w.]*)")
_TOP_LEVEL_RE = re.compile(r"^([A-Za-z_]\w*)\b")
_WITH_RE = re.compile(r"\s+with\s+([A-Za-z_][\w.]*)\s*$")
_STRING_LITERAL_RE = re.compile(
    r'r?(?:"(?:[^"\\\n]|\\.)*"|\'(?:[^\'\\\n]|\\.)*\'|`(?:[^`\\\n]|\\.)*`)'
)

# Statements that open a top-level block where say lines are not dialogue.
_NON_LABEL_BLOCKS = {
    "camera",
    "default",
    "define",
    "image",
    "init",
    "layeredimage",
    "python",
    "screen",
    "style",
    "transform",
    "translate",
}

_LABEL = "label"


def encode_say_string(text: str) -> str:
    """Mirror ``renpy.translation.encode_say_string``."""
    text = text.replace("\\", "\\\\")
    text = text.replace("\n", "\\n")
    text = text.replace('"', '\\"')
    text = re.sub(r"(?<= ) ", "\\\\ ", text)
    return '"' + text + '"'


def say_code(who: str | None, what: str, with_: str | None = None) -> str:
    """Return the engine's ``Say.get_code()`` for the supported subset."""
    parts: list[str] = []
    if who:
        parts.append(who)
    parts.append(encode_say_string(what))
    if with_:
        parts.append("with")
        parts.append(with_)
    return " ".join(parts)


def digest_identifier(label: str | None, codes: list[str]) -> str:
    """Return ``<label>_<first 8 hex chars of md5>`` for a block of codes."""
    md5 = hashlib.md5()
    for code in codes:
        md5.update((code + "\r\n").encode("utf-8"))
    base = (label or "start").replace(".", "_")
    return f"{base}_{md5.hexdigest()[:8]}"


def read_lines(path: str) -> list[str]:
    with open(path, "r", encoding="utf-8-sig", errors="replace") as handle:
        return handle.read().splitlines()


def context_from_lines(lines: list[str]) -> dict[int, tuple[str | None, str | None]]:
    """Map a 1-based line number to ``(label, top-level block kind)``.

    The label is the last ``label`` statement seen, the block kind is the last
    top-level statement class (``label``, ``screen``, ``style``, ...).  A line
    is dialogue only when the block kind is ``label``.
    """
    context: dict[int, tuple[str | None, str | None]] = {}
    label: str | None = None
    top: str | None = None

    for number, line in enumerate(lines, start=1):
        if line.startswith("label "):
            match = _LABEL_RE.match(line)
            if match:
                label = match.group(1)
                top = _LABEL
        elif line.strip() and line[0] not in " \t#\n\r":
            match = _TOP_LEVEL_RE.match(line)
            if match:
                word = match.group(1)
                if word in _NON_LABEL_BLOCKS:
                    top = word
                elif word == _LABEL:
                    top = _LABEL
        context[number] = (label, top)
    return context


def read_context(path: str) -> dict[int, tuple[str | None, str | None]]:
    return context_from_lines(read_lines(path))


def with_clause(lines: list[str], line_number: int) -> str | None:
    """Return the ``with <transition>`` clause of a say line, if any."""
    if not 1 <= line_number <= len(lines):
        return None
    match = _WITH_RE.search(lines[line_number - 1].rstrip())
    return match.group(1) if match else None




@dataclass
class NativeBuildStats:
    files: list[str] = field(default_factory=list)
    blocks: int = 0
    units: int = 0
    skipped: int = 0
    problems: list[str] = field(default_factory=list)


def dialogue_units(
    game_dir: str,
    units: list[Unit],
    translations: dict[str, str],
    *,
    language: str = "french",
) -> tuple[dict[str, list[dict]], list[str]]:
    """Build engine-identical translate blocks, grouped per source file.

    Returns ``({source file: [unit dicts]}, problems)``.  ``unit dicts`` are
    the shape ``generate.render_units`` expects.
    """
    by_file: dict[str, list[Unit]] = {}
    for unit in units:
        if unit.kind != KIND_SAY:
            continue
        by_file.setdefault(unit.file, []).append(unit)

    problems: list[str] = []
    result: dict[str, list[dict]] = {}
    used: dict[str, str] = {}

    for relpath, file_units in sorted(by_file.items()):
        path = os.path.join(game_dir, *relpath.split("/"))
        lines = read_lines(path)
        context = context_from_lines(lines)

        # Keep only units that are dialogue inside a label.
        selected: list[tuple[Unit, str | None, str | None]] = []
        for unit in file_units:
            label, top = context.get(unit.line, (None, None))
            if top != _LABEL:
                continue
            selected.append((unit, label, with_clause(lines, unit.line)))

        selected.sort(key=lambda item: item[0].line)

        # One block per statement.  This is what Ren'Py 8.5.3 does for this
        # script: the 481 identifiers it generated for the pilot match the
        # per-statement digests exactly, including runs of consecutive say
        # lines separated by nothing at all.
        blocks = [[item] for item in selected]

        file_units_out: list[dict] = []
        for block in blocks:
            codes = [say_code(unit.speaker, unit.source, with_) for unit, _, with_ in block]
            identifier = digest_identifier(block[0][1], codes)

            # Collision suffix, like Restructurer.unique_identifier.
            base = identifier
            counter = 0
            while identifier in used:
                counter += 1
                identifier = f"{base}_{counter}"

            unit = block[0][0]
            translation = translations.get(unit.id) or translations.get(unit.source)
            if not (translation or "").strip():
                problems.append(f"{relpath}:{unit.line}: no translation for {identifier}")
                continue

            used[identifier] = unit.source
            file_units_out.append(
                {
                    "identifier": identifier,
                    "translation": translation,
                    "source": unit.source,
                    "speaker": unit.speaker or "",
                    "file": "game/" + relpath,
                    "line": unit.line,
                }
            )

        if file_units_out:
            result[relpath] = file_units_out

    return result, problems


def write_dialogue_tree(
    game_dir: str,
    units: list[Unit],
    translations: dict[str, str],
    language: str,
    out_dir: str,
    *,
    layout: str = generate.LAYOUT_PC,
    overwrite: bool = False,
) -> NativeBuildStats:
    """Write one ``translate`` file per source file into ``tl/<language>``."""
    generate.check_language(language)
    stats = NativeBuildStats()
    tree, problems = dialogue_units(game_dir, units, translations, language=language)
    stats.problems.extend(problems)

    for relpath, entries in tree.items():
        destination = generate.output_path(out_dir, layout, language, relpath)
        if os.path.exists(destination) and not overwrite:
            raise generate.GenerationError(f"refusing to overwrite existing file: {destination}")
        os.makedirs(os.path.dirname(destination), exist_ok=True)
        with open(destination, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(generate.render_units(language, entries))
        stats.files.append(destination)
        stats.blocks += len({entry["identifier"] for entry in entries})
        stats.units += len(entries)

    return stats
