from dataclasses import dataclass
from decimal import ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_UP, Decimal

MODES = {"up": ROUND_CEILING, "down": ROUND_FLOOR, "nearest": ROUND_HALF_UP}


@dataclass(frozen=True)
class Rounding:
    step: int = 1000          # گام رند
    mode: str = "nearest"     # up | down | nearest
    ending: int = 0           # مثلا step=10000 و ending=9000

    def __post_init__(self):
        if self.step <= 0 or not 0 <= self.ending < self.step or self.mode not in MODES:
            raise ValueError("تنظیمات رند نامعتبر است")

    def apply(self, value: Decimal) -> Decimal:
        units = ((value - self.ending) / self.step).quantize(Decimal(1), MODES[self.mode])
        return units * self.step + self.ending


@dataclass(frozen=True)
class Change:
    kind: str       # percent | amount | fixed
    value: Decimal  # برای کاهش عدد منفی


@dataclass(frozen=True)
class Result:
    old: Decimal
    new: Decimal
    warning: str = ""


def calculate(old: Decimal, change: Change, rounding: Rounding, max_percent: int = 50) -> Result:
    if old <= 0:
        return Result(old, old, "قیمت صفر؛ تغییر نکرد")
    if change.kind == "percent":
        raw = old * (1 + change.value / 100)
    elif change.kind == "amount":
        raw = old + change.value
    elif change.kind == "fixed":
        raw = change.value
    else:
        raise ValueError("نوع تغییر ناشناخته است")

    new = rounding.apply(raw)
    if new <= 0:
        return Result(old, old, "نتیجه صفر یا منفی؛ تغییر نکرد")
    warning = ""
    if (raw > old and new <= old) or (raw < old and new >= old):
        warning = "رند، تغییر را خنثی یا معکوس کرد"
    elif abs(new - old) * 100 > old * max_percent:
        warning = "تغییر غیرعادی"
    return Result(old, new, warning)
