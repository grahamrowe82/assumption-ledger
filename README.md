# Assumption Ledger (T-005)

Small Flask prototype that turns planning notes into a falsifiability-first assumption ledger. Paste text, extract assumptions with rule-based heuristics (and optional LLM assist), then sort, annotate owners/due dates, and export the current table to CSV.

## Running locally

```bash
export FLASK_APP=t005_assumption_ledger.app
flask run
```

The baseline heuristic extractor works without any external services. To opt-in to LLM assistance, set `OPENAI_API_KEY` (and optionally `ASSUMPTION_LEDGER_MODEL`). Inputs longer than 1,200 characters automatically fall back to heuristics even when the key is present.

## Features

- Sentence splitter, assumption detector, confidence/risk scoring, and falsification test generator in `logic.py`.
- Optional LLM-backed extractor with schema validation fallback in `llm.py` and `schema.py`.
- Single page UI with textarea, sort controls, editable Owner/Due columns, and CSV export matching the visible table.

Input is capped at 2,000 characters and nothing is stored beyond the request lifecycle.
