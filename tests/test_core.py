from decimal import Decimal as D

from price_studio.core.pricing import Change, Rounding, calculate


def test_rounding_modes():
    change = Change("percent", D(12))
    for mode, expected in (("up", 210000), ("nearest", 205000), ("down", 205000)):
        assert calculate(D(185000), change, Rounding(5000, mode)).new == expected


def test_ending():
    assert Rounding(10000, "up", 9000).apply(D(201000)) == 209000


def test_guards():
    assert calculate(D(0), Change("amount", D(5000)), Rounding()).new == 0
    assert calculate(D(100000), Change("percent", D(1)), Rounding(50000, "down")).warning
    assert calculate(D(1000), Change("amount", D(-5000)), Rounding()).new == 1000
