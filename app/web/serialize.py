"""Batch <-> JSON-safe dict, so a batch can be stored in PostgreSQL (jsonb) and read back unchanged.

Decimal values travel as strings, so no precision is lost.
"""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from app.rules.models import Batch, Flag, Issue, Measurement, Record, Severity, Status


def batch_to_dict(b: Batch) -> dict:
    return {
        "imported_at": b.imported_at.isoformat(),
        "file_error": b.file_error,
        "notes": list(b.notes),
        "records": [_record_to_dict(r) for r in b.records],
    }


def batch_from_dict(d: dict) -> Batch:
    return Batch(
        imported_at=datetime.fromisoformat(d["imported_at"]),
        records=[_record_from_dict(r) for r in d["records"]],
        file_error=d.get("file_error"),
        notes=list(d.get("notes", [])),
    )


def _record_to_dict(r: Record) -> dict:
    return {
        "client_code": r.client_code, "sample_date": r.sample_date, "full_name": r.full_name,
        "phone": r.phone, "dob": r.dob, "sex": r.sex, "line_numbers": list(r.line_numbers),
        "measurements": {k: {"key": m.key, "raw_value": m.raw_value, "raw_unit": m.raw_unit,
                             "value": str(m.value), "unit": m.unit} for k, m in r.measurements.items()},
        "issues": [{"severity": i.severity.value, "code": i.code, "field": i.field, "message": i.message}
                   for i in r.issues],
        "status": r.status.name, "chrono_age": r.chrono_age, "bio_age": r.bio_age,
        "flags": [{"key": f.key, "message": f.message} for f in r.flags],
        "notes": list(r.notes), "approved": r.approved,
    }


def _record_from_dict(d: dict) -> Record:
    return Record(
        client_code=d["client_code"], sample_date=d["sample_date"], full_name=d["full_name"],
        phone=d["phone"], dob=d["dob"], sex=d["sex"], line_numbers=list(d["line_numbers"]),
        measurements={k: Measurement(m["key"], m["raw_value"], m["raw_unit"], Decimal(m["value"]), m["unit"])
                      for k, m in d["measurements"].items()},
        issues=[Issue(Severity(i["severity"]), i["code"], i["field"], i["message"]) for i in d["issues"]],
        status=Status[d["status"]], chrono_age=d["chrono_age"], bio_age=d["bio_age"],
        flags=[Flag(f["key"], f["message"]) for f in d["flags"]],
        notes=list(d["notes"]), approved=bool(d.get("approved", False)),
    )
