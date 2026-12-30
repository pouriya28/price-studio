"""دو فایل تست با یک کالای ساختگی: python -m tools.make_import_test"""
from decimal import Decimal

from price_studio.core.baran_import import write_import
from price_studio.core.baran_report import Product

for name, price in (("test_1.xlsx", 10000), ("test_2.xlsx", 20000)):
    write_import(name, [Product("999999", "کالای تست", "منو", "عدد", Decimal(price))])
    print("ساخته شد:", name)
