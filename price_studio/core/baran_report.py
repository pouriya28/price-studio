"""خواندن گزارش «لیست کالاها»ی باران (xls)."""
from dataclasses import dataclass
from decimal import Decimal

import xlrd

# شماره ستون‌ها (از صفر) در گزارش باران
STOCK, FINAL, PRICE, GROUP, UNIT, NAME, CODE = 1, 3, 8, 9, 10, 11, 13
HEADERS = {PRICE: "قیمت", GROUP: "گروه کالا", NAME: "نام کالا", CODE: "کد کالا"}


@dataclass(frozen=True)
class Product:
    code: str
    name: str
    group: str
    unit: str
    price: Decimal


def read_report(path: str) -> list[Product]:
    sheet = xlrd.open_workbook(path).sheet_by_index(0)
    products, seen, total, header_found = [], set(), None, False
    for r in range(sheet.nrows):
        cell = lambda c: sheet.cell_value(r, c)
        if cell(GROUP) == "جمع کل":
            total = Decimal(str(cell(PRICE)))
        elif cell(CODE) == HEADERS[CODE]:
            if any(cell(c) != title for c, title in HEADERS.items()):
                raise ValueError("ستون‌های گزارش تغییر کرده‌اند")
            header_found = True
        elif header_found and str(cell(CODE)).strip():
            code = str(cell(CODE)).strip()
            if code in seen:
                raise ValueError(f"کد تکراری: {code}")
            if not isinstance(cell(PRICE), float):
                raise ValueError(f"قیمت نامعتبر در سطر {r + 1}")
            seen.add(code)
            products.append(Product(code, cell(NAME), cell(GROUP), cell(UNIT), Decimal(str(cell(PRICE)))))
    # کنترل کامل بودن خواندن
    if total is None or sum(p.price for p in products) != total:
        raise ValueError("جمع قیمت‌ها با «جمع کل» گزارش برابر نیست")
    return products
