"""Automatic source/translation validation gate.

Nothing may reach ``tl/`` without passing these checks: protected fragments
must be preserved (multiset, and optionally order), the translation must be a
valid Ren'Py literal, and generated files must use the expected language and
the identifiers produced by the engine.
"""

from __future__ import annotations

import os
import re
from collections import Counter
from dataclasses import asdict, dataclass, field

from . import mask, native, skip, strings

ERROR = "error"
WARNING = "warning"

_LANGUAGE_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")


@dataclass
class Issue:
    severity: str
    code: str
    message: str
    unit_id: str | None = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Report:
    issues: list[Issue] = field(default_factory=list)
    checked: int = 0

    @property
    def errors(self) -> list[Issue]:
        return [issue for issue in self.issues if issue.severity == ERROR]

    @property
    def warnings(self) -> list[Issue]:
        return [issue for issue in self.issues if issue.severity == WARNING]

    @property
    def ok(self) -> bool:
        return not self.errors

    def add(self, severity: str, code: str, message: str, unit_id: str | None = None) -> None:
        self.issues.append(Issue(severity=severity, code=code, message=message, unit_id=unit_id))

    def extend(self, other: "Report") -> None:
        self.issues.extend(other.issues)
        self.checked += other.checked

    def merge(self, other: "Report") -> None:
        """Copy issues without counting the same unit twice."""
        self.issues.extend(other.issues)

    def to_dict(self) -> dict:
        return {
            "ok": self.ok,
            "checked": self.checked,
            "errors": [issue.to_dict() for issue in self.errors],
            "warnings": [issue.to_dict() for issue in self.warnings],
        }


def valid_language_id(language: str) -> bool:
    return bool(_LANGUAGE_RE.fullmatch(language))


def _diff_tokens(source: str, translation: str) -> tuple[Counter, Counter]:
    source_tokens = mask.token_counter(source)
    translation_tokens = mask.token_counter(translation)
    missing = source_tokens - translation_tokens
    extra = translation_tokens - source_tokens
    return missing, extra


def validate_text(
    source: str,
    translation: str,
    *,
    unit_id: str | None = None,
    strict_order: bool = False,
    allow_identical: bool = True,
    max_ratio: float = 3.0,
) -> Report:
    """Validate one logical source/translation pair."""
    report = Report(checked=1)

    if not (translation or "").strip():
        report.add(ERROR, "EMPTY_TRANSLATION", "translation is empty", unit_id)
        return report

    if translation == source:
        report.add(
            WARNING if allow_identical else ERROR,
            "IDENTICAL",
            "translation is identical to the source",
            unit_id,
        )

    for label, text in (("source", source), ("translation", translation)):
        _, problems = mask._scan(text)
        for problem in problems:
            report.add(ERROR, "UNBALANCED", f"{label}: {problem}", unit_id)

    leftover = mask.find_markers(translation)
    if leftover:
        report.add(
            ERROR,
            "MASK_NOT_RESTORED",
            f"translation still contains mask markers: {leftover[:5]}",
            unit_id,
        )

    if "\x00" in translation:
        report.add(ERROR, "CONTROL_CHAR", "translation contains a NUL character", unit_id)

    for char in translation:
        code = ord(char)
        if char == "\x00":
            continue
        if (code < 0x20 and char not in "\n\t\r") or code == 0x7F:
            report.add(
                ERROR,
                "CONTROL_CHAR",
                f"translation contains control character U+{code:04X}",
                unit_id,
            )
            break

    missing, extra = _diff_tokens(source, translation)
    for (kind, fragment), count in sorted(missing.items()):
        report.add(
            ERROR,
            "TOKEN_MISSING",
            f"missing {kind} x{count}: {fragment!r}",
            unit_id,
        )
    for (kind, fragment), count in sorted(extra.items()):
        report.add(
            ERROR,
            "TOKEN_EXTRA",
            f"unexpected {kind} x{count}: {fragment!r}",
            unit_id,
        )

    source_sequence = mask.token_sequence(source)
    translation_sequence = mask.token_sequence(translation)
    if source_sequence != translation_sequence and not missing and not extra:
        # Reordering tags is often harmless ({b}...{/b} vs a swapped pair is
        # not), but it is never silently accepted: strict mode makes it fatal,
        # the default mode surfaces it as a warning.
        report.add(
            ERROR if strict_order else WARNING,
            "TOKEN_ORDER",
            "protected fragments were reordered",
            unit_id,
        )

    source_prose = "".join(mask.split_prose(source))
    translation_prose = "".join(mask.split_prose(translation))
    if any(char.isalpha() for char in source_prose) and not any(
        char.isalpha() for char in translation_prose
    ):
        report.add(
            WARNING,
            "NO_PROSE",
            "translation contains no prose (only tags, interpolations or punctuation)",
            unit_id,
        )

    if len(source) >= 10 and len(translation) > max(40.0, len(source) * max_ratio):
        report.add(
            WARNING,
            "LENGTH_RATIO",
            f"translation is {len(translation)} chars for a {len(source)} chars source",
            unit_id,
        )

    try:
        strings.parse_literal(strings.render_literal(translation))
    except strings.LiteralError as exc:  # pragma: no cover - defensive
        report.add(ERROR, "UNWRITABLE", str(exc), unit_id)

    return report


