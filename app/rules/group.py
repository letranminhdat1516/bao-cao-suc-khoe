from __future__ import annotations

from dataclasses import dataclass, field

from app.rules.models import Issue, RawRow, Severity

_NAME = "full_name"
_PHONE = "phone"
_IDENTITY_CHECK = ("full_name", "dob", "sex")


@dataclass
class Group:
    client_code: str
    sample_date: str
    rows: list[RawRow]
    issues: list[Issue] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def _lines(rows: list[RawRow]) -> str:
    return ", ".join(str(r.line_no) for r in rows)


def _dedupe(rows: list[RawRow]) -> tuple[list[RawRow], list[str]]:
    buckets: dict[tuple, list[RawRow]] = {}
    for r in rows:
        buckets.setdefault(tuple(sorted(r.cells.items())), []).append(r)
    notes = [
        f"Có {len(b)} dòng trùng y hệt trong tệp (dòng {_lines(b)}) — đã gộp."
        for b in buckets.values()
        if len(b) > 1
    ]
    return [b[0] for b in buckets.values()], notes


def _conflict_issue(rows: list[RawRow]) -> Issue:
    parts: list[str] = []
    for col in rows[0].cells:
        values = [r.cells[col] for r in rows]
        if len(set(values)) < 2:
            continue
        if col == _NAME:
            parts.append("họ tên khác nhau")
        elif col == _PHONE:
            parts.append("số điện thoại khác nhau")
        else:
            parts.append(f"{col} " + " / ".join(values))
    msg = (
        f"Có {len(rows)} dòng cho cùng mã và ngày nhưng số liệu khác nhau: "
        f"{'; '.join(parts)} (dòng {_lines(rows)})"
    )
    return Issue(Severity.INVALID, "duplicate_conflict", None, msg)


def group_rows(rows: list[RawRow]) -> list[Group]:
    order: list[Group] = []
    by_key: dict[tuple[str, str], list[RawRow]] = {}
    key_pos: dict[tuple[str, str], int] = {}
    for r in rows:
        if r.shape_error is not None:
            order.append(Group(r.cells.get("client_code", "").strip(), "", [r]))
            continue
        if not r.cells["client_code"].strip():
            order.append(Group("", r.cells["sample_date"], [r]))
            continue
        key = (r.cells["client_code"], r.cells["sample_date"])
        if key not in by_key:
            by_key[key] = []
            key_pos[key] = len(order)
            order.append(Group(key[0], key[1], []))
        by_key[key].append(r)

    for key, members in by_key.items():
        g = order[key_pos[key]]
        g.rows, g.notes = _dedupe(members)
        if len(g.rows) > 1:
            g.issues.append(_conflict_issue(g.rows))

    by_client: dict[str, list[Group]] = {}
    for g in order:
        if g.client_code and g.rows[0].shape_error is None:
            by_client.setdefault(g.client_code, []).append(g)
    for code, groups in by_client.items():
        idents = {
            tuple(r.cells[c] for c in _IDENTITY_CHECK) for g in groups for r in g.rows
        }
        if len(idents) > 1:
            issue = Issue(
                Severity.INVALID,
                "identity_conflict",
                None,
                f"Mã khách {code} có thông tin cá nhân (họ tên/ngày sinh/giới) khác nhau giữa các dòng",
            )
            for g in groups:
                g.issues.append(issue)
    return order
