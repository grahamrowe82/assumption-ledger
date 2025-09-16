"""Flask entrypoint for the Assumption Ledger prototype."""
from __future__ import annotations

import json
import os
from typing import List, Mapping

from flask import Flask, Response, flash, redirect, render_template, request, url_for

from . import export, logic

try:  # Optional dependency – only needed when API key provided.
    from . import llm  # type: ignore
except Exception:  # pragma: no cover - optional module may fail to import if deps missing.
    llm = None  # type: ignore

try:
    from .schema import validate_or_fallback
except Exception:  # pragma: no cover
    validate_or_fallback = None  # type: ignore

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "assumption-ledger-secret")

MAX_INPUT_CHARS = 2000
LLM_MAX_INPUT_CHARS = 1200
SORT_OPTIONS = {"priority", "risk", "confidence"}


def sort_rows(rows: List[Mapping[str, object]], key: str) -> List[Mapping[str, object]]:
    key = key if key in SORT_OPTIONS else "priority"
    reverse = key != "confidence"
    return sorted(rows, key=lambda row: row.get(key, 0), reverse=reverse)


def prepare_rows(rows: List[Mapping[str, object]]) -> List[Mapping[str, object]]:
    prepared: List[Mapping[str, object]] = []
    for row in rows:
        mutable = dict(row)
        mutable.setdefault("owner", "")
        mutable.setdefault("due", "")
        prepared.append(mutable)
    return prepared


@app.route("/", methods=["GET"])
def index() -> str:
    return render_template(
        "index.html",
        rows=[],
        input_text="",
        sort_option="priority",
        message="",
        used_llm=False,
    )


def _llm_available() -> bool:
    return bool(os.environ.get("OPENAI_API_KEY")) and llm is not None and validate_or_fallback is not None


@app.route("/analyze", methods=["POST"])
def analyze() -> str:
    text = request.form.get("text", "")
    sort_option = request.form.get("sort", "priority")
    sort_option = sort_option if sort_option in SORT_OPTIONS else "priority"
    message = ""
    used_llm = False

    if len(text) > MAX_INPUT_CHARS:
        message = "Trim input (2,000 char limit)."
        rows: List[Mapping[str, object]] = []
    else:
        rows = []
        if _llm_available() and len(text) <= LLM_MAX_INPUT_CHARS:
            try:
                llm_rows = llm.llm_extract(text)
            except Exception as exc:  # pragma: no cover - optional path
                app.logger.debug("LLM extraction failed: %s", exc)
            else:
                validated = validate_or_fallback(llm_rows) if validate_or_fallback else None
                if validated:
                    rows = validated
                    used_llm = True
        if not rows:
            rows = logic.extract_rows(text)
        rows = sort_rows(rows, sort_option)

    prepared_rows = prepare_rows(rows)
    if not prepared_rows and not message:
        message = "No assumptions detected—try using future claims or numbers."

    return render_template(
        "index.html",
        rows=prepared_rows,
        input_text=text,
        sort_option=sort_option,
        message=message,
        used_llm=used_llm,
    )


@app.route("/download.csv", methods=["POST"])
def download_csv() -> Response:
    payload = request.form.get("rows")
    if not payload:
        flash("Nothing to export yet.")
        return redirect(url_for("index"))
    try:
        rows = json.loads(payload)
    except json.JSONDecodeError:
        flash("Unable to export rows right now.")
        return redirect(url_for("index"))
    csv_bytes = export.to_csv(rows)
    return Response(
        csv_bytes,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=assumption-ledger.csv"},
    )


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=int(os.environ.get("PORT", "5000")))
