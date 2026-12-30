"""Pricing rule editor: one rule per scope, explicit direction, live example."""
from decimal import Decimal

from PySide6.QtCore import QEvent, QPropertyAnimation, Qt, Signal
from PySide6.QtWidgets import (QButtonGroup, QComboBox, QDoubleSpinBox, QFrame,
                               QGraphicsOpacityEffect, QHBoxLayout, QInputDialog, QLabel, QMessageBox,
                               QPushButton,
                               QSpinBox, QVBoxLayout)

from price_studio.core.pricing import calculate
from price_studio.core.rules import build_rule
from price_studio.core.scenarios import load_all, save
from price_studio.core.store import DEPARTMENTS

SCOPES = [("", "عمومی"), *[(d, d) for d in DEPARTMENTS]]
EMPTY = dict(kind="percent", direction=0, value=0.0, step=5000, mode="nearest", ending=0)


def chip(text, group, key, name="chip"):
    button = QPushButton(text, objectName=name, checkable=True)
    group.addButton(button)
    button.setProperty("key", key)
    return button


def row(*widgets):
    layout = QHBoxLayout()
    for w in widgets:
        layout.addWidget(QLabel(w) if isinstance(w, str) else w)
    layout.addStretch()
    return layout


class RulePanel(QFrame):
    changed = Signal()

    def __init__(self):
        super().__init__(objectName="card")
        self.states = {key: dict(EMPTY) for key, _ in SCOPES}
        self.scope = ""
        self._loading = False

        self.scopes = QButtonGroup(self)
        tabs = [chip(label, self.scopes, key) for key, label in SCOPES]
        self.directions = QButtonGroup(self)
        self.plus = chip("+ افزایش", self.directions, 1, "plus")
        self.minus = chip("− کاهش", self.directions, -1, "minus")
        self.directions.setExclusive(True)

        self.kind = QComboBox()
        for label, key in (("درصدی", "percent"), ("مبلغی", "amount"), ("قیمت ثابت", "fixed")):
            self.kind.addItem(label, key)
        self.value = QDoubleSpinBox(maximum=1e10)
        self.step = QSpinBox(minimum=1, maximum=10_000_000)
        self.ending = QSpinBox(maximum=9_999_999)
        self.sample = QSpinBox(minimum=1000, maximum=2_000_000_000, value=185_000,
                               singleStep=1000)
        for spin in (self.value, self.step, self.ending, self.sample):
            spin.setGroupSeparatorShown(True)
        self.mode = QComboBox()
        for label, key in (("نزدیک‌ترین", "nearest"), ("رو به بالا", "up"),
                           ("رو به پایین", "down")):
            self.mode.addItem(label, key)

        clear = QPushButton("پاک‌کردن")
        clear.clicked.connect(self.clear_scope)
        keep = QPushButton("ذخیره سناریو")
        keep.clicked.connect(self.save_scenario)
        self.scenarios = QComboBox()
        self.scenarios.activated.connect(self.load_scenario)
        self.fill_scenarios()
        self.step.setSingleStep(500)

        self.hint = QLabel(" ", objectName="hint")
        self.fade = QGraphicsOpacityEffect(self.hint)
        self.hint.setGraphicsEffect(self.fade)
        self.animation = QPropertyAnimation(self.fade, b"opacity", self)
        self.animation.setDuration(350)
        self.example = QLabel(objectName="example")

        self.hints = {
            self.kind: "درصدی: نسبت به قیمت قبلی. مبلغی: عدد ثابت. قیمت ثابت: همه یک قیمت.",
            self.value: "همیشه عدد مثبت بنویسید؛ جهت را دکمه‌های ➕ و ➖ مشخص می‌کنند.",
            self.step: "قیمت نهایی به مضرب این عدد گرد می‌شود.",
            self.mode: "جهت گرد کردن: نزدیک‌ترین، بالا یا پایین.",
            self.ending: "مثلاً گام ۱۰٬۰۰۰ و پایان ۹٬۰۰۰ یعنی قیمت‌هایی مثل ۲۰۹٬۰۰۰.",
            self.sample: "فقط برای دیدن مثال است و قیمتی را تغییر نمی‌دهد.",
        }
        # the mouse wheel must never change a number by accident
        for widget in self.hints:
            widget.installEventFilter(self)
            widget.setFocusPolicy(Qt.StrongFocus)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 8)
        layout.setSpacing(6)
        top = row(*tabs, clear)
        top.addWidget(self.scenarios)
        top.addWidget(keep)
        layout.addLayout(top)
        layout.addLayout(row(self.plus, self.minus, self.kind, self.value,
                             "گام:", self.step, self.mode, "پایان:", self.ending))
        bottom = row("مثال:", self.sample, self.example)
        bottom.addWidget(self.hint)
        layout.addLayout(bottom)

        tabs[0].setChecked(True)
        self.scopes.buttonClicked.connect(lambda b: self.show_scope(b.property("key")))
        self.directions.buttonClicked.connect(self.store_fields)
        self.kind.currentIndexChanged.connect(self.kind_changed)
        for signal in (self.value.valueChanged, self.step.valueChanged,
                       self.mode.currentIndexChanged, self.ending.valueChanged):
            signal.connect(self.store_fields)
        self.sample.valueChanged.connect(self.refresh)
        self.show_scope("")

    def eventFilter(self, widget, event):
        if event.type() == QEvent.Wheel:
            event.ignore()
            return True
        if event.type() in (QEvent.FocusIn, QEvent.Enter) and widget in self.hints:
            self.hint.setText(self.hints[widget])
            self.animation.stop()
            self.animation.setStartValue(0.0)
            self.animation.setEndValue(1.0)
            self.animation.start()
        return super().eventFilter(widget, event)

    def show_scope(self, scope):
        self.scope, state = scope, self.states[scope]
        self._loading = True
        self.kind.setCurrentIndex(self.kind.findData(state["kind"]))
        self._configure_value(state["kind"])
        self.value.setValue(state["value"])
        self.step.setValue(state["step"])
        self.mode.setCurrentIndex(self.mode.findData(state["mode"]))
        self.ending.setValue(state["ending"])
        self.directions.setExclusive(False)
        self.plus.setChecked(state["direction"] == 1)
        self.minus.setChecked(state["direction"] == -1)
        self.directions.setExclusive(True)
        self._loading = False
        self.refresh()

    def _configure_value(self, kind):
        self.value.setDecimals(2 if kind == "percent" else 0)
        self.value.setSuffix(" ٪" if kind == "percent" else "")
        for b in (self.plus, self.minus):
            b.setEnabled(kind != "fixed")

    def kind_changed(self):
        if self._loading:
            return
        # reset, so "10,000 toman" can never turn into "10,000 percent"
        self._loading = True
        self._configure_value(self.kind.currentData())
        self.value.setValue(0)
        self._loading = False
        self.store_fields()

    def store_fields(self, *_):
        if self._loading:
            return
        checked = self.directions.checkedButton()
        self.states[self.scope] = dict(
            kind=self.kind.currentData(), direction=checked.property("key") if checked else 0,
            value=self.value.value(), step=self.step.value(), mode=self.mode.currentData(),
            ending=self.ending.value())
        self.refresh()
        self.changed.emit()

    def clear_scope(self):
        self.states[self.scope] = dict(EMPTY)
        self.show_scope(self.scope)
        self.changed.emit()

    def fill_scenarios(self):
        self.scenarios.clear()
        self.scenarios.addItem("سناریوها…")
        self.scenarios.addItems(sorted(load_all()))

    def save_scenario(self):
        if self.problems() or not self.rules():
            QMessageBox.information(self, "سناریو", "اول یک قانون معتبر وارد کنید")
            return
        name, ok = QInputDialog.getText(self, "ذخیره سناریو", "نام سناریو:")
        name = name.strip()
        if not ok or not name:
            return
        if name in load_all() and QMessageBox.question(
                self, "سناریو", "این نام وجود دارد. جایگزین شود؟") != QMessageBox.Yes:
            return
        save(name, self.states)
        self.fill_scenarios()

    def load_scenario(self, index):
        saved = load_all().get(self.scenarios.itemText(index)) if index else None
        if saved is None:
            return
        self.states = {key: {**EMPTY, **saved.get(key, {})} for key, _ in SCOPES}
        self.show_scope(self.scope)
        self.changed.emit()

    def _rule(self, s):
        return build_rule(s["kind"], s["direction"], Decimal(f"{s['value']:.2f}"),
                          s["step"], s["mode"], s["ending"])

    def rules(self):
        """Valid, non-empty rules keyed by department ('' is the general rule)."""
        found = {}
        for key, state in self.states.items():
            try:
                rule = self._rule(state)
            except ValueError:
                continue
            if rule:
                found[key] = rule
        return found

    def problems(self):
        """Any invalid scope blocks export; it must not silently use another rule."""
        found = []
        for key, label in SCOPES:
            try:
                self._rule(self.states[key])
            except ValueError as error:
                found.append(f"{label}: {error}")
        return found

    def refresh(self, *_):
        state = self.states[self.scope]
        level = "info"
        try:
            rule = self._rule(state)
            if rule is None:
                text = "قانونی برای این بخش ثبت نشده است."
            else:
                r = calculate(Decimal(self.sample.value()), *rule)
                diff = int(r.new - r.old)
                percent = diff * 100 / r.old
                text = (f"{int(r.old):,} ← {int(r.new):,}   "
                        f"({'+' if diff > 0 else ''}{diff:,} | {percent:.1f}٪)")
                level = "up" if diff > 0 else "down"
                if r.warning:
                    text, level = f"{text}   ⚠ {r.warning}", "warn"
                elif diff < 0:
                    text = "⚠ کاهش قیمت:  " + text
        except ValueError as error:
            text, level = f"⛔ {error}", "down"
        self.example.setText(text)
        self.example.setProperty("level", level)
        self.example.style().unpolish(self.example)
        self.example.style().polish(self.example)
