"""ساخت فایل «ثبت گروهی کالا از طریق فایل اکسل»."""
from openpyxl import Workbook, load_workbook

from .baran_report import Product

SHEET = "BARAN"
TITLES = ["کد کالا", "گروه کالا", "نام کالا", "نام 2", "موجودی اولیه", "قیمت فروش", "بارکد",
          "قیمت خرید", "واحد کالا", "درصد تخفیف", "توضیحات", "مبلغ تخفیف", "وضعیت انبار"]


def _row(p: Product) -> list:
    if p.price != int(p.price):
        raise ValueError(f"قیمت اعشاری: {p.code}")
    code = int(p.code) if p.code.isdigit() and not p.code.startswith("0") else p.code
    # موجودی، قیمت خرید و ... عمدا خالی می‌مانند
    return [code, p.group, p.name, None, None, int(p.price), None, None, p.unit, None, None, None, None]


def write_import(path: str, products: list[Product]) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = SHEET
    ws.sheet_view.rightToLeft = True
    ws.append([chr(ord("A") + i) for i in range(len(TITLES))])
    ws.append(TITLES)
    for p in products:
        ws.append(_row(p))
        for c in ws[ws.max_row]:
            if isinstance(c.value, str):
                c.data_type = "s"  # متن هرگز فرمول نشود
    wb.save(path)
    verify(path, products)


def verify(path: str, products: list[Product]) -> None:
    rows = list(load_workbook(path)[SHEET].iter_rows(min_row=3, values_only=True))
    if [list(r) for r in rows] != [_row(p) for p in products]:
        raise ValueError("فایل خروجی با داده‌ها یکسان نیست")
