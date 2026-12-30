from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QComboBox, QDialog, QFileDialog, QFrame,
                               QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMainWindow,
                               QMenu, QMessageBox, QPushButton, QTableView, QVBoxLayout,
                               QWidget)

from price_studio.core.audit import audit
from price_studio.core.baran_report import read_report
from price_studio.core.exporters import EXPORTERS, export
from price_studio.core.history import list_exports
from price_studio.core.store import DEPARTMENTS, Store

from .history_dialog import HistoryDialog
from .review_dialog import ReviewDialog
from .rule_panel import RulePanel
from .table_model import ProductFilter, ProductModel

MAX_FILE_BYTES = 20 * 1024 * 1024


def card(*widgets):
    frame = QFrame(objectName="card")
    layout = QHBoxLayout(frame)
    for w in widgets:
        layout.addWidget(QLabel(w) if isinstance(w, str) else w)
    layout.addStretch()
    return frame


def button(text, slot, primary=False):
    b = QPushButton(text, objectName="primary" if primary else "")
    b.clicked.connect(lambda: slot())
    return b


def menu_button(text, actions):
    b = QPushButton(text)
    menu = QMenu(b)
    for label, slot in actions:
        menu.addAction(label).triggered.connect(lambda _=False, s=slot: s())
    b.setMenu(menu)
    return b


def combo(items):
    c = QComboBox()
    for label, data in items:
        c.addItem(label, data)
    return c


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Price Studio")
        self.resize(1200, 880)
        self.source = ""
        self.store = Store()
        self.model = ProductModel()
        self.model.departments = self.store.departments()
        self.proxy = ProductFilter(self.model)

        self.panel = RulePanel()
        self.search = QLineEdit(placeholderText="جستجوی نام یا کد…")
        self.groups = combo([("همه گروه‌ها", None)])
        named = [(d, d) for d in DEPARTMENTS]
        self.department_filter = combo([("همه دپارتمان‌ها", None), *named, ("بدون دپارتمان", "")])
        self.status = QLabel("یک فایل خروجی باران باز کنید")
        self.save_button = button("بررسی و ساخت خروجی", self.save, primary=True)
        self.save_button.setEnabled(False)

        self.table = QTableView()
        self.table.setModel(self.proxy)
        self.table.setSortingEnabled(True)
        self.table.sortByColumn(1, Qt.AscendingOrder)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(40)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Interactive)
        header.setSectionResizeMode(2, QHeaderView.Stretch)
        header.moveSection(9, 4)  # show department next to group
        self.table.setColumnWidth(0, 36)

        root = QWidget()
        layout = QVBoxLayout(root)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(12)
        selection = menu_button("انتخاب", [
            ("انتخاب همه", self.select_all), ("لغو همه", self.clear_all),
            ("انتخاب نمایش‌داده‌ها", lambda: self.select(True)),
            ("لغو نمایش‌داده‌ها", lambda: self.select(False))])
        assign = menu_button("دپارتمان", [
            *[(d, lambda d=d: self.assign(d)) for d in DEPARTMENTS],
            ("حذف دپارتمان", lambda: self.assign(""))])
        layout.addWidget(self.panel)
        layout.addWidget(card(button("باز کردن فایل", self.open_file, primary=True),
                              self.search, self.groups, self.department_filter,
                              selection, assign))
        layout.addWidget(self.table, 1)
        footer = card(self.save_button, button("بازگرداندن آخرین تغییر", self.restore),
                      self.status)
        self.footer = footer.layout()
        layout.addWidget(footer)
        self.setCentralWidget(root)

        self.panel.changed.connect(self.apply_rules)
        for signal in (self.search.textChanged, self.groups.currentIndexChanged,
                       self.department_filter.currentIndexChanged):
            signal.connect(self.update_filter)
        self.model.dataChanged.connect(self.update_status)
        self.apply_rules()

    def apply_rules(self):
        self.model.rules = self.panel.rules()
        self.model.recalculate()
        self.update_status()

    def update_filter(self, *_):
        self.proxy.apply(self.search.text(), self.groups.currentData(),
                         self.department_filter.currentData())

    def select(self, state):
        self.model.set_checked(self.proxy.visible_codes(), state)

    def select_all(self):
        self.model.set_checked([p.code for p in self.model.products], True)

    def clear_all(self):
        self.model.overrides.clear()
        self.model.set_checked([p.code for p in self.model.products], False)

    def restore(self):
        dialog = HistoryDialog(self, list_exports(self.store.path), self.model.products)
        if dialog.exec() != QDialog.Accepted:
            return
        self.model.overrides = dict(dialog.prices)
        self.model.checked = set(dialog.prices)
        self.model.recalculate()
    def assign(self, department):
        selected = [p for p in self.model.products if p.code in self.model.checked]
        if not selected:
            QMessageBox.information(self, "دپارتمان", "اول کالاها را انتخاب کنید")
            return
        self.store.set_department(selected, department)
        self.model.departments = self.store.departments()
        self.model.recalculate()
        self.update_filter()

    def update_status(self, *_):
        changed = self.model.changed()
        warnings = sum(1 for r in self.model.results.values() if r.warning)
        self.status.setText(f"کل: {len(self.model.products):,}  |  انتخاب: {len(self.model.checked):,}"
                            f"  |  تغییر: {len(changed):,}  |  هشدار: {warnings:,}")
        problems = self.panel.problems()
        if problems:
            self.status.setText("⛔ " + "  |  ".join(problems))
        self.save_button.setEnabled(bool(changed) and not problems)

    def open_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "خروجی باران", "", "Excel (*.xls)")
        if not path:
            return
        try:
            if Path(path).stat().st_size > MAX_FILE_BYTES:
                raise ValueError("فایل بیش از حد بزرگ است")
            products = read_report(path)
        except Exception as error:  # show any parser failure to the user
            QMessageBox.critical(self, "خطا در خواندن فایل", str(error))
            return
        self.source = path
        self.model.load(products)
        self.groups.clear()
        self.groups.addItem("همه گروه‌ها", None)
        for group in sorted({p.group for p in products}):
            self.groups.addItem(group, group)
        self.update_status()

    def save(self):
        model = self.model
        if self.panel.problems():
            return
        rows = audit(model.products, model.checked, model.rule_for, model.overrides, model.results)
        departments = {p.code: model.department(p) for p in model.products}
        if ReviewDialog(self, rows, departments, model.rules).exec() != QDialog.Accepted:
            return
        changed = model.changed()
        exporter = EXPORTERS[0]
        target, _ = QFileDialog.getSaveFileName(self, "ذخیره", "new_prices" + exporter.suffix,
                                                f"Excel (*{exporter.suffix})")
        if not target:
            return
        try:
            products = [replace(p, price=r.new) for p, r in changed]
            path = export(exporter, target, self.source, products)
            self.store.log_export(Path(self.source).name, changed)
        except Exception as error:
            QMessageBox.critical(self, "خطا", str(error))
            return
        QMessageBox.information(self, "انجام شد", f"فایل ساخته و بازخوانی شد:\n{path}")
