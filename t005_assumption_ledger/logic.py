"""Rule-based extraction logic for Assumption Ledger."""
from __future__ import annotations

import re
from typing import Dict, List

Row = Dict[str, object]

SENTENCE_BOUNDARY_RE = re.compile(r"(?<=[.?!])\s+|\n+")
MODAL_RE = re.compile(r"\b(will|should|likely|expect|assume|think|target)\b", re.IGNORECASE)
NUMERIC_RE = re.compile(
    r"(\b\d+%|\b\d+(?:\s+\w+){0,2}\s*(?:days?|leads?|users?|months?|customers?|signups?|sales|accounts?|clients?|deals?|visits?|installs?|opps?|tickets?|units?))",
    re.IGNORECASE,
)
NORMATIVE_RE = re.compile(r"\b(best|always|never)\b", re.IGNORECASE)
DATE_RE = re.compile(r"\b(by|before)\b[^.]*?\b\d{1,4}\b", re.IGNORECASE)
DATE_WORD_RE = re.compile(
    r"\b(by|before)\s+(jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sept?(?:ember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)(?:\s+\d{1,2})?",
    re.IGNORECASE,
)

HIGH_RISK_RE = re.compile(r"\b(security|SSO|legal|compliance|revenue|churn)\b", re.IGNORECASE)
LOW_RISK_RE = re.compile(r"\b(copy|email|color|CTA)\b", re.IGNORECASE)

METRIC_CONTEXT_RE = re.compile(r"(\d+%|\d+\s*[A-Za-z/%-]+)")

METHOD_KEYWORDS = {
    "email": "email analytics",
    "churn": "cohort analysis",
    "sso": "enterprise pilot feedback",
    "signup": "funnel analytics",
    "signups": "funnel analytics",
    "lead": "CRM tracking",
    "leads": "CRM tracking",
    "revenue": "financial reporting",
    "onboarding": "onboarding metrics review",
    "security": "penetration testing",
}


def sentence_split(text: str) -> List[str]:
    """Split raw text into candidate sentences."""
    if not text:
        return []

    parts = SENTENCE_BOUNDARY_RE.split(text.strip())
    sentences = []
    for part in parts:
        candidate = part.strip()
        if len(candidate) < 6:
            continue
        sentences.append(candidate)
    return sentences


def is_assumption(sentence: str) -> bool:
    """Return True if the sentence looks like an assumption."""
    if not sentence:
        return False
    lowered = sentence.lower()
    if MODAL_RE.search(sentence):
        return True
    if NUMERIC_RE.search(sentence):
        return True
    if NORMATIVE_RE.search(sentence):
        return True
    # Consider forward-looking verbs like "plan" or "forecast"
    if "plan" in lowered or "forecast" in lowered:
        return True
    return False


def confidence_score(sentence: str) -> int:
    """Heuristic confidence score clamped to 10-90."""
    score = 60
    lowered = sentence.lower()
    if re.search(r"\b(think|assume|likely)\b", lowered):
        score -= 20
    if re.search(r"\b(will|should)\b", lowered):
        score -= 10
    if DATE_RE.search(sentence) or DATE_WORD_RE.search(sentence):
        if NUMERIC_RE.search(sentence):
            score += 10
    score = max(10, min(90, score))
    return score


def risk_score(sentence: str) -> int:
    """Heuristic risk score clamped to 1-5."""
    score = 3
    if HIGH_RISK_RE.search(sentence):
        score += 1
    if LOW_RISK_RE.search(sentence):
        score -= 1
    score = max(1, min(5, score))
    return score


def _metric_phrase(sentence: str) -> str | None:
    match = METRIC_CONTEXT_RE.search(sentence)
    if match:
        snippet = match.group(1)
        return snippet.strip()
    keyword_match = re.search(r"\b(growth|adoption|usage|conversion|activation)\b", sentence, re.IGNORECASE)
    if keyword_match:
        return keyword_match.group(0)
    return None


def _deadline_phrase(sentence: str) -> str | None:
    date_match = DATE_RE.search(sentence)
    if date_match:
        return date_match.group(0)
    word_match = DATE_WORD_RE.search(sentence)
    if word_match:
        return word_match.group(0)
    trigger_match = re.search(r"\b(once|after|when)\b[^.]+", sentence, re.IGNORECASE)
    if trigger_match:
        snippet = trigger_match.group(0)
        return snippet.strip()
    return None


def _method_phrase(sentence: str) -> str:
    lowered = sentence.lower()
    for key, method in METHOD_KEYWORDS.items():
        if key in lowered:
            return method
    if "interview" in lowered or "talk" in lowered:
        return "qualitative interviews"
    return "targeted experiment"


def _format_deadline(deadline: str | None) -> str:
    if not deadline:
        return "by next review"
    normalized = deadline.strip()
    lowered = normalized.lower()
    if lowered.startswith("by ") or lowered.startswith("before "):
        return normalized
    if lowered.startswith(("once ", "after ", "when ")):
        return f"by trigger {normalized}"
    return f"by {normalized}"


def make_test(sentence: str) -> str:
    """Create a one-line falsification test description."""
    metric = _metric_phrase(sentence)
    deadline = _deadline_phrase(sentence)
    method = _method_phrase(sentence)

    if not metric:
        return "Run small A/B; success threshold = X."

    threshold = metric
    deadline_text = _format_deadline(deadline)
    return f"Measure {metric} via {method} {deadline_text}; falsified if {threshold} not met."


def build_row(sentence: str) -> Row:
    confidence = confidence_score(sentence)
    risk = risk_score(sentence)
    priority = risk * (100 - confidence) / 100
    return {
        "assumption": sentence.strip(),
        "confidence": confidence,
        "risk": risk,
        "priority": round(priority, 2),
        "test": make_test(sentence),
        "status": "untested",
    }


def extract_rows(text: str) -> List[Row]:
    """Extract structured rows for each assumption-like sentence."""
    sentences = sentence_split(text)
    rows: List[Row] = []
    for sentence in sentences:
        if not is_assumption(sentence):
            continue
        rows.append(build_row(sentence))
    rows.sort(key=lambda item: item["priority"], reverse=True)
    return rows


__all__ = [
    "extract_rows",
    "sentence_split",
    "is_assumption",
    "confidence_score",
    "risk_score",
    "make_test",
]
