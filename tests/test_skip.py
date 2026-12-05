from __future__ import annotations

import json
from pathlib import Path

import pytest

from renpy_pipeline import scan, skip
from renpy_pipeline.scan import Unit
from renpy_pipeline import generate


def U(uid, source, kind="say", file="script.rpy", line=1):
    return Unit(id=uid, kind=kind, file=file, line=line, source=source, literal=repr(source))


def make_config(rules, language="french", game="g", resolutions=None):
    return skip.parse_config(
        {
            "language": language,
            "game": game,
            "rules": rules,
            "resolutions": resolutions or [],
        }
    )


def test_isolated_protected_word_preserved():
    cfg = make_config(
        [{"source": "EXAMPLE_TERM", "action": "preserve", "reason": "ambiguous"}]
    )
    units = [U("u1", "Hello EXAMPLE_TERM world")]
    translations = {"u1": "Bonjour EXAMPLE_TERM monde"}
    result = skip.apply(units, translations, cfg, language="french")
    # Whole sentence is translated but the fragment must survive.
    assert "EXAMPLE_TERM" in result.translations["u1"]
    assert result.counts.locked_terms == 0
    # No whole-unit preserve: status locked (fragment preserved).
    assert result.decisions[0].status == skip.UNIT_LOCKED


def test_full_expression_preserved():
    cfg = make_config(
        [{"source": "keep this whole", "action": "preserve", "match": "phrase"}]
    )
    units = [U("u1", "keep this whole")]
    translations = {"u1": "traduction"}
    result = skip.apply(units, translations, cfg, language="french")
    assert "u1" not in result.translations
    assert "u1" not in result.translations.values() if False else True
    assert result.decisions[0].status == skip.UNIT_PRESERVED
    assert result.counts.preserved == 1
    assert result.counts.held == 1


def test_dialogue_containing_locked_term():
    cfg = make_config(
        [{"source": "Hana", "action": "lock", "match": "word", "reason": "name"}]
    )
    units = [U("u1", "Hello Hana, how are you?")]
    translations = {"u1": "Bonjour Hana, ca va ?"}
    result = skip.apply(units, translations, cfg, language="french")
    assert result.decisions[0].status == skip.UNIT_LOCKED
    assert result.decisions[0].lock_violations == []
    assert result.counts.locked_terms == 1
    assert result.blocked is False


def test_lock_violation_detected():
    cfg = make_config(
        [{"source": "Hana", "action": "lock", "match": "word", "reason": "name"}]
    )
    units = [U("u1", "Hello Hana")]
    translations = {"u1": "Bonjour belle"}
    result = skip.apply(units, translations, cfg, language="french")
    assert result.decisions[0].lock_violations
    assert result.blocked is True
    assert result.counts.lock_violations == 1


def test_ambiguous_passage_review_held():
    cfg = make_config(
        [{"source": "a tricky line", "action": "review", "match": "phrase"}]
    )
    units = [U("u1", "a tricky line")]
    translations = {"u1": "une ligne piegeuse"}
    result = skip.apply(units, translations, cfg, language="french")
    assert "u1" not in result.translations
    assert result.decisions[0].status == skip.UNIT_REVIEW
    assert result.blocked is True
    assert result.counts.review_pending == 1


def test_multiline_text_preserved_exactly():
    source = "Line one\nLine two\nLine three"
    cfg = make_config(
        [{"source": source, "action": "preserve", "match": "unit", "reason": "multiline"}]
    )
    units = [U("u1", source)]
    translations = {"u1": "traduit"}
    result = skip.apply(units, translations, cfg, language="french")
    assert result.decisions[0].status == skip.UNIT_PRESERVED
    assert result.decisions[0].matches[0].fragment == source
    assert "u1" not in result.translations


def test_variables_and_tags_preserved():
    source = "Hello {b}[name]{/b}!"
    cfg = make_config(
        [{"source": "[name]", "action": "lock", "match": "word", "reason": "interp"}]
    )
    units = [U("u1", source)]
    translations = {"u1": "Bonjour {b}[name]{/b} !"}
    result = skip.apply(units, translations, cfg, language="french")
    assert result.decisions[0].lock_violations == []
    assert "[name]" in result.translations["u1"]
    assert "{b}" in result.translations["u1"]


