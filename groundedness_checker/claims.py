"""Split plain text into sentence-sized statements."""

import re

_LIST_MARKER = re.compile(r"^\s*(?:[-*•]|\d+[.)])\s+")
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


def split_claims(text: str) -> list[str]:
    """Return statements in order, treating each nonempty line as a boundary."""
    claims = []
    for line in text.splitlines():
        content = _LIST_MARKER.sub("", line).strip()
        claims.extend(part for part in _SENTENCE_END.split(content) if part)
    return claims
