from collections import defaultdict
from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QCheckBox, QDialog, QFileDialog, QHBoxLayout, QHeaderView,
                               QLabel, QMessageBox, QPushButton, QTableWidget,
                               QTableWidgetItem, QVBoxLayout)

from price_studio.core.audit import ai_report

LEVELS = {  # label, color, sort priority
    "error": ("⛔ خطا", "#dc2626", 0), "warning": ("⚠ مشکوک", "#d97706", 1),
    "up": ("▲ افزایش", "#16a34a", 2), "down": ("▼ کاهش", "#3b82f6", 2),
    "same": ("= بدون تغییر", "#8b92a3", 2)}


class ReviewDialog(QDialog):
    def __init__(self, parent, rows, departments, rule):
        super().__init__(parent)
        self.setWindowTitle("بررسی نهایی")
        self.resize(1000, 680)
        self.rule = rule
        self.departments = departments
        self.rows = sorted(rows, key=lambda r: (LEVELS[r.level][2], -abs(r.percent)))
        errors = sum(r.level == "error" for r in rows)
        warnings = sum(r.level == "warning" for r in rows)

        groups = defaultdict(list)
        for r in rows:
            if r.new != r.old:
                groups[departments.get(r.code) or "بدون دپارتمان"].append(r.percent)
        lines = [f"انتخاب: {len(rows):,}  |  خطا: {errors:,}  |  هشدار: {warnings:,}",
                 f"جمع قیمت‌ها: {sum(r.old for r in rows):,} ← {sum(r.new for r in rows):,}"]
        lines += [f"{name}: {len(v):,} تغییر، میانگین {sum(v) / len(v):.1f}٪"
                  for name, v in groups.items()]

        kinds = {"percent": "٪", "amount": " تومان/ریال", "fixed": " (قیمت ثابت)"}
        lines += [f"قانون {scope or 'عمومی'}: {c.value:+,.2f}{kinds[c.kind]}، گام {r.step:,}"
                  for scope, (c, r) in rule.items()]

        table = QTableWidget(len(self.rows), 7)
        table.setHorizontalHeaderLabels(
            ["وضعیت", "کد", "نام کالا", "قبل", "بعد", "درصد", "توضیح"])
        for i, r in enumerate(self.rows):
            label, color, _ = LEVELS[r.level]
            values = [label, r.code, r.name, f"{r.old:,}", f"{r.new:,}",
                      f"{r.percent:.1f}٪", r.notes]
            for j, value in enumerate(values):
                item = QTableWidgetItem(value)
                if j in (0, 4, 5):
                    item.setForeground(QColor(color))
                table.setItem(i, j, item)
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        table.verticalHeader().hide()
        table.setShowGrid(False)
        table.setAlternatingRowColors(True)
        table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        table.horizontalHeader().setSectionResizeMode(6, QHeaderView.Stretch)

        def only_problems(on):
            for i, r in enumerate(self.rows):
                table.setRowHidden(i, on and r.level not in ("error", "warning"))

        problems = QCheckBox("فقط موارد مشکل‌دار")
        problems.toggled.connect(only_problems)

        ok = QPushButton("تأیید و ساخت فایل", objectName="primary")
        ok.setAutoDefault(False)
        ok.clicked.connect(self.accept)
        seen = QCheckBox("هشدارها را دیدم")
        seen.setVisible(bool(warnings))

        def refresh(*_):
            ok.setEnabled(not errors and (not warnings or seen.isChecked()))

        seen.toggled.connect(refresh)
        refresh()
        report = QPushButton("گزارش برای بررسی")
        report.clicked.connect(self.save_report)
        cancel = QPushButton("انصراف")
        cancel.clicked.connect(self.reject)

        bottom = QHBoxLayout()
        for widget in (ok, cancel, report):
            bottom.addWidget(widget)
        bottom.addStretch()
        bottom.addWidget(seen)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("\n".join(lines)))
        layout.addWidget(problems)
        layout.addWidget(table, 1)
        layout.addLayout(bottom)

    def save_report(self):
        QMessageBox.information(self, "توجه", "این فایل شامل قیمت‌های کسب‌وکار است.")
        path, _ = QFileDialog.getSaveFileName(self, "ذخیره گزارش", "review.json", "JSON (*.json)")
        if not path:
            return
        try:
            Path(path).write_text(ai_report(
                [replace(r, department=self.departments.get(r.code, "")) for r in self.rows],
                self.rule), encoding="utf-8")
        except OSError as error:
            QMessageBox.critical(self, "خطا", str(error))
