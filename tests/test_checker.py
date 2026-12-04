"""Tests for the deterministic claim-vs-policy matcher."""

from pathlib import Path

import pytest

from groundedness_checker.checker import Verdict, check_answer

POLICY = (
    "Employees may submit travel expenses within 30 days of returning.\n"
    "Managers must approve international travel before booking.\n"
)

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def _single(reference: str, answer: str):
    results = check_answer(reference, answer)
    assert len(results) == 1
    return results[0]


def test_exact_normalized_match_is_supported():
    result = _single(POLICY, "Managers must approve international travel before booking.")
    assert result.verdict == Verdict.SUPPORTED
    assert result.evidence


def test_normalization_ignores_case_and_trailing_punctuation():
    result = _single(POLICY, "managers MUST approve international travel before booking!!!")
    assert result.verdict == Verdict.SUPPORTED


def test_partial_overlap_is_partially_supported_with_unmatched_terms():
    result = _single(
        POLICY,
        "Managers must approve international travel before booking and reimburse airfare.",
    )
    assert result.verdict == Verdict.PARTIALLY_SUPPORTED
    assert result.evidence
    # Terms present in the claim but absent from the policy are surfaced.
    assert "airfare" in result.explanation
    assert "reimburse" in result.explanation


def test_numeric_conflict_is_not_supported():
    result = _single(
        POLICY, "Employees may submit travel expenses within 60 days of returning."
    )
    assert result.verdict == Verdict.NOT_SUPPORTED
    assert "number" in result.explanation.lower()
    assert result.evidence  # points at the conflicting policy statement


def test_unrelated_claim_is_not_supported():
    result = _single(POLICY, "The office cafeteria serves lunch at noon.")
    assert result.verdict == Verdict.NOT_SUPPORTED


def test_every_result_has_a_nonempty_explanation():
    answer = (
        "Managers must approve international travel before booking.\n"
        "The office cafeteria serves lunch at noon.\n"
        "Employees may submit travel expenses within 60 days of returning.\n"
    )
    results = check_answer(POLICY, answer)
    assert all(result.explanation.strip() for result in results)


def test_one_verdict_per_claim_in_answer_order():
    answer = (
        "The office cafeteria serves lunch at noon.\n"
        "Managers must approve international travel before booking.\n"
    )
    results = check_answer(POLICY, answer)
    assert len(results) == 2
    assert results[0].verdict == Verdict.NOT_SUPPORTED
    assert results[1].verdict == Verdict.SUPPORTED
    assert results[0].claim.startswith("The office cafeteria")
    assert results[1].claim.startswith("Managers must approve")


@pytest.mark.parametrize(
    "answer_file, expected",
    [
        ("supported.txt", Verdict.SUPPORTED),
        ("partially_supported.txt", Verdict.PARTIALLY_SUPPORTED),
        ("unsupported.txt", Verdict.NOT_SUPPORTED),
    ],
)
def test_example_files_produce_expected_verdict(answer_file, expected):
    reference = (EXAMPLES / "policy.txt").read_text(encoding="utf-8")
    answer = (EXAMPLES / answer_file).read_text(encoding="utf-8")
    results = check_answer(reference, answer)
    assert [result.verdict for result in results] == [expected]
