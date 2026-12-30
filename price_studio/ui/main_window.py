"""Three-step window: open file, change prices, review and export."""
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QDialog, QFileDialog, QHeaderView, QLabel, QLineEdit,
                               QMainWindow, QMessageBox, QPushButton, QStackedWidget,
                               QTableView, QVBoxLayout, QWidget , QHBoxLayout)

from price_studio.core.audit import audit
from price_studio.core.baran_report import read_report
from price_studio.core.exporters import EXPORTERS, export
from price_studio.core.history import list_exports
from price_studio.core.store import DEPARTMENTS, Store

from .history_dialog import HistoryDialog
from .review_dialog import ReviewDialog
from .rule_panel import RulePanel
from .table_model import ProductFilter, ProductModel
from .widgets import button, card, combo, menu_button
from .help_dialog import HelpDialog

MAX_FILE_BYTES = 20 * 1024 * 1024
STEPS = ["۱. باز کردن فایل", "۲. تغییر قیمت", "۳. بررسی و خروجی"]


def page(*widgets):
    widget = QWidget()
    layout = QVBoxLayout(widget)
    layout.setContentsMargins(0, 0, 0, 0)
    for w in widgets:
        layout.addWidget(w)
    return widget


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Price Studio")
        self.resize(1200, 820)
        self.setAcceptDrops(True)
        self.source = ""
        self.store = Store()
        self.model = ProductModel()
        self.model.departments = self.store.departments()
        self.proxy = ProductFilter(self.model)
        self.panel = RulePanel()

        self.steps = [button(t, lambda i=i: self.go(i)) for i, t in enumerate(STEPS)]
        for b in self.steps:
            b.setObjectName("chip")
            b.setCheckable(True)

        # step 1
        start = button("📂  انتخاب فایل خروجی باران", self.open_file, primary=True)
        start.setStyleSheet("min-height: 72px; min-width: 340px; font-size: 18px;")
        help_text = QLabel("یا فایل xls، xlsx یا csv را بکشید و اینجا رها کنید\n"
                           "فایل اصلی هیچ‌وقت تغییر نمی‌کند")        
        help_text.setAlignment(Qt.AlignCenter)
        first = QWidget()
        box = QVBoxLayout(first)
        box.addStretch()
        box.addWidget(start, alignment=Qt.AlignCenter)
        box.addWidget(help_text)
        box.addStretch()

        # step 2
        self.search = QLineEdit(placeholderText="جستجوی نام یا کد…")
        self.groups = combo([("همه گروه‌ها", None)])
        named = [(d, d) for d in DEPARTMENTS]
        self.department_filter = combo(
            [("همه دپارتمان‌ها", None), *named, ("بدون دپارتمان", "")])
        selection = menu_button("انتخاب کالاها", [
            ("انتخاب همه", self.select_all), ("لغو همه", self.clear_all),
            ("انتخاب نمایش‌داده‌ها", lambda: self.select(True)),
            ("لغو نمایش‌داده‌ها", lambda: self.select(False))])
        assign = menu_button("تعیین دپارتمان", [
            *[(d, lambda d=d: self.assign(d)) for d in DEPARTMENTS],
            ("حذف دپارتمان", lambda: self.assign(""))])
        self.table = QTableView()
        self.table.setWordWrap(False)
        self.table.setModel(self.proxy)
        self.table.setSortingEnabled(True)
        self.table.sortByColumn(1, Qt.AscendingOrder)
        self.table.setAlternatingRowColors(True)
        self.table.setShowGrid(False)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(40)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(2, QHeaderView.Stretch)
        header.moveSection(9, 4)
        self.table.setColumnWidth(0, 36)
        self.advanced = button("تنظیمات پیشرفته", self.toggle_advanced)
        self.advanced.setCheckable(True)
        second = page(self.panel,
                      card(self.search, self.groups, self.department_filter,
                           selection, assign, self.advanced),
                      self.table)

        # step 3
        self.summary = QLabel(wordWrap=True, alignment=Qt.AlignCenter)
        self.summary.setStyleSheet("font-size: 17px;")
        self.save_button = button("بررسی نهایی و ساخت فایل", self.save, primary=True)
        third = page(self.summary, card(self.save_button))

        self.stack = QStackedWidget()
        for widget in (first, second, third):
            self.stack.addWidget(widget)

        self.status = QLabel()
        self.back = button("مرحله قبل", lambda: self.go(self.stack.currentIndex() - 1))
        self.next = button("مرحله بعد", lambda: self.go(self.stack.currentIndex() + 1),
                           primary=True)
        footer = card(self.back, self.next, button("تاریخچه", self.restore),
                      button("راهنما", lambda: HelpDialog(self).exec()), self.status)
        self.footer = footer.layout()

                # slim step bar without a card around it
        step_bar = QWidget()
        step_row = QHBoxLayout(step_bar)
        step_row.setContentsMargins(0, 0, 0, 0)
        for b in self.steps:
            b.setStyleSheet("min-height: 22px; font-size: 12px;")
            step_row.addWidget(b)
        step_row.addStretch()
        root = page(step_bar, self.stack, footer)
        root.layout().setContentsMargins(14, 14, 14, 14)
        self.setCentralWidget(root)

        self.panel.changed.connect(self.apply_rules)
        for signal in (self.search.textChanged, self.groups.currentIndexChanged,
                       self.department_filter.currentIndexChanged):
            signal.connect(self.update_filter)
        self.model.dataChanged.connect(self.update_status)
        self.simplify_panel()
        self.toggle_advanced()
        self.apply_rules()
        self.go(0)

    # ----- beginner-friendly panel -----
    def simplify_panel(self):
        labels = {w.text(): w for w in self.panel.findChildren(QLabel)}
        labels["گام:"].setText("قیمت‌ها گرد شوند به:")
        keep = [b for b in self.panel.findChildren(QPushButton) if b.text() == "ذخیره سناریو"]
        self.extras = [self.panel.mode, self.panel.ending, labels["پایان:"],
                       self.panel.scenarios, *keep]

    def toggle_advanced(self):
        # hiding does not reset values; the live example always shows their effect
        for widget in self.extras:
            widget.setVisible(self.advanced.isChecked())

    # ----- navigation -----
    def allowed(self, index):
        if index == 0:
            return True
        if not self.model.products:
            return False
        return index == 1 or (index == 2 and bool(self.model.changed())
                              and not self.panel.problems())

    def go(self, index):
        if 0 <= index <= 2 and self.allowed(index):
            self.stack.setCurrentIndex(index)
            if index == 2:
                self.summary.setText(self.describe())
        self.update_status()

    def describe(self):
        lines = []
        for department in [*DEPARTMENTS, ""]:
            changes = [r.new - r.old for p, r in self.model.changed()
                       if self.model.department(p) == department]
            up = sum(d > 0 for d in changes)
            down = len(changes) - up
            name = department or "بدون دپارتمان"
            if up:
                lines.append(f"▲ قیمت {up:,} کالا در «{name}» زیاد می‌شود")
            if down:
                lines.append(f"▼ قیمت {down:,} کالا در «{name}» کم می‌شود")
        return "\n\n".join(lines)

    # ----- data -----
    def apply_rules(self):
        self.model.rules = self.panel.rules()
        self.model.recalculate()
        self.update_status()

    def update_filter(self, *_):
        self.proxy.apply(self.search.text(), self.groups.currentData(),
                         self.department_filter.currentData())

    def update_status(self, *_):
        current = self.stack.currentIndex()
        for i, b in enumerate(self.steps):
            b.setChecked(i == current)
            b.setEnabled(self.allowed(i))
        self.back.setVisible(current > 0)
        self.next.setVisible(current < 2)
        self.next.setEnabled(self.allowed(current + 1))
        problems = self.panel.problems()
        self.save_button.setEnabled(bool(self.model.changed()) and not problems)
        if problems:
            self.status.setText("⛔ " + "  |  ".join(problems))
        elif not self.model.products:
            self.status.setText("برای شروع، فایل را باز کنید")
        elif not self.model.checked:
            self.status.setText("کالاهایی را که می‌خواهید تغییر کنند انتخاب کنید")
        else:
            self.status.setText(f"انتخاب: {len(self.model.checked):,}  |  "
                                f"تغییر: {len(self.model.changed()):,}")

    def select(self, state):
        self.model.set_checked(self.proxy.visible_codes(), state)

    def select_all(self):
        self.model.set_checked([p.code for p in self.model.products], True)

    def clear_all(self):
        self.model.overrides.clear()
        self.model.set_checked([p.code for p in self.model.products], False)

    def assign(self, department):
        selected = [p for p in self.model.products if p.code in self.model.checked]
        if not selected:
            QMessageBox.information(self, "دپارتمان", "اول کالاها را انتخاب کنید")
            return
        self.store.set_department(selected, department)
        self.model.departments = self.store.departments()
        self.model.recalculate()
        self.update_filter()

    def restore(self):
        dialog = HistoryDialog(self, list_exports(self.store.path), self.model.products)
        if dialog.exec() != QDialog.Accepted:
            return
        self.model.overrides = dict(dialog.prices)
        self.model.checked = set(dialog.prices)
        self.model.recalculate()
        self.go(2)

    # ----- files -----
    def dragEnterEvent(self, event):
        urls = event.mimeData().urls()
        if len(urls) == 1 and urls[0].toLocalFile().lower().endswith((".xls", ".xlsx", ".csv")):
            event.acceptProposedAction()

    def dropEvent(self, event):
        self.load_file(event.mimeData().urls()[0].toLocalFile())

    def open_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "خروجی باران", "", "فایل باران (*.xls *.xlsx *.csv)")
        if path:
            self.load_file(path)

    def load_file(self, path):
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
        self.go(1)

    def save(self):
        model = self.model
        if self.panel.problems():
            return
        rows = audit(model.products, model.checked, model.rule_for,
                     model.overrides, model.results)
        departments = {p.code: model.department(p) for p in model.products}
        if ReviewDialog(self, rows, departments, model.rules).exec() != QDialog.Accepted:
            return
        changed = model.changed()
        filters = {f"{e.label} (*{e.suffix})": e for e in EXPORTERS}
        target, chosen = QFileDialog.getSaveFileName(
            self, "ذخیره", "new_prices", ";;".join(filters))
        if not target:
            return
        exporter = filters.get(chosen, EXPORTERS[0])
        try:
            products = [replace(p, price=r.new) for p, r in changed]
            path = export(exporter, target, self.source, products)
            self.store.log_export(Path(self.source).name, changed)
        except Exception as error:
            QMessageBox.critical(self, "خطا", str(error))
            return
        QMessageBox.information(self, "انجام شد", f"فایل ساخته و بازخوانی شد:\n{path}")