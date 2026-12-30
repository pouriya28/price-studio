"""Soft dark theme. All colors live here."""

STYLE = """
* { font-family: "Vazirmatn", "Segoe UI", Tahoma; font-size: 13px; color: #e6e8ee; }
QMainWindow, QDialog { background: #15171c; }
QLabel { background: transparent; color: #a9afbd; }
QFrame#card { background: #1c1f26; border: none; border-radius: 16px; }

QLineEdit, QComboBox, QAbstractSpinBox {
    background: #252933; border: 1px solid transparent; border-radius: 10px;
    padding: 0 12px; min-height: 36px; selection-background-color: #6d6af5; }
QLineEdit:hover, QComboBox:hover, QAbstractSpinBox:hover { background: #2b303b; }
QLineEdit:focus, QComboBox:focus, QAbstractSpinBox:focus { border-color: #7c79ff; }
QAbstractSpinBox { min-width: 70px; }
QAbstractSpinBox::up-button, QAbstractSpinBox::down-button { width: 0; border: none; }
QComboBox::drop-down { border: none; width: 26px; }
QComboBox QAbstractItemView { background: #252933; border: 1px solid #343a47;
    selection-background-color: #3a3870; outline: none; padding: 4px; }

QPushButton { background: #252933; border: none; border-radius: 10px;
    padding: 0 20px; min-height: 36px; }
QPushButton:hover { background: #303542; }
QPushButton:pressed { background: #20232b; }
QPushButton#primary { background: #6d6af5; color: white; font-weight: 600; }
QPushButton#primary:hover { background: #7f7cff; }
QPushButton#primary:disabled { background: #2d2c4a; color: #76759c; }

QTableView { background: #1c1f26; alternate-background-color: #1f232b; border: none;
    border-radius: 16px; padding: 6px; outline: none;
    selection-background-color: #2e2d55; selection-color: #ffffff; }
QTableView::item { padding: 0 8px; }
QHeaderView { background: transparent; }
QHeaderView::section { background: #1c1f26; color: #8b92a3; border: none;
    border-bottom: 1px solid #2c313c; padding: 12px 8px; font-weight: 600; }

QScrollBar:vertical { background: transparent; width: 8px; margin: 2px; }
QScrollBar::handle:vertical { background: #3a404d; border-radius: 4px; min-height: 40px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: none; }
"""