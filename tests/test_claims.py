"""Tests for splitting plain text into claim-sized statements."""

from groundedness_checker.claims import split_claims


def test_splits_sentences_within_a_line():
    text = "The cat sleeps. The dog barks! Does it rain?"
    assert split_claims(text) == [
        "The cat sleeps.",
        "The dog barks!",
        "Does it rain?",
    ]


def test_strips_list_markers():
    text = "- bullet dash\n* bullet star\n• bullet dot\n1. numbered dot\n2) numbered paren"
    assert split_claims(text) == [
        "bullet dash",
        "bullet star",
        "bullet dot",
        "numbered dot",
        "numbered paren",
    ]


def test_blank_and_empty_lines_yield_nothing():
    assert split_claims("") == []
    assert split_claims("\n\n   \n\t\n") == []


def test_preserves_order_across_lines():
    text = "First statement.\nSecond statement.\nThird statement."
    assert split_claims(text) == [
        "First statement.",
        "Second statement.",
        "Third statement.",
    ]


def test_blank_lines_between_content_are_skipped():
    text = "One.\n\n\nTwo."
    assert split_claims(text) == ["One.", "Two."]
