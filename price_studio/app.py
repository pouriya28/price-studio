import sys

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QPushButton

from price_studio.ui.main_window import MainWindow
from price_studio.ui.theme import apply_theme, saved_theme


def main():
    app = QApplication(sys.argv)
    app.setLayoutDirection(Qt.RightToLeft)
    app.setStyle("Fusion")
    theme = saved_theme(app)
    apply_theme(app, theme)

    window = MainWindow()
    toggle = QPushButton()

    def refresh(name):
        toggle.setText("☀️ حالت روشن" if name == "dark" else "🌙 حالت تیره")

    def switch():
        nonlocal theme
        theme = "light" if theme == "dark" else "dark"
        apply_theme(app, theme)
        refresh(theme)

    toggle.clicked.connect(switch)
    refresh(theme)
    window.statusBar().addPermanentWidget(toggle)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()