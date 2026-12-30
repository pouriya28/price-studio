"""Output formats. To support a new format, add one Exporter to EXPORTERS."""
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from .baran_import import write_import
from .baran_report import Product
from .formats import write_csv, write_xls

@dataclass(frozen=True)
class Exporter:
    label: str
    suffix: str
    write: Callable[[str, list[Product]], None]  # must verify its own output


EXPORTERS = [
    Exporter("Excel", ".xlsx", write_import),
    Exporter("Excel 97-2003", ".xls", write_xls),
    Exporter("CSV", ".csv", write_csv),
]

def export(exporter: Exporter, target: str, source: str, products: list[Product]) -> Path:
    """Write atomically and never overwrite the source file."""
    path = Path(target).with_suffix(exporter.suffix).resolve()
    if path == Path(source).resolve():
        raise ValueError("فایل خروجی نباید همان فایل ورودی باشد")
    fd, tmp = tempfile.mkstemp(suffix=exporter.suffix, dir=path.parent)
    os.close(fd)
    try:
        exporter.write(tmp, products)
        os.replace(tmp, path)
    finally:
        Path(tmp).unlink(missing_ok=True)
    return path