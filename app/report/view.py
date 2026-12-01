"""Mô hình hiển thị báo cáo khách hàng."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import ROUND_HALF_UP, Decimal

from app.report.texts import DISCLAIMER, EXPLANATIONS, NO_FLAGS_TEXT, diff_sentence
from app.rules.models import Record, Status
from app.rules.spec import INDICATORS


def fmt(x: float | Decimal, nd: int) -> str:
    q = Decimal(str(x)).quantize(Decimal(1).scaleb(-nd), ROUND_HALF_UP)
    return str(q).replace(".", ",")


def _value_text(v: Decimal) -> str:
    s = fmt(v, 2)
    if "," in s:
        s = s.rstrip("0").rstrip(",")
    return s


@dataclass
class ReportRow:
    label: str
    value_text: str
    unit: str
    explanation: str


@dataclass
class ReportView:
    client_code: str
    full_name: str
    sample_date_text: str
    chrono_text: str
    bio_text: str
    diff_text: str
    diff_sentence: str
    bar_chrono_pct: float
    bar_bio_pct: float
    rows: list[ReportRow]
    talk_points: list[str]
    disclaimer: str


def _pct(age: float) -> float:
    return max(0.0, min(100.0, age))


def build_report_view(rec: Record) -> ReportView:
    if rec.status != Status.READY or rec.chrono_age is None or rec.bio_age is None:
        raise ValueError("Hồ sơ chưa sẵn sàng để lập báo cáo")
    diff = rec.bio_age - rec.chrono_age
    rows = [ReportRow(i.label, _value_text(rec.measurements[i.key].value), i.unit,
                      EXPLANATIONS[i.key]) for i in INDICATORS]
    y, m, d = rec.sample_date.split("-")
    return ReportView(
        client_code=rec.client_code,
        full_name=rec.full_name,
        sample_date_text=f"{d}/{m}/{y}",
        chrono_text=fmt(rec.chrono_age, 1),
        bio_text=fmt(rec.bio_age, 1),
        diff_text=fmt(abs(diff), 1),
        diff_sentence=diff_sentence(diff),
        bar_chrono_pct=_pct(rec.chrono_age),
        bar_bio_pct=_pct(rec.bio_age),
        rows=rows,
        talk_points=[f.message for f in rec.flags] or [NO_FLAGS_TEXT],
        disclaimer=DISCLAIMER,
    )
