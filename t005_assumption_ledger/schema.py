"""Pydantic validation for rows returned by LLM extraction."""
from __future__ import annotations

from typing import Any, Dict, Iterable, List, Optional

from pydantic import BaseModel, Field, ValidationError, root_validator


class AssumptionRow(BaseModel):
    assumption: str
    confidence: int = Field(ge=10, le=90)
    risk: int = Field(ge=1, le=5)
    priority: float
    test: str
    status: str
    owner: Optional[str] = ""
    due: Optional[str] = ""

    @root_validator(pre=True)
    def ensure_status(cls, values: Dict[str, Any]) -> Dict[str, Any]:
        # Force default status to "untested" if absent.
        values.setdefault("status", "untested")
        return values


def validate_or_fallback(rows: Iterable[Dict[str, Any]]) -> Optional[List[Dict[str, Any]]]:
    """Validate rows and return a normalised list, or None if validation fails."""
    try:
        validated = [AssumptionRow(**row).model_dump() for row in rows]
    except (ValidationError, TypeError):
        return None
    return validated


__all__ = ["validate_or_fallback", "AssumptionRow"]
