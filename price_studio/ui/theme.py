"""Light and dark themes. All colors live here."""
from string import Template

from PySide6.QtCore import QSettings, Qt
from PySide6.QtWidgets import QApplication

PALETTES = {
    "dark": dict(
        bg="#15171c", card="#1c1f26", alt="#1f232b", field="#252933", hover="#303542",
        line="#2c313c", text="#e6e8ee", muted="#8b92a3", accent="#6d6af5",
        accent_hover="#7f7cff", selected="#2e2d55", off="#2d2c4a", off_text="#76759c"),
    "light": dict(
        bg="#f5f6fa", card="#ffffff", alt="#fafbfd", field="#f0f2f7", hover="#e6e9f2",
        line="#e6e9f0", text="#1f2430", muted="#6b7385", accent="#5b57e8",
        accent_hover="#4a46d6", selected="#e9e8fd", off="#d9d8f8", off_text="#ffffff"),
}

QSS = Template("""
* { font-family: "Vazirmatn", "Segoe UI", Tahoma; font-size: 13px; color: $text; }
QMainWindow, QDialog { background: $bg; }
QStatusBar { background: $bg; }
QStatusBar::item { border: none; }
QLabel { background: transparent; color: $muted; }
QFrame#card { background: $card; border: 1px solid $line; border-radius: 16px; }

QLineEdit, QComboBox, QAbstractSpinBox {
    background: $field; border: 1px solid transparent; border-radius: 10px;
    padding: 0 12px; min-height: 36px; selection-background-color: $accent; }
QLineEdit:hover, QComboBox:hover, QAbstractSpinBox:hover { background: $hover; }
QLineEdit:focus, QComboBox:focus, QAbstractSpinBox:focus { border-color: $accent; }
QAbstractSpinBox { min-width: 70px; }
QAbstractSpinBox::up-button, QAbstractSpinBox::down-button { width: 0; border: none; }
QComboBox::drop-down { border: none; width: 26px; }
QComboBox QAbstractItemView { background: $card; border: 1px solid $line;
    selection-background-color: $selected; selection-color: $text; outline: none; }

QPushButton { background: $field; border: none; border-radius: 10px;
    padding: 0 20px; min-height: 36px; }
QPushButton:hover { background: $hover; }
QPushButton#primary { background: $accent; color: white; font-weight: 600; }
QPushButton#primary:hover { background: $accent_hover; }
QPushButton#primary:disabled { background: $off; color: $off_text; }

QPushButton#chip:checked { background: $accent; color: white; }
QPushButton#plus:checked { background: #15803d; color: white; font-weight: 600; }
QPushButton#minus:checked { background: #b91c1c; color: white; font-weight: 600; }
QLabel#hint { color: $muted; font-size: 12px; }
QLabel#example { font-size: 15px; font-weight: 600; padding: 6px 12px;
    border: 1px solid $line; border-radius: 10px; }
QLabel#example[level="up"] { color: #16a34a; border-color: #16a34a; }
QLabel#example[level="down"] { color: #dc2626; border-color: #dc2626; }
QLabel#example[level="warn"] { color: #d97706; border-color: #d97706; }

QLineEdit, QComboBox, QAbstractSpinBox, QPushButton { min-height: 30px; }
QPushButton { padding: 0 14px; }

QTableView { background: $card; alternate-background-color: $alt;
    border: 1px solid $line; border-radius: 16px; padding: 6px; outline: none;
    selection-background-color: $selected; selection-color: $text; }
QTableView::item { padding: 0 8px; }
QHeaderView { background: transparent; }
QHeaderView::section { background: $card; color: $muted; border: none;
    border-bottom: 1px solid $line; padding: 12px 8px; font-weight: 600; }

QScrollBar:vertical { background: transparent; width: 8px; margin: 2px; }
QScrollBar::handle:vertical { background: $hover; border-radius: 4px; min-height: 40px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: none; }
""")


def settings() -> QSettings:
    return QSettings("PriceStudio", "PriceStudio")


def saved_theme(app: QApplication) -> str:
    system = "dark" if app.styleHints().colorScheme() == Qt.ColorScheme.Dark else "light"
    name = settings().value("theme", system)
    return name if name in PALETTES else system


def apply_theme(app: QApplication, name: str) -> None:
    scheme = Qt.ColorScheme.Dark if name == "dark" else Qt.ColorScheme.Light
    app.styleHints().setColorScheme(scheme)  # title bar and native parts
    app.setStyleSheet(QSS.substitute(PALETTES[name]))
    settings().setValue("theme", name)
