from __future__ import annotations

import pytest

from renpy_pipeline import mask


def test_mask_and_unmask_roundtrip() -> None:
    source = "Hello [player_name], this is {b}bold{/b} and {color=#fff}colored{/color}."
    masked = mask.mask(source)

    assert masked.masked == (
        "Hello [[R0]], this is [[R1]]bold[[R2]] and [[R3]]colored[[R4]]."
    )
    assert mask.unmask(masked.masked, masked.tokens) == source
    assert masked.problems == []


def test_mask_protects_escapes_and_newlines() -> None:
    source = "literal {{ and [[ and %%\nsecond line"
    masked = mask.mask(source)

    assert masked.masked == "literal [[R0]] and [[R1]] and [[R2]][[R3]]second line"
    assert [token.kind for token in masked.tokens] == [
        mask.ESCAPE,
        mask.ESCAPE,
        mask.PERCENT,
        mask.NEWLINE,
    ]
    assert mask.unmask(masked.masked, masked.tokens) == source


def test_unmask_supports_reordering() -> None:
    source = "{b}a{/b} [x]"
    masked = mask.mask(source)
    reordered = "[[R2]] [[R0]]a[[R1]]"

    assert mask.unmask(reordered, masked.tokens) == "[x] {b}a{/b}"


def test_unmask_rejects_unknown_marker() -> None:
    masked = mask.mask("plain")
    with pytest.raises(mask.MaskError):
        mask.unmask("[[R4]]", masked.tokens)


def test_unbalanced_tag_is_reported() -> None:
    masked = mask.mask("a {b tag without end")
    assert masked.problems


def test_token_counter_detects_changes() -> None:
    source = "a {b} [x]"
    translation = "a {b}"
    missing, extra = (
        mask.token_counter(source) - mask.token_counter(translation),
        mask.token_counter(translation) - mask.token_counter(source),
    )

    assert sum(missing.values()) == 1
    assert sum(extra.values()) == 0


def test_duplicate_fragments_get_distinct_indices() -> None:
    source = "{b}one{/b} and {b}two{/b}"
    masked = mask.mask(source)
    assert masked.masked.count("[[R") == 4
    assert mask.unmask(masked.masked, masked.tokens) == source
