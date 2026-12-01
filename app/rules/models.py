from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from enum import Enum


class Status(str, Enum):
    READY = "Sẵn sàng"
    MISSING = "Thiếu dữ liệu"
    CHECK = "Cần kiểm tra lại"


class Severity(Enum):
    MISSING = "missing"
    INVALID = "invalid"


@dataclass(frozen=True)
class Issue:
    severity: Severity
    code: str
    field: str | None
    message: str


@dataclass(frozen=True)
class Measurement:
    key: str
    raw_value: str
    raw_unit: str
    value: Decimal
    unit: str


@dataclass(frozen=True)
class Flag:
    key: str
    message: str


@dataclass(frozen=True)
class RawRow:
    line_no: int
    cells: dict[str, str]
    shape_error: str | None = None


@dataclass
class Record:
    client_code: str
    sample_date: str
    full_name: str
    phone: str
    dob: str
    sex: str
    line_numbers: list[int]
    measurements: dict[str, Measurement]
    issues: list[Issue]
    status: Status
    chrono_age: float | None = None
    bio_age: float | None = None
    flags: list[Flag] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    approved: bool = False


@dataclass
class Batch:
    imported_at: datetime
    records: list[Record]
    file_error: str | None = None
    notes: list[str] = field(default_factory=list)


class FileError(Exception):
    """Lỗi cấp tệp; thông điệp bằng tiếng Việt."""


class CalcError(Exception):
    """Lỗi khi tính tuổi sinh học."""
