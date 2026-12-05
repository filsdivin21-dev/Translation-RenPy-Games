"""Translation Skip (TS): deliberately untranslated or human-reviewed text.

Some passages must not be translated blindly: an ambiguous term, a vulgar
expression, a double meaning, a pun that only works in the source language, or
a line whose translation needs a human decision.  A *Translation Skip rule*
names such a passage, says what to do with it, and why.  The decision is
configuration data, never an improvised choice of the translation model.

Three actions are supported, plus a resolution state:

``preserve``
    Keep the original text exactly.  When the rule matches a whole unit (the
    entire dialogue line, menu label or string), no translation is written at
    all and the engine displays the source text.  When it matches a fragment
    inside a longer unit, the fragment is kept verbatim in the translation and
    the rest of the sentence is translated.

``review``
    Flag the passage for a human.  The unit is held back (no translation is
    written) and the final gate fails until the rule is resolved, so a
    machine translation is never silently shipped as if it were validated.

``lock``
    Protect a term while translating the rest of the sentence.  The term must
    appear verbatim in the translation; losing it is a ``LOCK_VIOLATION``.

``resolved``
    Not an action but a state: a rule (or one of its occurrences) that was
    flagged before and is now handled.  Its hold and its constraints stop
    applying, and the unit is translated normally.

Markers (``TS-SKIP``, ``TS-REVIEW``, ``TS-LOCK``, ``TS-RESOLVED``) are for
reports, inventories and review interfaces only.  ``find_markers`` and
``check_output_tree`` make sure none of them ever reaches a ``.rpy`` file that
the player can see.

The module is provider-neutral: it works on the pipeline's ``{unit_id: text}``
map and knows nothing about any translation service.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from typing import Iterable

from .scan import Unit

ACTION_PRESERVE = "preserve"
ACTION_REVIEW = "review"
ACTION_LOCK = "lock"
ACTIONS = (ACTION_PRESERVE, ACTION_REVIEW, ACTION_LOCK)

STATUS_OPEN = "open"
STATUS_RESOLVED = "resolved"
STATUSES = (STATUS_OPEN, STATUS_RESOLVED)

MATCH_UNIT = "unit"
MATCH_WORD = "word"
MATCH_PHRASE = "phrase"
MATCH_REGEX = "regex"
MATCHES = (MATCH_UNIT, MATCH_WORD, MATCH_PHRASE, MATCH_REGEX)

_MATCH_ALIASES = {
    MATCH_UNIT: MATCH_UNIT,
    MATCH_WORD: MATCH_WORD,
    MATCH_PHRASE: MATCH_PHRASE,
    MATCH_REGEX: MATCH_REGEX,
    "exact": MATCH_UNIT,
    "whole": MATCH_UNIT,
    "text": MATCH_UNIT,
    "term": MATCH_WORD,
    "word": MATCH_WORD,
    "expression": MATCH_PHRASE,
    "segment": MATCH_PHRASE,
    "literal": MATCH_PHRASE,
    "substring": MATCH_PHRASE,
    "phrase": MATCH_PHRASE,
    "regex": MATCH_REGEX,
}

MARKER_PRESERVE = "TS-SKIP"
MARKER_REVIEW = "TS-REVIEW"
MARKER_LOCK = "TS-LOCK"
MARKER_RESOLVED = "TS-RESOLVED"
MARKER_CODES = (MARKER_PRESERVE, MARKER_REVIEW, MARKER_LOCK, MARKER_RESOLVED)

MARKER_ICONS = {
    ACTION_PRESERVE: "\u23ed\ufe0f",  # ⏭️
    ACTION_REVIEW: "\u26a0\ufe0f",  # ⚠️
    ACTION_LOCK: "\U0001f512",  # 🔒
    STATUS_RESOLVED: "\u2705",  # ✅
}

_MARKER_RE = re.compile(
    r"(?:\u23ed\ufe0f|\u26a0\ufe0f|\U0001f512|\u2705)?\s*"
    r"TS-(?:SKIP|REVIEW|LOCK|RESOLVED)\b"
)

# Unit status values used in decisions and inventories.
UNIT_TRANSLATED = "translated"
UNIT_PRESERVED = "preserved"
UNIT_REVIEW = "review"
UNIT_LOCKED = "locked"
UNIT_RESOLVED = "resolved"
UNIT_UNTRANSLATED = "untranslated"


class SkipConfigError(ValueError):
    """Raised when a ``translation_skip.json`` file is invalid."""


def marker_for(action: str, status: str = STATUS_OPEN) -> str:
    """Return the report marker for one rule occurrence."""
    if status == STATUS_RESOLVED:
        return f"{MARKER_ICONS[STATUS_RESOLVED]} {MARKER_RESOLVED}"
    if action not in MARKER_ICONS:
        raise SkipConfigError(f"unknown action: {action!r}")
    code = {
        ACTION_PRESERVE: MARKER_PRESERVE,
        ACTION_REVIEW: MARKER_REVIEW,
        ACTION_LOCK: MARKER_LOCK,
    }[action]
    return f"{MARKER_ICONS[action]} {code}"


def find_markers(text: str) -> list[str]:
    """Return every TS marker found in ``text`` (empty when clean)."""
    return _MARKER_RE.findall(text)


def _as_text(value, field_name: str) -> str:
    if value is None:
        return ""
    if not isinstance(value, str):
        raise SkipConfigError(f"{field_name} must be a string, got {type(value).__name__}")
    return value


def _default_match(source: str) -> str:
    """A single word is matched as a word, anything longer as a phrase."""
    return MATCH_PHRASE if re.search(r"\s", source) else MATCH_WORD


@dataclass
class SkipRule:
    """One configured rule (one entry of ``translation_skip.json``)."""

    source: str
    action: str
    reason: str = ""
    match: str = ""
    status: str = STATUS_OPEN
    rule_id: str = ""
    note: str = ""

    def __post_init__(self) -> None:
        self.source = _as_text(self.source, "rule.source")
        self.reason = _as_text(self.reason, "rule.reason")
        self.note = _as_text(self.note, "rule.note")
        if not self.source.strip():
            raise SkipConfigError("each rule needs a non-empty 'source'")
        if self.action not in ACTIONS:
            raise SkipConfigError(
                f"unknown action {self.action!r} (expected one of {list(ACTIONS)})"
            )
        if self.match:
            self.match = _MATCH_ALIASES.get(self.match.strip().lower(), None) or ""
            if not self.match:
                raise SkipConfigError(
                    f"unknown match {self.match!r} (expected one of {list(MATCHES)})"
                )
        else:
            self.match = _default_match(self.source)
        if self.status not in STATUSES:
            raise SkipConfigError(
                f"unknown status {self.status!r} (expected one of {list(STATUSES)})"
            )
        if self.match == MATCH_REGEX:
            try:
                re.compile(self.source)
            except re.error as exc:
                raise SkipConfigError(f"invalid regex rule {self.source!r}: {exc}") from exc

    def to_dict(self) -> dict:
        return {
            "id": self.rule_id,
            "source": self.source,
            "action": self.action,
            "match": self.match,
            "reason": self.reason,
            "status": self.status,
            "marker": marker_for(self.action, self.status),
        }


@dataclass
class SkipConfig:
    """A parsed ``translation_skip.json``."""

    language: str = ""
    game: str = ""
    rules: list[SkipRule] = field(default_factory=list)
    resolutions: list[dict] = field(default_factory=list)
    path: str | None = None

    def rule(self, rule_id: str) -> SkipRule | None:
        for rule in self.rules:
            if rule.rule_id == rule_id:
                return rule
        return None


def _resolution_ledger(resolutions: Iterable[dict]) -> dict[tuple[str, str | None], str]:
    """Map ``(rule id, unit id or None)`` to its latest resolution status."""
    ledger: dict[tuple[str, str | None], str] = {}
    for index, item in enumerate(resolutions, start=1):
        if not isinstance(item, dict):
            raise SkipConfigError(f"resolution #{index} is not an object")
        rule_id = _as_text(item.get("rule"), f"resolution #{index}.rule").strip()
        if not rule_id:
            raise SkipConfigError(f"resolution #{index} has no 'rule'")
        unit_id = item.get("unit")
        if unit_id is not None:
            unit_id = _as_text(unit_id, f"resolution #{index}.unit").strip() or None
        status = _as_text(item.get("status", STATUS_RESOLVED), f"resolution #{index}.status")
        status = status.strip().lower() or STATUS_RESOLVED
        if status not in STATUSES:
            raise SkipConfigError(
                f"resolution #{index}: unknown status {status!r} (expected one of {list(STATUSES)})"
            )
        ledger[(rule_id, unit_id)] = status
    return ledger


def parse_config(payload: dict, *, path: str | None = None) -> SkipConfig:
    """Validate a raw JSON payload and return a :class:`SkipConfig`."""
    if not isinstance(payload, dict):
        raise SkipConfigError("translation_skip.json must contain a JSON object")

    language = _as_text(payload.get("language"), "language").strip()
    game = _as_text(payload.get("game"), "game").strip()
    raw_rules = payload.get("rules", [])
    if not isinstance(raw_rules, list):
        raise SkipConfigError("'rules' must be a list")

    rules: list[SkipRule] = []
    used: set[str] = set()
    for index, raw in enumerate(raw_rules, start=1):
        if not isinstance(raw, dict):
            raise SkipConfigError(f"rule #{index} is not an object")
        rule_id = _as_text(raw.get("id"), f"rule #{index}.id").strip() or f"ts-{index}"
        if rule_id in used:
            raise SkipConfigError(f"duplicate rule id {rule_id!r}")
        used.add(rule_id)
        rules.append(
            SkipRule(
                rule_id=rule_id,
                source=raw.get("source", ""),
                action=str(raw.get("action", "")).strip().lower(),
                reason=raw.get("reason", ""),
                match=str(raw.get("match", "")).strip().lower(),
                status=str(raw.get("status", STATUS_OPEN)).strip().lower() or STATUS_OPEN,
                note=raw.get("note", ""),
            )
        )

    resolutions = payload.get("resolutions", [])
    if not isinstance(resolutions, list):
        raise SkipConfigError("'resolutions' must be a list")
    _resolution_ledger(resolutions)

    known = {rule.rule_id for rule in rules}
    for index, item in enumerate(resolutions, start=1):
        rule_id = str(item.get("rule", "")).strip()
        if rule_id not in known:
            raise SkipConfigError(
                f"resolution #{index} refers to unknown rule id {rule_id!r}"
            )

    return SkipConfig(
        language=language,
        game=game,
        rules=rules,
        resolutions=resolutions,
        path=path,
    )


def load_config(path: str | os.PathLike[str]) -> SkipConfig:
    """Read and validate a ``translation_skip.json`` file."""
    with open(path, "r", encoding="utf-8-sig") as handle:
        try:
            payload = json.load(handle)
        except json.JSONDecodeError as exc:
            raise SkipConfigError(f"{path}: invalid JSON: {exc}") from exc
    return parse_config(payload, path=os.fspath(path))


def rule_pattern(rule: SkipRule) -> re.Pattern[str]:
    """Compile the matcher of a rule.

    ``word`` requires word boundaries (``ass`` never matches ``class``),
    ``phrase`` matches any literal expression or segment, ``unit`` is exact
    equality and is handled by :func:`match_source` directly.
    """
    if rule.match == MATCH_REGEX:
        return re.compile(rule.source)
    if rule.match == MATCH_WORD:
        return re.compile(r"(?<!\w)" + re.escape(rule.source) + r"(?!\w)", re.IGNORECASE)
    return re.compile(re.escape(rule.source), re.IGNORECASE)


def match_source(rule: SkipRule, text: str) -> str | None:
    """Return the fragment of ``text`` matched by ``rule``, or ``None``.

    The returned fragment is always the *original* substring, so a
    case-insensitive match still preserves the source spelling exactly.
    """
    if rule.match == MATCH_UNIT:
        return text if text == rule.source else None
    match = rule_pattern(rule).search(text)
    return match.group(0) if match else None


@dataclass
class SkipMatch:
    """One rule occurrence on one unit."""

    rule_id: str
    action: str
    status: str
    fragment: str
    reason: str
    whole_unit: bool
    match: str

    @property
    def marker(self) -> str:
        return marker_for(self.action, self.status)

    @property
    def is_open(self) -> bool:
        return self.status == STATUS_OPEN

    def to_dict(self, unit: Unit) -> dict:
        return {
            "rule": self.rule_id,
            "action": self.action,
            "marker": self.marker,
            "status": self.status,
            "match": self.match,
            "fragment": self.fragment,
            "whole_unit": self.whole_unit,
            "reason": self.reason,
            "unit_id": unit.id,
            "file": unit.file,
            "line": unit.line,
            "kind": unit.kind,
            "source": unit.source,
        }


@dataclass
class UnitDecision:
    """What the pipeline must do with one unit."""

    unit: Unit
    matches: list[SkipMatch] = field(default_factory=list)
    status: str = UNIT_TRANSLATED
    lock_violations: list[str] = field(default_factory=list)

    @property
    def held(self) -> bool:
        """True when no translation may be written for this unit."""
        return self.status in (UNIT_PRESERVED, UNIT_REVIEW)

    @property
    def open_matches(self) -> list[SkipMatch]:
        return [match for match in self.matches if match.is_open]

    @property
    def reasons(self) -> list[str]:
        return [match.reason for match in self.open_matches if match.reason]

    def to_dict(self, translations: dict[str, str] | None = None) -> dict:
        translation = ""
        if translations:
            translation = translations.get(self.unit.id) or translations.get(self.unit.source) or ""
        return {
            "unit_id": self.unit.id,
            "file": self.unit.file,
            "line": self.unit.line,
            "kind": self.unit.kind,
            "source": self.unit.source,
            "status": self.status,
            "action": self.matches[0].action if self.matches else "",
            "reason": "; ".join(self.reasons),
            "markers": [match.marker for match in self.open_matches],
            "rules": [match.rule_id for match in self.matches],
            "translation_present": bool(translation.strip()),
            "translation": translation,
            "lock_violations": list(self.lock_violations),
        }


@dataclass
class SkipCounts:
    units: int = 0
    translated: int = 0
    preserved: int = 0
    review_pending: int = 0
    locked_terms: int = 0
    locked_units: int = 0
    resolved: int = 0
    untranslated: int = 0
    held: int = 0
    lock_violations: int = 0

    def to_dict(self) -> dict:
        return {
            "units": self.units,
            "translated": self.translated,
            "preserved": self.preserved,
            "review_pending": self.review_pending,
            "locked_terms": self.locked_terms,
            "locked_units": self.locked_units,
            "resolved": self.resolved,
            "untranslated": self.untranslated,
            "held": self.held,
            "lock_violations": self.lock_violations,
        }


@dataclass
class SkipResult:
    """The decisions plus the filtered translation map."""

    config: SkipConfig
    decisions: list[UnitDecision]
    translations: dict[str, str]
    problems: list[str] = field(default_factory=list)

    @property
    def counts(self) -> SkipCounts:
        return _count(self.decisions, self.problems)

    @property
    def review_pending(self) -> list[UnitDecision]:
        return [item for item in self.decisions if item.status == UNIT_REVIEW]

    @property
    def lock_violations(self) -> list[UnitDecision]:
        return [item for item in self.decisions if item.lock_violations]

    @property
    def blocked(self) -> bool:
        """Final gate: unresolved reviews and broken locks block validation."""
        return bool(self.review_pending or self.lock_violations or self.problems)

    def to_dict(self) -> dict:
        counts = self.counts
        matches = [
            match.to_dict(item.unit) for item in self.decisions for match in item.matches
        ]
        return {
            "schema": "renpy_pipeline.translation_skip.inventory/1",
            "game": self.config.game,
            "language": self.config.language,
            "config": self.config.path,
            "summary": counts.to_dict(),
            "gate": {
                "ok": not self.blocked,
                "blocking": [
                    {
                        "code": "REVIEW_PENDING",
                        "unit_id": item.unit.id,
                        "message": "human review required",
                    }
                    for item in self.review_pending
                ]
                + [
                    {
                        "code": "LOCK_VIOLATION",
                        "unit_id": item.unit.id,
                        "message": "; ".join(item.lock_violations),
                    }
                    for item in self.lock_violations
                ],
            },
            "units": [
                item.to_dict(self.translations) for item in self.decisions
            ],
            "matches": matches,
        }


def _effective_status(
    rule: SkipRule,
    unit_id: str,
    ledger: dict[tuple[str, str | None], str],
) -> str:
    """Unit-specific resolution wins, then a rule-wide resolution, then the rule."""
    return (
        ledger.get((rule.rule_id, unit_id))
        or ledger.get((rule.rule_id, None))
        or rule.status
    )


def analyze(
    units: Iterable[Unit],
    config: SkipConfig,
    *,
    language: str | None = None,
    translations: dict[str, str] | None = None,
) -> list[UnitDecision]:
    """Match every rule against every unit and decide what to do with it.

    Matching is done on the *logical* source text (escapes already resolved),
    which is also the text Ren'Py uses as a translation key, so a rule can
    contain ``\\n``, ``[name]`` or ``{b}`` and still match.
    """
    if config.language and language and config.language != language:
        raise SkipConfigError(
            f"config is for language {config.language!r}, not {language!r}"
        )
    ledger = _resolution_ledger(config.resolutions)
    decisions: list[UnitDecision] = []

    for unit in units:
        matches: list[SkipMatch] = []
        for rule in config.rules:
            fragment = match_source(rule, unit.source)
            if fragment is None:
                continue
            matches.append(
                SkipMatch(
                    rule_id=rule.rule_id,
                    action=rule.action,
                    status=_effective_status(rule, unit.id, ledger),
                    fragment=fragment,
                    reason=rule.reason or rule.note,
                    whole_unit=fragment == unit.source,
                    match=rule.match,
                )
            )

        decision = UnitDecision(unit=unit, matches=matches)
        open_reviews = [
            match for match in matches if match.is_open and match.action == ACTION_REVIEW
        ]
        open_preserves = [
            match for match in matches if match.is_open and match.action == ACTION_PRESERVE
        ]
        open_locks = [
            match for match in matches if match.is_open and match.action == ACTION_LOCK
        ]

        translation = ""
        if translations:
            translation = translations.get(unit.id) or translations.get(unit.source) or ""

        if open_reviews:
            decision.status = UNIT_REVIEW
        elif any(match.whole_unit for match in open_preserves):
            decision.status = UNIT_PRESERVED
        elif not translation.strip():
            decision.status = UNIT_UNTRANSLATED
        elif open_locks or open_preserves:
            decision.status = UNIT_LOCKED
        elif any(match.status == STATUS_RESOLVED for match in matches):
            decision.status = UNIT_RESOLVED
        else:
            decision.status = UNIT_TRANSLATED

        # A fragment that must stay byte-identical: locks, and preserve rules
        # that only cover part of the sentence.
        protected = open_locks + [match for match in open_preserves if not match.whole_unit]
        if translation.strip() and decision.status not in (UNIT_PRESERVED, UNIT_REVIEW):
            for match in protected:
                if match.fragment not in translation:
                    decision.lock_violations.append(
                        f"rule {match.rule_id} ({match.action}) requires the exact "
                        f"fragment {match.fragment!r}"
                    )

        decisions.append(decision)

    return decisions


def _count(
    decisions: list[UnitDecision], problems: list[str]
) -> SkipCounts:
    counts = SkipCounts(units=len(decisions))
    for decision in decisions:
        if decision.status == UNIT_TRANSLATED:
            counts.translated += 1
        elif decision.status == UNIT_PRESERVED:
            counts.preserved += 1
        elif decision.status == UNIT_REVIEW:
            counts.review_pending += 1
        elif decision.status == UNIT_LOCKED:
            counts.locked_units += 1
        elif decision.status == UNIT_RESOLVED:
            counts.resolved += 1
        elif decision.status == UNIT_UNTRANSLATED:
            counts.untranslated += 1
        counts.locked_terms += sum(
            1
            for match in decision.matches
            if match.is_open
            and match.action == ACTION_LOCK
            and not match.whole_unit
        )
        counts.lock_violations += len(decision.lock_violations)
    counts.held = counts.preserved + counts.review_pending
    counts.translated = max(0, counts.translated)
    return counts


def _sources_of_translatable(decisions: list[UnitDecision]) -> set[str]:
    """Sources that still need a translation (so a held duplicate does not hide it)."""
    return {
        decision.unit.source
        for decision in decisions
        if not decision.held and decision.status != UNIT_UNTRANSLATED
    }


def apply(
    units: Iterable[Unit],
    translations: dict[str, str],
    config: SkipConfig,
    *,
    language: str | None = None,
) -> SkipResult:
    """Filter a translation map and return the decisions.

    Held units (``preserve`` on a whole unit, unresolved ``review``) are
    removed from the returned map so no generated file can carry them.  A
    source key is only removed when no non-held unit still needs it.
    """
    units = list(units)
    decisions = analyze(units, config, language=language, translations=translations)
    filtered = dict(translations)
    still_needed = _sources_of_translatable(decisions)

    for decision in decisions:
        if not decision.held:
            continue
        filtered.pop(decision.unit.id, None)
        if decision.unit.source not in still_needed:
            filtered.pop(decision.unit.source, None)

    problems: list[str] = []
    for decision in decisions:
        for match in decision.matches:
            for marker in find_markers(decision.unit.source):
                problems.append(
                    f"{decision.unit.id}: source already contains the TS marker {marker!r}"
                )
                break
            break
        translation = filtered.get(decision.unit.id) or filtered.get(decision.unit.source)
        if translation:
            leaked = find_markers(translation)
            if leaked:
                problems.append(
                    f"{decision.unit.id}: translation contains TS markers {leaked[:3]}"
                )

    return SkipResult(
        config=config,
        decisions=decisions,
        translations=filtered,
        problems=problems,
    )


def markdown_inventory(result: SkipResult) -> str:
    """Render a human-readable inventory with one section per status."""
    counts = result.counts
    gate = "BLOCKED" if result.blocked else "PASS"
    lines: list[str] = [
        "# Translation Skip inventory",
        "",
        f"* Game: {result.config.game or '(unspecified)'}",
        f"* Language: {result.config.language or '(unspecified)'}",
        f"* Config: {result.config.path or '(inline)'}",
        f"* Gate: **{gate}**",
        "",
        "## Summary",
        "",
        "| Category | Count |",
        "| --- | --- |",
        f"| Units analysed | {counts.units} |",
        f"| Translated texts | {counts.translated} |",
        f"| Preserved texts (kept in the source language) | {counts.preserved} |",
        f"| Protected terms (locked fragments) | {counts.locked_terms} |",
        f"| Units held back from generation | {counts.held} |",
        f"| Pending human review | {counts.review_pending} |",
        f"| Resolved items | {counts.resolved} |",
        f"| Untranslated units | {counts.untranslated} |",
        f"| Lock violations | {counts.lock_violations} |",
        "",
    ]

    if result.problems:
        lines.extend(["## Configuration problems", ""])
        lines.extend(f"* {problem}" for problem in result.problems)
        lines.append("")

    sections = [
        ("Translated texts", UNIT_TRANSLATED),
        (f"Preserved texts \u2014 {MARKER_ICONS[ACTION_PRESERVE]} {MARKER_PRESERVE}", UNIT_PRESERVED),
        (f"Protected terms \u2014 {MARKER_ICONS[ACTION_LOCK]} {MARKER_LOCK}", UNIT_LOCKED),
        (f"Pending human review \u2014 {MARKER_ICONS[ACTION_REVIEW]} {MARKER_REVIEW}", UNIT_REVIEW),
        (f"Resolved \u2014 {MARKER_ICONS[STATUS_RESOLVED]} {MARKER_RESOLVED}", UNIT_RESOLVED),
    ]
    for title, status in sections:
        entries = [item for item in result.decisions if item.status == status]
        lines.extend([f"## {title} ({len(entries)})", ""])
        if not entries:
            lines.extend(["_None._", ""])
            continue
        for item in entries:
            markers = " ".join(match.marker for match in item.open_matches) or marker_for(
                ACTION_PRESERVE, STATUS_RESOLVED
            )
            reason = "; ".join(item.reasons) or "-"
            lines.append(
                f"* {markers} \u00b7 `{item.unit.file}:{item.unit.line}` "
                f"\u00b7 unit `{item.unit.id}` ({item.unit.kind}) "
                f"\u00b7 reason: {reason} "
                f"\u00b7 source: {json.dumps(item.unit.source, ensure_ascii=False)}"
            )
            for violation in item.lock_violations:
                lines.append(f"  * LOCK VIOLATION: {violation}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def check_output_tree(directory: str | os.PathLike[str]) -> list[str]:
    """Return ``path:line: marker`` for every TS marker found in ``.rpy`` files."""
    problems: list[str] = []
    for dirpath, dirnames, filenames in os.walk(os.fspath(directory)):
        dirnames[:] = sorted(name for name in dirnames if name not in {"__pycache__", "saves"})
        for filename in sorted(filenames):
            if not filename.endswith(".rpy"):
                continue
            path = os.path.join(dirpath, filename)
            try:
                with open(path, "r", encoding="utf-8-sig", errors="replace") as handle:
                    for number, line in enumerate(handle, start=1):
                        found = find_markers(line)
                        if found:
                            problems.append(f"{path}:{number}: {found[0]}")
            except OSError:
                continue
    return problems


def resolve(
    config_path: str | os.PathLike[str],
    *,
    rule_id: str,
    unit_id: str | None = None,
    note: str = "",
    status: str = STATUS_RESOLVED,
    out_path: str | os.PathLike[str] | None = None,
) -> dict:
    """Record a resolution in the config and rewrite it.

    The rewrite keeps every existing key untouched; only ``resolutions`` is
    appended to (or updated).  The file is re-validated before being written,
    so a bad update cannot leave a broken configuration behind.
    """
    if status not in STATUSES:
        raise SkipConfigError(f"unknown status {status!r}")
    path = os.fspath(config_path)
    with open(path, "r", encoding="utf-8-sig") as handle:
        payload = json.load(handle)
    if not isinstance(payload, dict):
        raise SkipConfigError("translation_skip.json must contain a JSON object")

    resolved = parse_config(payload, path=path)
    rule = resolved.rule(rule_id)
    if rule is None:
        raise SkipConfigError(f"unknown rule id {rule_id!r}")
    if not unit_id and not rule.rule_id:
        raise SkipConfigError("the rule needs an id")

    entry = {"rule": rule_id, "status": status}
    if unit_id:
        entry["unit"] = unit_id
    if note:
        entry["note"] = note

    raw_resolutions = payload.setdefault("resolutions", [])
    if not isinstance(raw_resolutions, list):
        raise SkipConfigError("'resolutions' must be a list")

    for index, existing in enumerate(raw_resolutions):
        if not isinstance(existing, dict):
            continue
        if str(existing.get("rule")) == rule_id and (
            (unit_id and str(existing.get("unit")) == unit_id)
            or (not unit_id and not existing.get("unit"))
        ):
            raw_resolutions[index] = entry
            break
    else:
        raw_resolutions.append(entry)

    parse_config(payload, path=path)

    destination = os.fspath(out_path) if out_path else path
    with open(destination, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
    return entry
