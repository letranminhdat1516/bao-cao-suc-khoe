"""Mô hình hiển thị báo cáo khách hàng."""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from app.report.fmt import fmt
from app.report import texts_en
from app.report.texts import DISCLAIMER, EXPLANATIONS, NO_FLAGS_TEXT, diff_sentence
from app.rules.models import Record, Status
from app.rules.spec import INDICATORS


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


def build_report_view(rec: Record, lang: str = "vi") -> ReportView:
    """lang 'vi' (default) or 'en'. Numbers use a decimal comma in Vietnamese, a point in English."""
    if rec.status != Status.READY or rec.chrono_age is None or rec.bio_age is None:
        raise ValueError("Hồ sơ chưa sẵn sàng để lập báo cáo")
    en = lang == "en"
    num = (lambda s: s.replace(",", ".")) if en else (lambda s: s)
    bio_text, chrono_text = fmt(rec.bio_age, 1), fmt(rec.chrono_age, 1)
    diff = float(Decimal(bio_text.replace(",", ".")) - Decimal(chrono_text.replace(",", ".")))
    expl = texts_en.EXPLANATIONS if en else EXPLANATIONS
    rows = [ReportRow(texts_en.LABELS[i.key] if en else i.label, num(_value_text(rec.measurements[i.key].value)),
                      i.unit, expl[i.key]) for i in INDICATORS]
    flags = [texts_en.FLAGS.get(f.key, f.message) if en else f.message for f in rec.flags]
    y, m, d = rec.sample_date.split("-")
    return ReportView(
        client_code=rec.client_code,
        full_name=rec.full_name,
        sample_date_text=f"{d}/{m}/{y}",
        chrono_text=num(chrono_text),
        bio_text=num(bio_text),
        diff_text=num(fmt(abs(diff), 1)),
        diff_sentence=(texts_en.diff_sentence if en else diff_sentence)(diff),
        bar_chrono_pct=_pct(rec.chrono_age),
        bar_bio_pct=_pct(rec.bio_age),
        rows=rows,
        talk_points=flags or [texts_en.NO_FLAGS_TEXT if en else NO_FLAGS_TEXT],
        disclaimer=texts_en.DISCLAIMER if en else DISCLAIMER,
    )
