from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal


def fmt(x: float | Decimal, nd: int) -> str:
    """Làm tròn half-up trên giá trị gốc, dấu phẩy thập phân."""
    q = Decimal(str(x)).quantize(Decimal(1).scaleb(-nd), ROUND_HALF_UP)
    return str(q).replace(".", ",")
