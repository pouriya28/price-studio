from decimal import Decimal as D

import pytest

from price_studio.core.rules import build_rule


def test_sign_comes_from_direction():
    assert build_rule("percent", -1, D(10), 1000, "nearest", 0)[0].value == -10


def test_unsafe_input_is_rejected():
    for args in (("percent", 0, D(10), 1000, "up", 0),
                 ("percent", -1, D(100), 1000, "up", 0),
                 ("amount", 1, D(10), 1000, "up", 1000)):
        with pytest.raises(ValueError):
            build_rule(*args)
