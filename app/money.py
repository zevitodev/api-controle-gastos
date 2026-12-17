"""Money is stored as integer cents in MongoDB so sums are always exact (no float rounding)."""

from decimal import Decimal

_CENT = Decimal("0.01")


def to_cents(amount: Decimal) -> int:
    return int((amount * 100).to_integral_value())


def from_cents(cents: int) -> Decimal:
    return (Decimal(cents) / 100).quantize(_CENT)
