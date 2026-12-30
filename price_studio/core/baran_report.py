"""Read the Baran product list report (xls, xlsx or csv)."""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

# zero-based columns
PRICE, GROUP, UNIT, NAME, CODE = 8, 9, 10, 11, 13
HEADERS = {PRICE: "قیمت", GROUP: "گروه کالا", NAME: "نام کالا", CODE: "کد کالا"}


@dataclass(frozen=True)
class Product:
    code: str
    name: str
    group: str
    unit: str
    price: Decimal


def _text(value) -> str:
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value).strip()


def _price(value, row: int) -> Decimal:
    try:
        price = Decimal(str(value).replace(",", "").replace("٬", "").strip())
    except InvalidOperation:
        raise ValueError(f"قیمت نامعتبر در سطر {row}") from None
    if not price.is_finite() or price < 0:
        raise ValueError(f"قیمت نامعتبر در سطر {row}")
    return price


def read_report(path: str) -> list[Product]:
    from .formats import read_rows  # local import avoids a cycle

    products, seen, total, header_found = [], set(), None, False
    for number, row in enumerate(read_rows(path), start=1):
        row = list(row) + [""] * (CODE + 1 - len(row))
        if row[GROUP] == "جمع کل":
            total = _price(row[PRICE], number)
        elif row[CODE] == HEADERS[CODE]:
            if any(row[c] != title for c, title in HEADERS.items()):
                raise ValueError("ستون‌های گزارش تغییر کرده‌اند")
            header_found = True
        elif header_found and _text(row[CODE]):
            code = _text(row[CODE])
            if code in seen:
                raise ValueError(f"کد تکراری: {code}")
            seen.add(code)
            products.append(Product(code, str(row[NAME]), str(row[GROUP]), str(row[UNIT]),
                                    _price(row[PRICE], number)))
    # integrity check: nothing was skipped or misread
    if total is None or sum(p.price for p in products) != total:
        raise ValueError("جمع قیمت‌ها با «جمع کل» گزارش برابر نیست")
    return products