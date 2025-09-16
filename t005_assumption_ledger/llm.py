"""Optional LLM-assisted extractor for Assumption Ledger."""
from __future__ import annotations

import json
import os
from typing import Any, Dict, List

LLM_MODEL = os.environ.get("ASSUMPTION_LEDGER_MODEL", "gpt-4o-mini")
API_URL = os.environ.get("ASSUMPTION_LEDGER_API_URL", "https://api.openai.com/v1/chat/completions")


class LLMError(RuntimeError):
    """Raised when an LLM call fails."""


def _build_payload(text: str) -> Dict[str, Any]:
    system_prompt = (
        "You extract assumption statements from planning notes. "
        "Return a JSON object with a 'rows' array. Each row must include the keys "
        "assumption, confidence, risk, priority, test, status. Confidence is an integer 10-90, "
        "risk an integer 1-5, priority a float, status is 'untested'. Tests should be one line."
    )
    return {
        "model": LLM_MODEL,
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": text},
        ],
        "max_tokens": 800,
    }


def _post(payload: Dict[str, Any]) -> Dict[str, Any]:
    try:
        import requests
    except ImportError as exc:  # pragma: no cover - requests is expected but optional.
        raise LLMError("requests package is required for LLM extraction") from exc

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise LLMError("OPENAI_API_KEY not configured")

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    response = requests.post(API_URL, json=payload, headers=headers, timeout=20)
    if response.status_code >= 400:
        raise LLMError(f"LLM request failed: {response.status_code} {response.text}")
    try:
        return response.json()
    except json.JSONDecodeError as exc:  # pragma: no cover
        raise LLMError("Invalid JSON from LLM") from exc


def _parse_rows(data: Dict[str, Any]) -> List[Dict[str, Any]]:
    try:
        message = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise LLMError("Unexpected response structure from LLM") from exc
    try:
        parsed = json.loads(message)
    except json.JSONDecodeError as exc:
        raise LLMError("LLM response was not valid JSON") from exc
    if isinstance(parsed, dict) and "rows" in parsed:
        rows = parsed["rows"]
    else:
        rows = parsed
    if not isinstance(rows, list):
        raise LLMError("LLM response did not contain a list of rows")
    return rows


def llm_extract(text: str) -> List[Dict[str, Any]]:
    """Call the configured LLM to extract assumptions from text."""
    payload = _build_payload(text)
    data = _post(payload)
    return _parse_rows(data)


__all__ = ["llm_extract", "LLMError"]
