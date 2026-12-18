#!/usr/bin/env python3
"""A small, deterministic policy-answer checker.

It splits an answer into sentence-like claims and compares the meaningful words
in each claim with each sentence in the reference document.  It is deliberately
simple: useful for a transparent baseline, not a replacement for human review.
"""

from __future__ import annotations

import argparse
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable


# Keep negations: they change the meaning of a policy statement.
STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from",
    "in", "is", "it", "of", "on", "or", "our", "that", "the", "their",
    "this", "to", "we", "with", "you", "your", "within",
}
NEGATIONS = {"not", "no", "never", "cannot", "cant", "won't", "wont"}
NUMBER_RE = re.compile(r"\b\d+(?:\.\d+)?\b")
TOKEN_RE = re.compile(r"\$?\d+(?:\.\d+)?|[a-zA-Z]+(?:'[a-zA-Z]+)?")


@dataclass(frozen=True)
class ClaimVerdict:
    """A verdict for one claim in the submitted answer."""

    claim: str
    verdict: str
    evidence: str | None
    score: float
    reason: str


def _split_statements(text: str) -> list[str]:
    """Split normal prose or bullet lists into short, checkable statements."""
    pieces = re.split(r"(?<=[.!?])\s+|\n+", text.strip())
    return [
        re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", piece).strip()
        for piece in pieces
        if piece.strip()
    ]


def _stem(token: str) -> str:
    """Apply a tiny, predictable normalization without external NLP packages."""
    token = token.lower().replace("'", "")
    replacements = {
        "refundable": "refund",
        "refunded": "refund",
        "refunds": "refund",
        "purchases": "purchase",
        "cards": "card",
        "days": "day",
        "hours": "hour",
        "fees": "fee",
    }
    if token in replacements:
        return replacements[token]
    if token.endswith("ing") and len(token) > 5:
        return token[:-3]
    if token.endswith("ed") and len(token) > 4:
        return token[:-2]
    if token.endswith("s") and len(token) > 4:
        return token[:-1]
    return token


def _terms(text: str) -> set[str]:
    return {
        _stem(token)
        for token in TOKEN_RE.findall(text)
        if _stem(token) not in STOP_WORDS
    }


def _numbers(text: str) -> set[str]:
    return set(NUMBER_RE.findall(text))


def _has_negation(text: str) -> bool:
    return bool(_terms(text) & NEGATIONS)


def _best_evidence(claim: str, reference_sentences: Iterable[str]) -> tuple[str | None, float]:
    """Return the reference sentence that covers the greatest share of a claim."""
    claim_terms = _terms(claim)
    if not claim_terms:
        return None, 0.0

    best_sentence: str | None = None
    best_score = 0.0
    for sentence in reference_sentences:
        sentence_terms = _terms(sentence)
        if not sentence_terms:
            continue
        # Coverage asks: how much of this particular answer claim is present?
        score = len(claim_terms & sentence_terms) / len(claim_terms)
        if score > best_score:
            best_sentence, best_score = sentence, score
    return best_sentence, best_score


def check_answer(reference_text: str, answer_text: str) -> list[ClaimVerdict]:
    """Classify every claim in *answer_text* against *reference_text*.

    Verdicts are ``supported``, ``not_supported``, or ``contradicted``.
    A contradiction is still unsupported, but is called out when the closest
    evidence has the same topic and conflicts on a number or negation.
    """
    reference_sentences = _split_statements(reference_text)
    if not reference_sentences:
        raise ValueError("Reference text must contain at least one statement.")

    results: list[ClaimVerdict] = []
    for claim in _split_statements(answer_text):
        evidence, score = _best_evidence(claim, reference_sentences)
        if evidence is None or score < 0.65:
            results.append(
                ClaimVerdict(
                    claim=claim,
                    verdict="not_supported",
                    evidence=evidence if score >= 0.25 else None,
                    score=round(score, 2),
                    reason="The reference does not cover enough of this claim.",
                )
            )
            continue

        claim_numbers, evidence_numbers = _numbers(claim), _numbers(evidence)
        numbers_conflict = bool(claim_numbers and evidence_numbers and claim_numbers != evidence_numbers)
        negation_conflict = _has_negation(claim) != _has_negation(evidence)
        if numbers_conflict or negation_conflict:
            results.append(
                ClaimVerdict(
                    claim=claim,
                    verdict="contradicted",
                    evidence=evidence,
                    score=round(score, 2),
                    reason="The closest policy statement conflicts on a number or negation.",
                )
            )
        else:
            results.append(
                ClaimVerdict(
                    claim=claim,
                    verdict="supported",
                    evidence=evidence,
                    score=round(score, 2),
                    reason="The reference covers the main terms in this claim.",
                )
            )
    return results


def _format_human(verdicts: list[ClaimVerdict]) -> str:
    lines: list[str] = []
    for item in verdicts:
        lines.extend(
            [
                f"{item.verdict.upper()}: {item.claim}",
                f"  Evidence: {item.evidence or 'No close evidence found'}",
                f"  Why: {item.reason} (match: {item.score:.0%})",
            ]
        )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Check whether each sentence in an AI answer is supported by a reference document."
    )
    parser.add_argument("reference", type=Path, help="Path to the policy/reference text file")
    parser.add_argument("answer", type=Path, help="Path to the AI answer text file")
    parser.add_argument("--json", action="store_true", help="Print machine-readable JSON")
    args = parser.parse_args()

    verdicts = check_answer(
        args.reference.read_text(encoding="utf-8"),
        args.answer.read_text(encoding="utf-8"),
    )
    if args.json:
        print(json.dumps([asdict(item) for item in verdicts], indent=2))
    else:
        print(_format_human(verdicts))


if __name__ == "__main__":
    main()