def validate_pairs(pairs: list[dict], *, strict_order: bool = False) -> Report:
    """Validate ``[{"id", "source", "translation"}, ...]`` entries.

    Duplicate ids are rejected: two different translations for the same unit
    cannot both reach the generated file, so one of them would silently win.
    """
    report = Report()
    seen: set[str] = set()

    for index, pair in enumerate(pairs):
        if not isinstance(pair, dict):
            report.checked += 1
            report.add(ERROR, "INVALID_PAIR", f"pair #{index + 1} is not an object")
            continue

        source = pair.get("source", pair.get("original", ""))
        translation = pair.get(
            "translation",
            pair.get("text", pair.get("target", pair.get("output", ""))),
        )
        unit_id = pair.get("id", pair.get("unit_id", pair.get("key")))
        if not isinstance(source, str) or not isinstance(translation, str):
            report.checked += 1
            report.add(
                ERROR,
                "INVALID_PAIR",
                f"pair #{index + 1}: source and translation must be strings",
                str(unit_id) if unit_id is not None else None,
            )
            continue

        key = str(unit_id) if unit_id is not None else None
        if key is not None:
            if key in seen:
                report.add(
                    ERROR,
                    "DUPLICATE_ID",
                    f"duplicate unit id {key!r}",
                    key,
                )
            seen.add(key)

        report.extend(
            validate_text(
                source,
                translation,
                unit_id=key,
                strict_order=strict_order,
            )
        )
    return report


def _iter_rpy(directory: str) -> list[tuple[str, str]]:
    """Return ``(relative path, absolute path)`` for every ``.rpy`` file."""
    found: list[tuple[str, str]] = []
    for dirpath, dirnames, filenames in os.walk(directory):
        dirnames[:] = sorted(name for name in dirnames if name not in {"__pycache__", "saves"})
        for filename in sorted(filenames):
            if not filename.endswith(".rpy"):
                continue
            path = os.path.join(dirpath, filename)
            relpath = os.path.relpath(path, directory).replace("\\", "/")
            found.append((relpath, path))
    return sorted(found)


