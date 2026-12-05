"""Command line interface for the Ren'Py translation pipeline.

Run ``python -m renpy_pipeline --help`` from the repository root.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from . import generate, mask, native, nativegen, scan, skip, validate, xprefix
from .scan import Unit


def _load_json(path: str):
    with open(path, "r", encoding="utf-8") as handle:
        return json.load(handle)


def _write_json(path: str, payload) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")


def _load_units(path: str) -> list[Unit]:
    payload = _load_json(path)
    if isinstance(payload, dict):
        payload = payload.get("units", [])
    return [Unit.from_dict(item) for item in payload]


def _coerce_translation(value) -> str:
    """Accept the small set of neutral value shapes agents commonly emit."""
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, dict):
        for key in ("translation", "text", "target", "output"):
            if key in value:
                return _coerce_translation(value[key])
        return ""
    return str(value)


def normalize_translations(payload) -> dict[str, str]:
    """Normalize provider-neutral translation output to ``{id: text}``.

    Supported shapes (no OpenAI/Anthropic/DeepSeek/Qwen schema is required):

    * ``{"unit_id": "text", ...}``
    * ``[{"id": "unit_id", "translation": "text"}, ...]``
    * the same list with ``text``, ``target`` or ``output`` instead of
      ``translation``
    * a wrapper ``{"translations": <one of the above>}`` (or ``results``)

    Unknown entries are ignored; a non-object/list payload is an error.
    """
    if isinstance(payload, dict):
        for wrapper in ("translations", "results"):
            if wrapper in payload:
                return normalize_translations(payload[wrapper])
        return {str(key): _coerce_translation(value) for key, value in payload.items()}

    if isinstance(payload, list):
        result: dict[str, str] = {}
        for item in payload:
            if not isinstance(item, dict):
                continue
            key = item.get("id", item.get("unit_id", item.get("key")))
            if key is None:
                continue
            value = item.get(
                "translation",
                item.get("text", item.get("target", item.get("output"))),
            )
            result[str(key)] = _coerce_translation(value)
        return result

    raise ValueError(
        "translations must be a JSON object, a list of {id, translation}, "
        "or a wrapper with a 'translations'/'results' key"
    )


def _load_translations(path: str) -> dict[str, str]:
    return normalize_translations(_load_json(path))


def _print_report(report: validate.Report) -> None:
    print(f"checked: {report.checked}")
    print(f"errors:  {len(report.errors)}")
    print(f"warnings:{len(report.warnings)}")
    for issue in report.errors[:50]:
        print(f"  ERROR {issue.code} {issue.unit_id or ''}: {issue.message}")
    for issue in report.warnings[:20]:
        print(f"  WARN  {issue.code} {issue.unit_id or ''}: {issue.message}")


def _resolve_game_root(root: str) -> str:
    """Accept either a ``game/`` directory or a project directory."""
    if os.path.isdir(root):
        entries = os.listdir(root)
        has_scripts = any(
            name.endswith(".rpy") and os.path.isfile(os.path.join(root, name))
            for name in entries
        )
        game_dir = os.path.join(root, "game")
        if not has_scripts and os.path.isdir(game_dir):
            return game_dir
    return root


def cmd_scan(args: argparse.Namespace) -> int:
    root = _resolve_game_root(args.root)
    result = scan.scan_tree(root, include_tl=args.include_tl)
    print(f"game directory: {root}")
    print(f"files scanned: {result.files}")
    print(f"units found:   {result.count}")
    for kind, count in result.counts_by_kind().items():
        print(f"  {kind}: {count}")
    for problem in result.problems[:20]:
        print(f"  PROBLEM {problem}")

    if args.json:
        _write_json(
            args.json,
            {
                "files": result.files,
                "skipped_files": result.skipped_files,
                "counts": result.counts_by_kind(),
                "problems": result.problems,
                "units": [unit.to_dict() for unit in result.units],
            },
        )
        print(f"written: {args.json}")

    return 1 if result.problems else 0


def cmd_prepare(args: argparse.Namespace) -> int:
    stats = xprefix.prepare_project(args.source, args.out, force=args.force)
    print(f"copied {stats.files_copied} files ({stats.bytes_copied} bytes)")
    print(f"destination: {stats.destination}")
    if stats.components_without_prefix:
        print(
            "warning: "
            f"{stats.components_without_prefix} directory component(s) had no 'x-' prefix"
        )
    return 0


def cmd_mask(args: argparse.Namespace) -> int:
    units = _load_units(args.units)
    payload = []
    problems = 0
    for unit in units:
        masked = mask.mask(unit.source)
        problems += len(masked.problems)
        payload.append(
            {
                "id": unit.id,
                "source": unit.source,
                "masked": masked.masked,
                "tokens": [
                    {"kind": token.kind, "text": token.text} for token in masked.tokens
                ],
                "problems": masked.problems,
            }
        )
    _write_json(args.json, payload)
    print(f"masked units: {len(payload)}")
    print(f"problems:     {problems}")
    print(f"written:      {args.json}")
    return 1 if problems else 0


def cmd_validate(args: argparse.Namespace) -> int:
    pairs = _load_json(args.pairs)
    if isinstance(pairs, dict):
        pairs = pairs.get("pairs", [])
    report = validate.validate_pairs(pairs, strict_order=args.strict)
    _print_report(report)
    if args.json:
        _write_json(args.json, report.to_dict())
    return 0 if report.ok else 1


def cmd_generate(args: argparse.Namespace) -> int:
    units = _load_units(args.units)
    translations = _load_translations(args.translations)

    skip_result = None
    if getattr(args, "skip_config", None):
        skip_config = skip.load_config(args.skip_config)
        skip_result = skip.apply(units, translations, skip_config, language=args.language)
        translations = skip_result.translations
        print(
            "translation skip: "
            f"translated={skip_result.counts.translated} "
            f"preserved={skip_result.counts.preserved} "
            f"review={skip_result.counts.review_pending} "
            f"locks={skip_result.counts.locked_terms} "
            f"resolved={skip_result.counts.resolved} "
            f"held={skip_result.counts.held}"
        )
        if getattr(args, "skip_inventory", None):
            _write_json(args.skip_inventory, skip_result.to_dict())
            print(f"written: {args.skip_inventory}")
        if getattr(args, "skip_report", None):
            with open(args.skip_report, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(skip.markdown_inventory(skip_result))
            print(f"written: {args.skip_report}")

    stats = generate.write_strings_tree(
        units,
        translations,
        args.language,
        args.out,
        layout=args.layout,
        overwrite=args.force,
    )

    for path in stats.written_files:
        print(f"written: {path}")
    print(f"entries: {stats.entries}")
    print(f"skipped (no translation): {stats.skipped}")
    for problem in stats.problems:
        print(f"PROBLEM {problem}")

    if stats.entries == 0 and not (skip_result and skip_result.counts.preserved):
        print("ERROR no translation to write (empty --translations or no matching unit)")
        return 1

    if args.force_language:
        path = generate.write_force_language(
            args.language, args.out, layout=args.layout, overwrite=args.force
        )
        print(f"written: {path}")

    tl_dir = generate.tl_directory(args.out, args.layout, args.language)
    sources = {unit.source for unit in units}
    report_ok = True
    if stats.written_files or os.path.isdir(tl_dir):
        report = validate.check_tl_directory(tl_dir, args.language, sources=sources)
        _print_report(report)
        report_ok = report.ok

    if args.json:
        _write_json(args.json, report.to_dict())

    gate_failed = bool(skip_result and skip_result.blocked)
    if gate_failed:
        print("ERROR translation skip gate failed (unresolved review or broken lock)")
        for item in skip_result.review_pending:
            print(f"  REVIEW {item.unit.id}: {item.reasons}")
        for item in skip_result.lock_violations:
            print(f"  LOCK {item.unit.id}: {item.lock_violations}")
        for problem in skip_result.problems:
            print(f"  PROBLEM {problem}")

    return 0 if (report_ok and not stats.problems and not gate_failed) else 1


def cmd_check(args: argparse.Namespace) -> int:
    sources = None
    if args.sources:
        sources = {unit.source for unit in _load_units(args.sources)}
    report = validate.check_tl_directory(
        args.tl, args.language, sources=sources, strict_sources=args.strict_sources
    )
    _print_report(report)
    if args.json:
        _write_json(args.json, report.to_dict())
    return 0 if report.ok else 1


def cmd_audit_config(args: argparse.Namespace) -> int:
    report = validate.check_language_configuration(args.root)
    _print_report(report)
    if args.json:
        _write_json(args.json, report.to_dict())
    return 0 if report.ok else 1


def cmd_native_parse(args: argparse.Namespace) -> int:
    units, problems = native.parse_directory(args.tl)
    pending = [unit for unit in units if unit.is_pending]
    print(f"units: {len(units)}")
    print(f"pending: {len(pending)}")
    for problem in problems:
        print(f"PROBLEM {problem}")

    if args.json:
        _write_json(
            args.json,
            [
                {
                    "file": unit.file,
                    "line": unit.line,
                    "language": unit.language,
                    "identifier": unit.identifier,
                    "kind": unit.kind,
                    "source": unit.source,
                    "speaker": unit.speaker,
                    "pending": unit.is_pending,
                }
                for unit in units
            ],
        )
        print(f"written: {args.json}")

    return 1 if problems else 0


def cmd_native_build(args: argparse.Namespace) -> int:
    units = _load_units(args.units)
    translations = _load_translations(args.translations)

    skip_result = None
    if getattr(args, "skip_config", None):
        skip_config = skip.load_config(args.skip_config)
        skip_result = skip.apply(units, translations, skip_config, language=args.language)
        translations = skip_result.translations
        print(
            "translation skip: "
            f"translated={skip_result.counts.translated} "
            f"preserved={skip_result.counts.preserved} "
            f"review={skip_result.counts.review_pending} "
            f"locks={skip_result.counts.locked_terms} "
            f"resolved={skip_result.counts.resolved} "
            f"held={skip_result.counts.held}"
        )
        if getattr(args, "skip_inventory", None):
            _write_json(args.skip_inventory, skip_result.to_dict())
            print(f"written: {args.skip_inventory}")
        if getattr(args, "skip_report", None):
            with open(args.skip_report, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(skip.markdown_inventory(skip_result))
            print(f"written: {args.skip_report}")

    stats = nativegen.write_dialogue_tree(
        args.game,
        units,
        translations,
        args.language,
        args.out,
        layout=args.layout,
        overwrite=args.force,
    )

    for path in stats.files:
        print(f"written: {path}")
    print(f"blocks: {stats.blocks}")
    print(f"statements: {stats.units}")
    for problem in stats.problems:
        print(f"PROBLEM {problem}")

    if stats.units == 0:
        print("ERROR no dialogue unit to write")
        return 1

    tl_dir = generate.tl_directory(args.out, args.layout, args.language)
    report = validate.check_tl_directory(tl_dir, args.language)
    _print_report(report)

    if args.json:
        _write_json(args.json, report.to_dict())

    gate_failed = bool(skip_result and skip_result.blocked)
    if gate_failed:
        print("ERROR translation skip gate failed (unresolved review or broken lock)")
        for item in skip_result.review_pending:
            print(f"  REVIEW {item.unit.id}: {item.reasons}")
        for item in skip_result.lock_violations:
            print(f"  LOCK {item.unit.id}: {item.lock_violations}")
        for problem in skip_result.problems:
            print(f"  PROBLEM {problem}")

    return 0 if (report.ok and not stats.problems and not gate_failed) else 1


def cmd_native_apply(args: argparse.Namespace) -> int:
    translations = _load_translations(args.translations)
    stats = native.apply_translations(
        args.source,
        translations,
        out_path=args.out,
        language=args.language,
    )
    print(f"applied: {stats.applied}")
    print(f"already filled: {stats.already_filled}")
    print(f"pending: {stats.pending}")
    for key in stats.unknown_keys[:20]:
        print(f"UNKNOWN KEY {key!r}")
    for problem in stats.problems:
        print(f"PROBLEM {problem}")
    print(f"written: {args.out}")
    return 0 if not stats.problems else 1


def cmd_skip_check(args: argparse.Namespace) -> int:
    config = skip.load_config(args.config)
    units = _load_units(args.units)
    translations = _load_translations(args.translations) if args.translations else {}

    if args.language:
        language = args.language
    else:
        language = config.language or "french"

    result = skip.apply(units, translations, config, language=language)
    _print_report_summary(result)

    if args.json:
        _write_json(args.json, result.to_dict())
        print(f"written: {args.json}")
    if args.markdown:
        with open(args.markdown, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(skip.markdown_inventory(result))
        print(f"written: {args.markdown}")

    if result.blocked:
        print("ERROR translation skip gate failed")
        return 1
    return 0


def _print_report_summary(result: skip.SkipResult) -> None:
    counts = result.counts
    print("units:          ", counts.units)
    print("translated:     ", counts.translated)
    print("preserved:      ", counts.preserved)
    print("protected terms:", counts.locked_terms)
    print("review pending: ", counts.review_pending)
    print("resolved:       ", counts.resolved)
    print("untranslated:   ", counts.untranslated)
    print("held:           ", counts.held)
    print("lock violations:", counts.lock_violations)
    print("gate:           ", "BLOCKED" if result.blocked else "PASS")


def cmd_skip_resolve(args: argparse.Namespace) -> int:
    entry = skip.resolve(
        args.config,
        rule_id=args.rule,
        unit_id=args.unit,
        note=args.note or "",
        status=args.status,
        out_path=args.out,
    )
    print("resolved:", entry)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="renpy_pipeline",
        description="Extract, protect, validate and generate Ren'Py translations.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    scan_parser = subparsers.add_parser("scan", help="inventory translatable units")
    scan_parser.add_argument("root", help="project directory containing .rpy files")
    scan_parser.add_argument("--include-tl", action="store_true", help="also scan tl/ files")
    scan_parser.add_argument("--json", help="write the inventory as JSON")
    scan_parser.set_defaults(func=cmd_scan)

    prepare_parser = subparsers.add_parser(
        "prepare", help="rebuild game/ from assets/x-game with x- prefixes removed"
    )
    prepare_parser.add_argument("source", help="extracted APK directory")
    prepare_parser.add_argument("out", help="destination project directory")
    prepare_parser.add_argument("--force", action="store_true", help="merge into a non-empty destination")
    prepare_parser.set_defaults(func=cmd_prepare)

    mask_parser = subparsers.add_parser("mask", help="mask protected fragments in units JSON")
    mask_parser.add_argument("units", help="units JSON produced by scan")
    mask_parser.add_argument("--json", required=True, help="output JSON")
    mask_parser.set_defaults(func=cmd_mask)

    validate_parser = subparsers.add_parser("validate", help="validate source/translation pairs")
    validate_parser.add_argument("pairs", help="JSON list of {id, source, translation}")
    validate_parser.add_argument("--strict", action="store_true", help="also require token order")
    validate_parser.add_argument("--json", help="write the report as JSON")
    validate_parser.set_defaults(func=cmd_validate)

    generate_parser = subparsers.add_parser("generate", help="write tl/<language> files")
    generate_parser.add_argument("--units", required=True, help="units JSON produced by scan")
    generate_parser.add_argument("--translations", required=True, help="JSON map unit id -> translation")
    generate_parser.add_argument("--language", default="french")
    generate_parser.add_argument("--layout", choices=generate.LAYOUTS, default=generate.LAYOUT_PC)
    generate_parser.add_argument("--out", required=True, help="game/ directory (pc) or APK root (apk)")
    generate_parser.add_argument("--force", action="store_true", help="overwrite existing files")
    generate_parser.add_argument(
        "--force-language", action="store_true", help="also write zz_language_force.rpy"
    )
    generate_parser.add_argument("--json", help="write the post-generation report as JSON")
    generate_parser.add_argument("--skip-config", help="translation_skip.json to apply")
    generate_parser.add_argument("--skip-inventory", help="write the TS inventory as JSON")
    generate_parser.add_argument("--skip-report", help="write the TS inventory as Markdown")
    generate_parser.set_defaults(func=cmd_generate)

    check_parser = subparsers.add_parser("check", help="static checks on a tl/<language> directory")
    check_parser.add_argument("tl", help="path to tl/<language>")
    check_parser.add_argument("--language", default="french")
    check_parser.add_argument("--sources", help="units JSON used to check old keys")
    check_parser.add_argument(
        "--strict-sources",
        action="store_true",
        help="treat old keys absent from the scanned game as errors (engine strings may be absent)",
    )
    check_parser.add_argument("--json", help="write the report as JSON")
    check_parser.set_defaults(func=cmd_check)

    audit_parser = subparsers.add_parser(
        "audit-config",
        help="check config.language against the tl/ directories that exist",
    )
    audit_parser.add_argument("root", help="project, extracted APK or game directory")
    audit_parser.add_argument("--json", help="write the report as JSON")
    audit_parser.set_defaults(func=cmd_audit_config)

    native_parse = subparsers.add_parser(
        "native-parse", help="list units from renpy translate skeletons"
    )
    native_parse.add_argument("tl", help="tl/<language> directory")
    native_parse.add_argument("--json", help="write the list as JSON")
    native_parse.set_defaults(func=cmd_native_parse)

    native_build = subparsers.add_parser(
        "native-build",
        help="write translate blocks using engine-identical identifiers (no SDK)",
    )
    native_build.add_argument("--units", required=True, help="units JSON produced by scan")
    native_build.add_argument("--translations", required=True, help="JSON map unit id/source -> translation")
    native_build.add_argument("--game", required=True, help="game/ directory holding the .rpy sources")
    native_build.add_argument("--language", default="french")
    native_build.add_argument("--layout", choices=generate.LAYOUTS, default=generate.LAYOUT_PC)
    native_build.add_argument("--out", required=True, help="game/ directory (pc) or APK root (apk)")
    native_build.add_argument("--force", action="store_true", help="overwrite existing files")
    native_build.add_argument("--json", help="write the post-generation report as JSON")
    native_build.add_argument("--skip-config", help="translation_skip.json to apply")
    native_build.add_argument("--skip-inventory", help="write the TS inventory as JSON")
    native_build.add_argument("--skip-report", help="write the TS inventory as Markdown")
    native_build.set_defaults(func=cmd_native_build)

    native_apply = subparsers.add_parser(
        "native-apply", help="fill one renpy translate skeleton"
    )
    native_apply.add_argument("source", help="skeleton .rpy file")
    native_apply.add_argument("--translations", required=True, help="JSON map identifier/old -> translation")
    native_apply.add_argument("--out", required=True, help="output .rpy file")
    native_apply.add_argument("--language", default=None)
    native_apply.set_defaults(func=cmd_native_apply)

    skip_check_parser = subparsers.add_parser(
        "skip-check", help="validate translations against a translation_skip.json"
    )
    skip_check_parser.add_argument("--config", required=True, help="translation_skip.json")
    skip_check_parser.add_argument("--units", required=True, help="units JSON produced by scan")
    skip_check_parser.add_argument("--translations", help="JSON map unit id -> translation")
    skip_check_parser.add_argument("--language", help="override the language")
    skip_check_parser.add_argument("--json", help="write the inventory as JSON")
    skip_check_parser.add_argument("--markdown", help="write the inventory as Markdown")
    skip_check_parser.set_defaults(func=cmd_skip_check)

    skip_resolve_parser = subparsers.add_parser(
        "skip-resolve", help="record a resolution for a Translation Skip rule"
    )
    skip_resolve_parser.add_argument("--config", required=True, help="translation_skip.json")
    skip_resolve_parser.add_argument("--rule", required=True, help="rule id to resolve")
    skip_resolve_parser.add_argument("--unit", help="specific unit id (omit for the whole rule)")
    skip_resolve_parser.add_argument("--note", help="resolution note")
    skip_resolve_parser.add_argument(
        "--status",
        choices=skip.STATUSES,
        default=skip.STATUS_RESOLVED,
        help="resolution status",
    )
    skip_resolve_parser.add_argument("--out", help="write the updated config to another file")
    skip_resolve_parser.set_defaults(func=cmd_skip_resolve)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
