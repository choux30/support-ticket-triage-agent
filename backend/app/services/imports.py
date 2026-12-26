import csv
import io
import json

from fastapi import HTTPException

from app.engine.redaction import clean
from app.models import J, record
from app.schemas import ImportRequest, Ticket

from .intake import ingest


def process(conn, request: ImportRequest):
    try:
        rows = (
            json.loads(request.data)
            if request.format == "json"
            else list(csv.DictReader(io.StringIO(request.data), strict=True))
        )
        if (
            not isinstance(rows, list)
            or not 1 <= len(rows) <= 2000
            or not all(isinstance(r, dict) for r in rows)
        ):
            raise ValueError()
    except (ValueError, csv.Error, RecursionError):
        raise HTTPException(422, "Use a CSV or JSON array with 1 to 2,000 rows.") from None
    columns = {k: request.mapping.get(k, k) for k in Ticket.model_fields}
    missing = [k for k in ("subject", "body", "created_at") if columns[k] not in rows[0]]
    if missing:
        raise HTTPException(422, "Map these columns: " + ", ".join(missing))
    valid = []
    errors = []
    for i, row in enumerate(rows, 1):
        try:
            valid.append(
                Ticket.model_validate(
                    {
                        k: row[col]
                        for k, col in columns.items()
                        if col in row and row[col] not in (None, "")
                    }
                )
            )
        except ValueError:
            errors.append(
                dict(
                    row=i,
                    reason="Check text, timestamp with timezone, channel, tier and reference.",
                )
            )
    summary = dict(rows=len(rows), valid=len(valid), errors=errors)
    if request.commit:
        summary.update(ingest(conn, valid, "import"))
        conn.execute("INSERT INTO import_history(summary) VALUES(%s)", (J(summary),))
        record(conn, "import", added=summary["added"], skipped=summary["skipped"])
    return dict(**summary, preview=[clean(t) for t in valid])
