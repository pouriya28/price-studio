from decimal import Decimal as D

from price_studio.core.audit import audit
from price_studio.core.baran_report import Product
from price_studio.core.pricing import Change, Result, Rounding


def test_wrong_price_is_an_error():
    product = Product("1", "a", "g", "u", D(100000))
    rule = (Change("percent", D(10)), Rounding(5000, "up"))
    for new, level in ((110000, "up"), (112000, "error")):
        results = {"1": Result(product.price, D(new))}
        assert audit([product], {"1"}, rule, {}, results)[0].level == level