"""Read and write the three file types: xls, xlsx, csv."""
import csv
from pathlib import Path

import xlrd
from openpyxl import load_workbook

from .baran_import import SHEET, TITLES, _row

LETTERS = [chr(ord("A") + i) for i in range(len(TITLES))]
INPUT_SUFFIXES = (".xls", ".xlsx", ".csv")


def read_rows(path: str) -> list[list]:
    """First sheet as a list of rows, whatever the file type."""
    suffix = Path(path).suffix.lower()
    if suffix == ".xls":
        sheet = xlrd.open_workbook(path).sheet_by_index(0)
        return [sheet.row_values(r) for r in range(sheet.nrows)]
    if suffix == ".xlsx":
        book = load_workbook(path, read_only=True, data_only=True)
        try:
            return [["" if v is None else v for v in row]
                    for row in book.worksheets[0].iter_rows(values_only=True)]
        finally:
            book.close()
    if suffix == ".csv":
        data = Path(path).read_bytes()
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = data.decode("cp1256")  # Windows Persian/Arabic
        delimiter = max(",;\t", key=text[:5000].count)
        return list(csv.reader(text.splitlines(), delimiter=delimiter))
    raise ValueError("فقط فایل xls، xlsx یا csv پذیرفته می‌شود")


def _table(products) -> list[list]:
    return [LETTERS, TITLES] + [["" if v is None else v for v in _row(p)] for p in products]


def write_csv(path: str, products) -> None:
    table = _table(products)
    for row in table[2:]:
        # Excel would run such text as a formula
        if any(isinstance(v, str) and v.startswith(("=", "+", "-", "@")) for v in row):
            raise ValueError(f"متن کالای {row[0]} برای CSV امن نیست؛ خروجی xlsx بگیرید")
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        csv.writer(f).writerows(table)
    if read_rows(path) != [[str(v) for v in row] for row in table]:
        raise ValueError("فایل خروجی با داده‌ها یکسان نیست")


def write_xls(path: str, products) -> None:
    import xlwt  # only needed for the old format

    table = _table(products)
    book = xlwt.Workbook()
    sheet = book.add_sheet(SHEET)
    sheet.cols_right_to_left = True
    for r, row in enumerate(table):
        for c, value in enumerate(row):
            sheet.write(r, c, value)
    book.save(path)
    if read_rows(path) != table:
        raise ValueError("فایل خروجی با داده‌ها یکسان نیست")