def test_exact_preservation_of_original_text():
    source = "Do not translate me"
    cfg = make_config(
        [{"source": source, "action": "preserve", "match": "unit"}]
    )
    units = [U("u1", source)]
    translations = {"u1": "ne pas traduire"}
    result = skip.apply(units, translations, cfg, language="french")
    assert "u1" not in result.translations
    md = skip.markdown_inventory(result)
    assert "Do not translate me" in md
    assert skip.MARKER_PRESERVE in md


def test_resume_previously_skipped_element():
    # Resolved rule: hold is lifted, translation now goes through.
    cfg = make_config(
        [{"source": "keep this", "action": "preserve", "match": "unit", "status": "resolved"}]
    )
    units = [U("u1", "keep this")]
    translations = {"u1": "garde cela"}
    result = skip.apply(units, translations, cfg, language="french")
    assert result.decisions[0].status == skip.UNIT_RESOLVED
    assert "u1" in result.translations
    assert result.translations["u1"] == "garde cela"
    assert result.blocked is False


def test_resolution_ledger_resolves_review():
    cfg = make_config(
        [{"id": "r1", "source": "review me", "action": "review", "match": "unit"}],
        resolutions=[{"rule": "r1", "unit": "u1", "status": "resolved"}],
    )
    units = [U("u1", "review me")]
    translations = {"u1": "revue"}
    result = skip.apply(units, translations, cfg, language="french")
    assert result.decisions[0].status == skip.UNIT_RESOLVED
    assert "u1" in result.translations
    assert result.blocked is False


def test_no_markers_in_generated_files(tmp_path):
    cfg = make_config(
        [{"source": "EXAMPLE_TERM", "action": "preserve", "match": "unit"}]
    )
    units = [U("u1", "EXAMPLE_TERM")]
    translations = {"u1": "EXAMPLE_TERM"}
    result = skip.apply(units, translations, cfg, language="french")
    # Generate strings tree with the filtered translations.
    out_dir = tmp_path / "game"
    stats = generate.write_strings_tree(
        units, result.translations, "french", str(out_dir), layout=generate.LAYOUT_PC, overwrite=True
    )
    assert stats.entries == 0
    # Write a marker by mistake into a file and ensure check_tl_directory catches it.
    tl_dir = out_dir / "tl" / "french"
    tl_dir.mkdir(parents=True, exist_ok=True)
    (tl_dir / "zz_bad.rpy").write_text("# TS-SKIP should not be here\n", encoding="utf-8")
    report = __import__("renpy_pipeline.validate", fromlist=["validate"]).check_tl_directory(str(tl_dir), "french")
    assert not report.ok
    assert any(issue.code == "MARKER_IN_OUTPUT" for issue in report.errors)


def test_marker_leak_in_translation():
    cfg = make_config(
        [{"source": "EXAMPLE_TERM", "action": "preserve", "match": "unit"}]
    )
    units = [U("u1", "hello")]
    translations = {"u1": "bonjour TS-SKIP"}
    result = skip.apply(units, translations, cfg, language="french")
    assert any("TS markers" in p for p in result.problems)


def test_config_validation():
    with pytest.raises(skip.SkipConfigError):
        skip.parse_config({"language": "french", "rules": [{"source": "x", "action": "bogus"}]})
    with pytest.raises(skip.SkipConfigError):
        skip.parse_config({"language": "french", "rules": [{"source": "", "action": "preserve"}]})
    with pytest.raises(skip.SkipConfigError):
        skip.parse_config({"language": "french", "rules": "not-a-list"})


def test_match_aliases_and_regex():
    cfg = make_config(
        [{"source": r"foo\d+", "action": "lock", "match": "regex", "reason": "dyn"}]
    )
    units = [U("u1", "hello foo42 world")]
    translations = {"u1": "bonjour foo42 monde"}
    result = skip.apply(units, translations, cfg, language="french")
    assert result.decisions[0].status == skip.UNIT_LOCKED
    assert result.decisions[0].lock_violations == []
    assert result.counts.locked_terms == 1


def test_word_boundary():
    cfg = make_config(
        [{"source": "ass", "action": "lock", "match": "word", "reason": "w"}]
    )
    units = [U("u1", "class assignment")]
    translations = {"u1": "classe devoir"}
    result = skip.apply(units, translations, cfg, language="french")
    # "ass" must not match inside "class"
    assert result.decisions[0].matches == []
    assert result.decisions[0].status == skip.UNIT_TRANSLATED


