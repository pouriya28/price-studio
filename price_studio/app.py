import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from price_studio.ui.main_window import MainWindow
from price_studio.ui.theme import STYLE


def main():
    app = QApplication(sys.argv)
    app.setLayoutDirection(Qt.RightToLeft)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()