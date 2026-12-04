# Groundedness Checker

A small, deterministic tool that checks whether the claims in an AI-generated answer are
**grounded** in a reference policy document. It splits the answer into individual claims
and, for each one, returns a verdict with a plain-language explanation:

- `SUPPORTED` — the claim matches a policy statement.
- `PARTIALLY_SUPPORTED` — the claim overlaps a policy statement but adds or changes
  wording.
- `NOT_SUPPORTED` — no policy statement backs the claim (or a number conflicts).

## How it works

The checker is **purely lexical**. It does *not* understand meaning. For each claim it:

1. **Splits** the answer into statements — one per line, further split on sentence
   boundaries (`.`, `!`, `?`), with leading list markers (`-`, `*`, `•`, `1.`, `2)`)
   removed.
2. **Normalizes** text by case-folding, collapsing whitespace, and dropping trailing
   punctuation, then tokenizes into words, numbers, and `%`.
3. **Compares** each claim against each policy statement:
   - Identical after normalization → `SUPPORTED`.
   - Same wording but a different number (e.g. `30` vs `60` days) → `NOT_SUPPORTED`,
     flagged as a numeric conflict.
   - Otherwise the best token-overlap score (Jaccard: shared ÷ combined word count) is
     taken. `≥ 0.6` → `PARTIALLY_SUPPORTED`; below that → `NOT_SUPPORTED`.

This is a text-matching heuristic, not semantic verification — see
[Limitations](#limitations).

> **Why no Pydantic?** The spec allows Pydantic "if useful." The only value object here
> is a four-field result, so the standard library's `dataclass` and `StrEnum` cover it
> with zero runtime dependencies. The tool needs nothing beyond the Python standard
> library; `pytest` is required only to run the tests.

## Installation

Requires **Python 3.11+** (uses `enum.StrEnum`).

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt   # pytest, for the test suite
```

## Usage

One command, pointing at two UTF-8 text files:

```bash
python -m groundedness_checker --reference examples/policy.txt --answer examples/supported.txt
```

Add `--json` for machine-readable output:

```bash
python -m groundedness_checker --reference examples/policy.txt --answer examples/supported.txt --json
```

```json
[
  {
    "claim": "Managers must approve international travel before booking.",
    "verdict": "SUPPORTED",
    "explanation": "Matches a policy statement after normalization.",
    "evidence": "Managers must approve international travel before booking."
  }
]
```

## Examples

All three use the shared reference `examples/policy.txt`:

```
Employees may submit travel expenses within 30 days of returning.
Managers must approve international travel before booking.
```

| Answer file                      | Verdict               | Why                                                   |
| -------------------------------- | --------------------- | ----------------------------------------------------- |
| `examples/supported.txt`         | `SUPPORTED`           | Matches the second policy statement exactly.          |
| `examples/partially_supported.txt` | `PARTIALLY_SUPPORTED` | Restates a policy rule but adds "and reimburse airfare." |
| `examples/unsupported.txt`       | `NOT_SUPPORTED`       | Same wording as the policy but says 60 days, not 30.  |

For example:

```text
$ python -m groundedness_checker --reference examples/policy.txt --answer examples/partially_supported.txt
1. [PARTIALLY_SUPPORTED] Managers must approve international travel before booking and reimburse airfare.
   The closest policy statement overlaps with the claim. Unmatched claim terms: airfare, and, reimburse.
   Evidence: Managers must approve international travel before booking.
```

## Running the tests

```bash
pytest
```

The suite covers claim splitting, each verdict path (including normalization and numeric
conflicts), the guarantee of one explained verdict per claim, and the CLI (text + JSON
output and input-error handling).

## Project structure

```
groundedness_checker/
  claims.py       # split text into claim-sized statements
  checker.py      # normalize, match, and assign a verdict per claim
  __main__.py     # CLI entry point (python -m groundedness_checker)
examples/         # policy.txt + one answer file per verdict
tests/            # pytest suite
conftest.py       # puts the repo root on sys.path for pytest
```

## Limitations

The approach is deliberately simple and transparent, which means it is easy to fool:

- **Lexical only — no meaning.** It matches shared words, not sense. A correctly
  *paraphrased* claim (different words, same meaning) can read as `NOT_SUPPORTED`, while
  text that shares words but says the opposite can read as `SUPPORTED`.
- **Negation-blind.** "Managers must **not** approve international travel" shares almost
  every word with the policy and would be mislabeled `SUPPORTED`/`PARTIALLY_SUPPORTED`.
- **Statement-local.** Each claim is compared against policy statements one at a time. A
  claim that is only justified by *combining* several statements is not recognized.
- **Narrow numeric check.** A differing number is flagged only when the surrounding
  wording is otherwise identical; a number inside a reworded sentence is not checked.
- **Heuristic thresholds.** The `SUPPORTED` (exact match) and `PARTIALLY_SUPPORTED`
  (Jaccard ≥ 0.6) cut-offs are hand-picked, not calibrated against data.
- **No stemming or synonyms.** "approve", "approves", and "approval" count as different
  tokens. Short claims (fewer than two shared content words) can never exceed
  `NOT_SUPPORTED` except by an exact match.
- **English / whitespace tokenization.** Not tuned for other languages or rich
  formatting (tables, markup).

For higher-fidelity groundedness checking you would need semantic methods (e.g.
embeddings or a natural-language-inference model), which are out of scope here by design.
