"""In-app guide, rendered from assets/guide.md."""
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QPushButton, QTextBrowser, QVBoxLayout

GUIDE = Path(__file__).resolve().parent.parent / "assets" / "guide.md"


class HelpDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("راهنما")
        self.resize(820, 680)
        self.view = QTextBrowser()
        self.view.setLayoutDirection(Qt.RightToLeft)
        try:
            self.view.setMarkdown(GUIDE.read_text(encoding="utf-8-sig"))
        except OSError:
            self.view.setPlainText("فایل راهنما پیدا نشد:\n" + str(GUIDE))
        close = QPushButton("بستن")
        close.clicked.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(self.view)
        layout.addWidget(close, alignment=Qt.AlignLeft)