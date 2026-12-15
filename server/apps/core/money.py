"""Money helpers. All money is stored as integer paise (INR)."""

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

PAISE_PER_RUPEE = 100


def rupees_to_paise(amount) -> int:
    """Convert a rupee amount (Decimal/str/int) to integer paise."""
    if amount is None:
        raise ValueError("amount is required")
    try:
        dec = Decimal(str(amount))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise ValueError("amount must be a valid numeric value") from exc
    if not dec.is_finite():
        raise ValueError("amount must be a finite number")
    paise = (dec * PAISE_PER_RUPEE).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    return int(paise)


def paise_to_rupees(paise: int) -> Decimal:
    if paise is None:
        raise ValueError("paise is required")
    if not isinstance(paise, int) or isinstance(paise, bool):
        raise ValueError("paise must be an integer")
    if paise < 0:
        raise ValueError("paise must not be negative")
    return (Decimal(paise) / PAISE_PER_RUPEE).quantize(Decimal("0.01"))


def format_inr_paise(paise: int) -> str:
    return f"INR {paise_to_rupees(paise):.2f}"
