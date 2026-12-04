"""Command-line entry point for checking two UTF-8 text files."""

import argparse
import json
from pathlib import Path

from .checker import check_answer
from .claims import split_claims


def _read_text(path: Path) -> str:
    text = path.read_text(encoding="utf-8-sig")
    if not split_claims(text):
        raise ValueError(f"{path} has no statements")
    return text


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check answer claims against a plain-text policy.")
    parser.add_argument("--reference", required=True, type=Path, help="UTF-8 policy file")
    parser.add_argument("--answer", required=True, type=Path, help="UTF-8 answer file")
    parser.add_argument(
        "--json", action="store_true", help="emit results as a JSON array instead of text"
    )
    args = parser.parse_args(argv)

    try:
        reference = _read_text(args.reference)
        answer = _read_text(args.answer)
    except (OSError, ValueError) as error:
        parser.error(str(error))

    results = check_answer(reference, answer)

    if args.json:
        payload = [
            {
                "claim": result.claim,
                "verdict": result.verdict.value,
                "explanation": result.explanation,
                "evidence": result.evidence,
            }
            for result in results
        ]
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    for index, result in enumerate(results, start=1):
        print(f"{index}. [{result.verdict}] {result.claim}")
        print(f"   {result.explanation}")
        if result.evidence:
            print(f"   Evidence: {result.evidence}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
