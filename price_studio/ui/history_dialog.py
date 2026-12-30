from PySide6.QtWidgets import (QComboBox, QDialog, QHBoxLayout, QHeaderView, QLabel,
                               QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout)


class HistoryDialog(QDialog):
    """Pick one past export. After accept, .prices holds the prices to restore."""

    def __init__(self, parent, exports, products):
        super().__init__(parent)
        self.setWindowTitle("تاریخچه خروجی‌ها")
        self.resize(760, 560)
        self.exports, self.products, self.prices = exports, products, {}

        self.picker = QComboBox()
        for e in exports:
            local = e.when.astimezone().strftime("%Y-%m-%d  %H:%M")
            self.picker.addItem(f"{local}  |  {len(e.items):,} کالا  |  {e.source}")
        self.note = QLabel()
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["کد", "نام کالا", "قیمت قبلی", "قیمت خروجی"])
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.verticalHeader().hide()
        self.table.setShowGrid(False)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)

        self.ok = QPushButton("آماده‌کردن بازگشت", objectName="primary")
        self.ok.setAutoDefault(False)
        self.ok.clicked.connect(self.accept)
        close = QPushButton("بستن")
        close.clicked.connect(self.reject)
        buttons = QHBoxLayout()
        buttons.addWidget(self.ok)
        buttons.addWidget(close)
        buttons.addStretch()

        layout = QVBoxLayout(self)
        layout.addWidget(self.picker)
        layout.addWidget(self.table, 1)
        layout.addWidget(self.note)
        layout.addLayout(buttons)
        self.picker.currentIndexChanged.connect(self.show_export)
        self.show_export(0)

    def show_export(self, index):
        items = self.exports[index].items if self.exports else []
        self.table.setRowCount(len(items))
        for row, (code, name, old, new) in enumerate(items):
            for col, value in enumerate((code, name, f"{int(old):,}", f"{int(new):,}")):
                self.table.setItem(row, col, QTableWidgetItem(value))
        self.prices = self.exports[index].restorable(self.products) if self.exports else {}
        self.ok.setEnabled(bool(self.prices))
        if not self.exports:
            self.note.setText("هنوز خروجی‌ای ثبت نشده است.")
        elif not self.products:
            self.note.setText("برای بازگشت، اول فایل تازه باران را باز کنید.")
        else:
            self.note.setText(f"قابل بازگشت: {len(self.prices):,} از {len(items):,} "
                              "(فقط کالاهایی که قیمت فعلی‌شان همان قیمت خروجی است)")