from __future__ import annotations

import pytest

from renpy_pipeline import strings


@pytest.mark.parametrize(
    ("body", "expected"),
    [
        ("plain text", "plain text"),
        ("a  b", "a b"),
        ("a \n b", "a b"),
        (r"line one\nline two", "line one\nline two"),
        (r"a \"quote\"", 'a "quote"'),
        (r"a \\ backslash", "a \\ backslash"),
        (r"escaped \{", "escaped {{"),
        (r"escaped \[", "escaped [["),
        (r"percent \%", "percent %%"),
        (r"\u00e9", "\u00e9"),
        (r"\t", "t"),  # Ren'Py maps \t to the letter t, not a tab
    ],
)
def test_unescape_matches_engine_rules(body: str, expected: str) -> None:
    assert strings.unescape(body) == expected


def test_parse_literal_strips_quotes_and_prefix() -> None:
    assert strings.parse_literal('"Hello"') == "Hello"
    assert strings.parse_literal('r"raw \\n"') == "raw \\n"


def test_render_literal_roundtrip() -> None:
    samples = [
        "Hello",
        'He said "hi"',
        "back\\slash",
        "line one\nline two",
        "tag {b}bold{/b}",
        "interp [name]",
        "escaped {{ and [[",
        "accentué : çà et là",
    ]
    for sample in samples:
        rendered = strings.render_literal(sample)
        assert strings.parse_literal(rendered) == sample


def test_parse_literal_rejects_multiline() -> None:
    with pytest.raises(strings.LiteralError):
        strings.parse_literal('"a\nb"')


def test_escape_rejects_nul() -> None:
    with pytest.raises(strings.LiteralError):
        strings.escape("a\x00b")


def test_reformat_p_matches_engine_rules() -> None:
    text = (
        "\n"
        "    These two lines will be combined together\n"
        "    to form a long line.\n"
        "\n"
        "    This line will be separate.\n"
        "    "
    )
    assert strings.reformat_p(text) == (
        "These two lines will be combined together to form a long line."
        "\n\nThis line will be separate."
    )


def test_reformat_p_breaks_on_p_tag_without_blank_line() -> None:
    assert strings.reformat_p("First{p}\nSecond") == "First{p}Second"
    assert strings.reformat_p("First{p}\n\nSecond") == "First{p}\n\nSecond"


def test_parse_python_literal_uses_python_rules() -> None:
    assert strings.parse_python_literal('"""Hello\nthere"""') == "Hello\nthere"
    assert strings.parse_python_literal('r"""raw \\n"""') == "raw \\n"
    assert strings.parse_python_literal("'''single'''") == "single"


def test_parse_python_literal_rejects_non_strings() -> None:
    with pytest.raises(strings.LiteralError):
        strings.parse_python_literal("123")
    with pytest.raises(strings.LiteralError):
        strings.parse_python_literal('b"bytes"')