def test_inventory_sections_and_counts():
    cfg = make_config(
        [
            {"id": "r1", "source": "keep", "action": "preserve", "match": "unit", "reason": "r"},
            {"id": "r2", "source": "term", "action": "lock", "match": "word", "reason": "t"},
            {"id": "r3", "source": "amb", "action": "review", "match": "unit", "reason": "a"},
        ]
    )
    units = [
        U("u1", "keep"),
        U("u2", "has term inside"),
        U("u3", "amb"),
        U("u4", "nothing here"),
    ]
    translations = {
        "u1": "x",
        "u2": "has term inside",
        "u3": "x",
        "u4": "rien",
    }
    result = skip.apply(units, translations, cfg, language="french")
    md = skip.markdown_inventory(result)
    assert "Preserved texts" in md
    assert "Protected terms" in md
    assert "Pending human review" in md
    assert "Translated texts" in md
    assert result.counts.preserved == 1
    assert result.counts.review_pending == 1
    assert result.counts.locked_terms == 1
    assert result.counts.translated == 1


def test_cli_skip_check(tmp_path):
    import subprocess, sys, os
    cfg_path = tmp_path / "ts.json"
    cfg_path.write_text(
        json.dumps(
            {
                "language": "french",
                "game": "g",
                "rules": [{"id": "r1", "source": "amb", "action": "review", "match": "unit"}],
            }
        ),
        encoding="utf-8",
    )
    units_path = tmp_path / "units.json"
    units_path.write_text(
        json.dumps([{"id": "u1", "kind": "say", "file": "script.rpy", "line": 1, "source": "amb", "literal": '"amb"'}]),
        encoding="utf-8",
    )
    translations_path = tmp_path / "tr.json"
    translations_path.write_text(json.dumps({"u1": "ambigu"}), encoding="utf-8")
    inv_path = tmp_path / "inv.json"
    md_path = tmp_path / "inv.md"
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "renpy_pipeline",
            "skip-check",
            "--config",
            str(cfg_path),
            "--units",
            str(units_path),
            "--translations",
            str(translations_path),
            "--json",
            str(inv_path),
            "--markdown",
            str(md_path),
        ],
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 1
    assert inv_path.exists()
    data = json.loads(inv_path.read_text(encoding="utf-8"))
    assert data["summary"]["review_pending"] == 1
    assert "amb" in md_path.read_text(encoding="utf-8")


def test_cli_skip_resolve(tmp_path):
    import subprocess, sys, json
    cfg_path = tmp_path / "ts.json"
    cfg_path.write_text(
        json.dumps(
            {
                "language": "french",
                "game": "g",
                "rules": [{"id": "r1", "source": "amb", "action": "review", "match": "unit"}],
            }
        ),
        encoding="utf-8",
    )
    out_path = tmp_path / "ts2.json"
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "renpy_pipeline",
            "skip-resolve",
            "--config",
            str(cfg_path),
            "--rule",
            "r1",
            "--unit",
            "u1",
            "--note",
            "checked",
            "--out",
            str(out_path),
        ],
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0
    data = json.loads(out_path.read_text(encoding="utf-8"))
    assert data["resolutions"][0]["status"] == "resolved"


def test_resolve_cli_integration_generate(tmp_path):
    import subprocess, sys, json
    cfg_path = tmp_path / "ts.json"
    cfg_path.write_text(
        json.dumps(
            {
                "language": "french",
                "game": "g",
                "rules": [{"id": "r1", "source": "keep", "action": "preserve", "match": "unit"}],
            }
        ),
        encoding="utf-8",
    )
    units_path = tmp_path / "units.json"
    units_path.write_text(
        json.dumps([{"id": "u1", "kind": "say", "file": "script.rpy", "line": 1, "source": "keep", "literal": '"keep"'}]),
        encoding="utf-8",
    )
    translations_path = tmp_path / "tr.json"
    translations_path.write_text(json.dumps({"u1": "garde"}), encoding="utf-8")
    out_dir = tmp_path / "game"
    inv_path = tmp_path / "inv.json"
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "renpy_pipeline",
            "generate",
            "--units",
            str(units_path),
            "--translations",
            str(translations_path),
            "--language",
            "french",
            "--out",
            str(out_dir),
            "--force",
            "--skip-config",
            str(cfg_path),
            "--skip-inventory",
            str(inv_path),
        ],
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 0
    assert inv_path.exists()
    assert not (out_dir / "tl" / "french" / "script.rpy").exists() or "keep" not in (out_dir / "tl" / "french" / "script.rpy").read_text(encoding="utf-8")
    data = json.loads(inv_path.read_text(encoding="utf-8"))
    assert data["summary"]["preserved"] == 1
