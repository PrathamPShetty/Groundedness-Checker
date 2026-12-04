"""Compare each answer claim with individual policy statements."""

import re
from dataclasses import dataclass
from enum import StrEnum

from .claims import split_claims

_PARTIAL_THRESHOLD = 0.6
_NUMBER = re.compile(r"(?<!\w)\d+(?:\.\d+)?(?!\w)")
_WORD = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)*|\d+(?:\.\d+)?|%", re.UNICODE)


class Verdict(StrEnum):
    SUPPORTED = "SUPPORTED"
    NOT_SUPPORTED = "NOT_SUPPORTED"
    PARTIALLY_SUPPORTED = "PARTIALLY_SUPPORTED"


@dataclass(frozen=True)
class ClaimResult:
    claim: str
    verdict: Verdict
    explanation: str
    evidence: str | None = None


def _normalize(text: str) -> str:
    return " ".join(text.casefold().split()).rstrip(".!?")


def _check_claim(claim: str, policy: list[tuple[str, str, set[str]]]) -> ClaimResult:
    normalized = _normalize(claim)
    claim_words = set(_WORD.findall(normalized))
    best_score = 0.0
    best_evidence = None
    best_words: set[str] = set()
    numeric_conflict = None
    numbers = _NUMBER.findall(normalized)

    for excerpt, statement, words in policy:
        if normalized == statement and claim_words:
            return ClaimResult(
                claim, Verdict.SUPPORTED, "Matches a policy statement after normalization.", excerpt
            )

        if numbers and _NUMBER.sub("#", normalized) == _NUMBER.sub("#", statement):
            numeric_conflict = excerpt

        shared = claim_words & words
        score = len(shared) / len(claim_words | words) if shared else 0.0
        if len(shared) >= 2 and score > best_score:
            best_score, best_evidence, best_words = score, excerpt, words

    if numeric_conflict is not None:
        return ClaimResult(
            claim, Verdict.NOT_SUPPORTED,
            "The policy uses different numbers in an otherwise matching statement.",
            numeric_conflict,
        )

    if best_score >= _PARTIAL_THRESHOLD:
        unmatched = ", ".join(sorted(claim_words - best_words))
        explanation = (
            f"The closest policy statement overlaps with the claim. Unmatched claim terms: {unmatched}."
            if unmatched
            else "The closest policy statement shares the claim's terms, but the full wording differs."
        )
        return ClaimResult(claim, Verdict.PARTIALLY_SUPPORTED, explanation, best_evidence)

    return ClaimResult(claim, Verdict.NOT_SUPPORTED, "No policy statement had enough matching wording.")


def check_answer(reference: str, answer: str) -> list[ClaimResult]:
    """Return one textual-evidence verdict per claim in answer order."""
    policy = []
    for excerpt in split_claims(reference):
        normalized = _normalize(excerpt)
        policy.append((excerpt, normalized, set(_WORD.findall(normalized))))
    return [_check_claim(claim, policy) for claim in split_claims(answer)]
