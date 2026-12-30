"""Find the previous prices of the last export."""
import sqlite3
from contextlib import closing
from decimal import Decimal

# one export is written within a few seconds
QUERY = """
SELECT code, name, old_price, new_price FROM history
WHERE created_at >= (SELECT datetime(MAX(created_at), '-5 seconds') FROM history)
ORDER BY rowid
"""


def restorable_prices(db_path, products) -> dict[str, Decimal]:
    """Only items whose current price still equals what we exported."""
    with closing(sqlite3.connect(db_path)) as db:
        last = {(code, name): (Decimal(old), Decimal(new))
                for code, name, old, new in db.execute(QUERY)}
    found = {}
    for p in products:
        old, new = last.get((p.code, p.name), (None, None))
        if new == p.price:
            found[p.code] = old
    return found