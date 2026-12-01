from __future__ import annotations

import operator
from collections.abc import Mapping
from decimal import Decimal

from app.rules.models import Flag
from app.rules.spec import INDICATORS

_OPS = {"lt": operator.lt, "ge": operator.ge, "gt": operator.gt}


def evaluate_flags(values: Mapping[str, Decimal]) -> list[Flag]:
    out: list[Flag] = []
    for ind in INDICATORS:
        if ind.flag_op is None or ind.key not in values:
            continue
        if _OPS[ind.flag_op](values[ind.key], ind.flag_at):
            out.append(Flag(ind.key, ind.flag_message))
    return out