def check_tl_directory(
    directory: str | os.PathLike[str],
    language: str,
    *,
    sources: dict[str, str] | None = None,
    strict_sources: bool = False,
) -> Report:
    """Static checks on a generated ``tl/<language>`` directory.

    ``sources`` optionally maps a source string to itself (or to a unit id) so
    that ``old`` keys can be checked against the scanned scripts.  Engine
    strings (from ``renpy/common``) legitimately do not appear in game scripts,
    so a missing ``old`` key is a warning unless ``strict_sources`` is set.
    """
    report = Report()
    directory = os.fspath(directory)

    if not os.path.isdir(directory):
        report.add(ERROR, "MISSING_TL", f"not a directory: {directory}")
        return report

    if not valid_language_id(language):
        report.add(ERROR, "INVALID_LANGUAGE", f"invalid language id: {language!r}")

    identifiers: dict[str, tuple[str, int, str]] = {}
    old_keys: dict[str, str] = {}

    for name, path in _iter_rpy(directory):
        parsed = native.parse_file(path)
        with open(path, "r", encoding="utf-8-sig", errors="replace") as _marker_handle:
            marker_text = _marker_handle.read()
        for marker in sorted(set(skip.find_markers(marker_text))):
            report.add(
                ERROR,
                "MARKER_IN_OUTPUT",
                f"{name}: TS marker {marker!r} must never appear in a generated file",
            )
        for problem in parsed.problems:
            report.add(ERROR, "PARSE", problem)

        for used in parsed.languages:
            if used != language:
                report.add(
                    ERROR,
                    "WRONG_LANGUAGE",
                    f"{name}: translate blocks use {used!r}, expected {language!r}",
                )

        for unit in parsed.units:
            report.checked += 1
            if unit.kind == native.KIND_UNIT:
                if not unit.identifier:
                    report.add(ERROR, "MISSING_IDENTIFIER", f"{name}:{unit.line}", unit.key)
                elif unit.identifier.startswith("auto_"):
                    report.add(
                        ERROR,
                        "FAKE_IDENTIFIER",
                        f"{name}:{unit.line}: 'auto_' identifiers never match a "
                        "source unit (old/new must live in a 'translate ... strings:' block)",
                        unit.identifier,
                    )
                elif unit.identifier in identifiers and identifiers[unit.identifier][:2] != (
                    name,
                    unit.block_line,
                ):
                    previous_file, previous_line, previous_text = identifiers[unit.identifier]
                    same_text = previous_text == (unit.translation or "")
                    report.add(
                        WARNING if same_text else ERROR,
                        "DUPLICATE_IDENTIFIER",
                        f"{name}:{unit.line}: identifier {unit.identifier!r} "
                        f"already used in {previous_file}:{previous_line}"
                        + (
                            " (identical text: harmless)"
                            if same_text
                            else " (different text: the last block wins)"
                        ),
                        unit.identifier,
                    )
                else:
                    identifiers[unit.identifier] = (
                        name,
                        unit.block_line,
                        unit.translation or "",
                    )

            if unit.is_pending:
                report.add(
                    ERROR,
                    "EMPTY_TRANSLATION",
                    f"{name}:{unit.line}: empty translation",
                    unit.key,
                )
                continue

            if unit.kind == native.KIND_STRING:
                key = unit.source or ""
                if key in old_keys and old_keys[key] != (unit.translation or ""):
                    report.add(
                        ERROR,
                        "CONFLICTING_OLD",
                        f"{name}:{unit.line}: same old string translated twice "
                        "with different values",
                        key,
                    )
                old_keys[key] = unit.translation or ""
                if sources is not None and key not in sources:
                    report.add(
                        ERROR if strict_sources else WARNING,
                        "OLD_NOT_IN_SOURCES",
                        f"{name}:{unit.line}: old string not found in scanned sources: {key!r}",
                        key,
                    )

            if unit.source is not None and unit.translation is not None:
                pair = validate_text(unit.source, unit.translation, unit_id=unit.key)
                report.merge(pair)

    return report


def check_language_consistency(tl_root: str | os.PathLike[str]) -> Report:
    """Check that every ``tl/<dir>`` uses the same language as its directory.

    This is the invariant that the ``French`` / ``French_AI`` audit is about:
    the engine keys translations by language name, so the directory name, the
    ``translate`` language and ``config.language`` must be identical.
    """
    report = Report()
    tl_root = os.fspath(tl_root)

    if not os.path.isdir(tl_root):
        report.add(ERROR, "MISSING_TL", f"not a directory: {tl_root}")
        return report

    for name in sorted(os.listdir(tl_root)):
        directory = os.path.join(tl_root, name)
        if not os.path.isdir(directory):
            continue
        language = name[2:] if name.startswith("x-") else name
        report.extend(check_tl_directory(directory, language))

    return report


