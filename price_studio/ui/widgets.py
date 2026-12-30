"""Small shared widget builders."""
from PySide6.QtWidgets import QComboBox, QFrame, QHBoxLayout, QLabel, QMenu, QPushButton


def card(*widgets):
    frame = QFrame(objectName="card")
    layout = QHBoxLayout(frame)
    layout.setContentsMargins(10, 6, 10, 6)
    for w in widgets:
        layout.addWidget(QLabel(w) if isinstance(w, str) else w)
    layout.addStretch()
    return frame


def button(text, slot, primary=False):
    b = QPushButton(text, objectName="primary" if primary else "")
    b.clicked.connect(lambda: slot())
    return b


def combo(items):
    c = QComboBox()
    for label, data in items:
        c.addItem(label, data)
    return c


def menu_button(text, actions):
    b = QPushButton(text)
    menu = QMenu(b)
    for label, slot in actions:
        menu.addAction(label).triggered.connect(lambda _=False, s=slot: s())
    b.setMenu(menu)
    return b