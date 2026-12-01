from __future__ import annotations

import logging
from collections import Counter
from datetime import date, datetime
from decimal import Decimal

from app.rules.flags import evaluate_flags
from app.rules.group import Group, group_rows
from app.rules.models import (
    Batch,
    CalcError,
    FileError,
    Issue,
    Record,
    Severity,
    Status,
)
from app.rules.parse import parse_csv_with_extras
from app.rules.phenoage import bio_age, chrono_age
from app.rules.spec import INDICATORS
from app.rules.validate import validate_row

logger = logging.getLogger("app.pipeline")

_CALC_ISSUE = Issue(
    Severity.INVALID,
    "calc_error",
    None,
    "Không tính được tuổi sinh học từ các giá trị này — cần kiểm tra lại số liệu.",
)


def _build_record(g: Group, today: date) -> Record:
    first = g.rows[0]
    validated = [validate_row(r, today) for r in g.rows]
    measurements = validated[0][0]
    issues: list[Issue] = []
    seen: set[tuple] = set()
    for i in [*g.issues, *(i for _, iss in validated for i in iss)]:
        k = (i.code, i.field, i.message)
        if k not in seen:
            seen.add(k)
            issues.append(i)

    if any(i.severity is Severity.INVALID for i in issues):
        status = Status.CHECK
    elif any(i.severity is Severity.MISSING for i in issues):
        status = Status.MISSING
    else:
        status = Status.READY

    c = first.cells
    rec = Record(
        client_code=g.client_code,
        sample_date=g.sample_date,
        full_name=c.get("full_name", ""),
        phone=c.get("phone", ""),
        dob=c.get("dob", ""),
        sex=c.get("sex", ""),
        line_numbers=sorted(r.line_no for r in g.rows),
        measurements=measurements,
        issues=issues,
        status=status,
        notes=list(g.notes),
    )
    if status is Status.READY:
        try:
            age = chrono_age(date.fromisoformat(rec.dob), date.fromisoformat(rec.sample_date))
            if age < 18 or age > 120:
                shown = f"{age:.1f}".replace(".", ",")
                rec.issues.append(Issue(
                    Severity.INVALID, "age_implausible", "dob",
                    f"Tuổi tính từ ngày sinh ({shown}) bất thường — kiểm tra lại ngày sinh"))
                rec.status = Status.CHECK
                return rec
            rec.bio_age = bio_age(
                {k.key: float(measurements[k.key].value) for k in INDICATORS}, age
            )
            rec.chrono_age = age
            rec.flags = evaluate_flags(
                {k: Decimal(m.value) for k, m in measurements.items()}
            )
        except CalcError:
            rec.issues.append(_CALC_ISSUE)
            rec.status = Status.CHECK
            rec.chrono_age = rec.bio_age = None
            rec.flags = []
    return rec


def process_batch(data: bytes, today: date) -> Batch:
    now = datetime.now()
    try:
        rows, extras = parse_csv_with_extras(data)
    except FileError as e:
        return Batch(imported_at=now, records=[], file_error=str(e))
    records = [_build_record(g, today) for g in group_rows(rows)]
    records.sort(key=lambda r: (r.client_code, r.sample_date, r.line_numbers[0]))
    notes = []
    extras = [x for x in extras if x]
    if extras:
        notes.append(f"Tệp có cột không dùng đến: {', '.join(extras)} — đã bỏ qua.")
    counts = dict(Counter(r.status.name for r in records))
    logger.info("import: %d dòng, %d hồ sơ, %s", len(rows), len(records), counts)
    return Batch(imported_at=now, records=records, notes=notes)
