"""Past exports, grouped from the history table."""
import sqlite3
from contextlib import closing
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal

GAP_SECONDS = 5  # rows of one export are written within a few seconds


@dataclass
class Export:
    when: datetime  # UTC
    source: str
    items: list = field(default_factory=list)  # (code, name, old, new)

    def restorable(self, products) -> dict[str, Decimal]:
        """Only items whose current price still equals what this export wrote."""
        saved = {(code, name): (old, new) for code, name, old, new in self.items}
        found = {}
        for p in products:
            old, new = saved.get((p.code, p.name), (None, None))
            if new == p.price:
                found[p.code] = old
        return found


def list_exports(db_path) -> list[Export]:
    """Newest first."""
    exports, last = [], None
    with closing(sqlite3.connect(db_path)) as db:
        for stamp, source, code, name, old, new in db.execute(
                "SELECT created_at, source, code, name, old_price, new_price "
                "FROM history ORDER BY rowid"):
            when = datetime.fromisoformat(stamp).replace(tzinfo=timezone.utc)
            if (not exports or source != exports[-1].source
                    or (when - last).total_seconds() > GAP_SECONDS):
                exports.append(Export(when, source))
            exports[-1].items.append((code, name, Decimal(old), Decimal(new)))
            last = when
    return exports[::-1]