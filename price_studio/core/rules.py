"""Turn user input into a pricing rule. No Qt here, so it is fully testable."""
from decimal import Decimal

from .pricing import Change, Rounding


def build_rule(kind, direction, amount: Decimal, step, mode, ending):
    """Return (Change, Rounding), None for an empty rule, or raise ValueError.

    The amount is always positive; the sign comes only from the +/- buttons.
    """
    if not amount:
        return None
    if amount < 0:
        raise ValueError("مقدار نباید منفی باشد")
    if kind != "fixed":
        if direction not in (1, -1):
            raise ValueError("اول «افزایش» یا «کاهش» را انتخاب کنید")
        if kind == "percent" and direction < 0 and amount >= 100:
            raise ValueError("کاهش باید کمتر از ۱۰۰٪ باشد")
        amount *= direction
    if ending >= step:
        raise ValueError("«پایان» باید کوچک‌تر از «گام رند» باشد")
    return Change(kind, amount), Rounding(step, mode, ending)