_CONFIG_LANGUAGE_RE = re.compile(
    r"^\s*(?:define\s+)?config\.language\s*=\s*"
    r"(?:(?P<quote>['\"])(?P<value>[^'\"]*)(?P=quote)|(?P<none>None)\b)"
)


def find_config_language(root: str | os.PathLike[str]) -> list[dict]:
    """Find assignments to ``config.language`` in a project tree."""
    root = os.fspath(root)
    results: list[dict] = []

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(
            name for name in dirnames if name not in {".git", "__pycache__", "saves"}
        )
        for filename in sorted(filenames):
            if not filename.endswith(".rpy"):
                continue
            path = os.path.join(dirpath, filename)
            try:
                with open(path, "r", encoding="utf-8-sig", errors="replace") as handle:
                    for number, line in enumerate(handle, start=1):
                        if line.lstrip().startswith("#"):
                            continue
                        match = _CONFIG_LANGUAGE_RE.match(line)
                        if match:
                            results.append(
                                {
                                    "file": os.path.relpath(path, root).replace("\\", "/"),
                                    "line": number,
                                    "value": (
                                match.group("value")
                                if match.group("quote")
                                else "None"
                            ),
                                }
                            )
            except OSError:
                continue

    return results


def _find_tl_root(root: str) -> str | None:
    candidates = [
        os.path.join(root, "game", "tl"),
        os.path.join(root, "assets", "x-game", "x-tl"),
        os.path.join(root, "tl"),
    ]
    for candidate in candidates:
        if os.path.isdir(candidate):
            return candidate
    return None


def _translated_languages(tl_root: str) -> dict[str, str]:
    """Languages that actually have ``translate`` blocks (or compiled files).

    ``translate None`` blocks are the default-language overrides: Ren'Py
    excludes ``None`` from ``known_languages()`` and it is not a selectable
    language, so it is never reported as available here.
    """
    found: dict[str, str] = {}
    for name in sorted(os.listdir(tl_root)):
        directory = os.path.join(tl_root, name)
        if not os.path.isdir(directory):
            continue
        language = name[2:] if name.startswith("x-") else name
        scripts = [path for _, path in _iter_rpy(directory)]
        compiled = [
            os.path.join(dirpath, filename)
            for dirpath, dirnames, filenames in os.walk(directory)
            for filename in sorted(filenames)
            if filename.endswith(".rpyc")
        ]

        if scripts:
            for path in scripts:
                parsed = native.parse_file(path)
                for used in parsed.languages:
                    if used != "None":
                        found.setdefault(used, path)
        elif compiled:
            # Cannot inspect compiled scripts; trust the directory name.
            if language != "None":
                found.setdefault(language, os.path.join(directory, compiled[0]))

    return found


def check_language_configuration(root: str | os.PathLike[str]) -> Report:
    """Check ``config.language`` against the translations that actually exist.

    This catches the historical bug where a patch forces ``French_AI`` while
    the generated translations live in ``tl/French`` (or vice versa): the
    engine then finds no translation unit for the active language.
    """
    report = Report()
    root = os.fspath(root)

    tl_root = _find_tl_root(root)
    defines = find_config_language(root)

    if tl_root is None:
        report.add(ERROR, "MISSING_TL", f"no tl/ directory found under {root}")
        return report

    translated = _translated_languages(tl_root)
    available = sorted(translated)

    if not translated:
        report.add(ERROR, "MISSING_TL", f"no translation blocks found under {tl_root}")
        return report

    for define in defines:
        value = define["value"]
        if value and value != "None" and value not in translated:
            report.add(
                ERROR,
                "CONFIG_LANGUAGE_WITHOUT_TL",
                f'{define["file"]}:{define["line"]}: config.language = {value!r} '
                f"but no translate blocks exist for that language "
                f"(available: {available})",
            )

    if not defines:
        report.add(
            WARNING,
            "LANGUAGE_NOT_FORCED",
            "no config.language assignment found; the game may keep its own "
            f"language selector (available: {available})",
        )

    return report
