"""One-time upgrade: compact toolbar and saved scenarios. Run from the project root."""
from pathlib import Path

files = {}


def sub(path, old, new):
    text = files.get(path) or Path(path).read_text(encoding="utf-8-sig")
    if text.count(old) != 1:
        raise SystemExit(f"Nothing changed. Unexpected code in {path}: {old[:60]!r}")
    files[path] = text.replace(old, new)


def cut(path, start, end, new):
    text = files.get(path) or Path(path).read_text(encoding="utf-8-sig")
    i, j = text.find(start), text.find(end)
    if i < 0 or j <= i:
        raise SystemExit(f"Nothing changed. Block not found in {path}: {start[:60]!r}")
    files[path] = text[:i] + new + text[j:]


R = "price_studio/ui/rule_panel.py"
M = "price_studio/ui/main_window.py"

# ---------- rule panel: compact rows and scenarios ----------
sub(R, "QGraphicsOpacityEffect, QHBoxLayout, QLabel, QPushButton,",
    "QGraphicsOpacityEffect, QHBoxLayout, QInputDialog, QLabel, QMessageBox,\n"
    "                               QPushButton,")
sub(R, "from price_studio.core.rules import build_rule\n",
    "from price_studio.core.rules import build_rule\n"
    "from price_studio.core.scenarios import load_all, save\n")
sub(R, '"➕ افزایش"', '"+ افزایش"')
sub(R, '"➖ کاهش"', '"− کاهش"')
sub(R, "QLabel(objectName=\"example\", wordWrap=True)", "QLabel(objectName=\"example\")")
cut(R, "        quick = []\n", "        self.hint = QLabel",
    '''        clear = QPushButton("پاک‌کردن")
        clear.clicked.connect(self.clear_scope)
        keep = QPushButton("ذخیره سناریو")
        keep.clicked.connect(self.save_scenario)
        self.scenarios = QComboBox()
        self.scenarios.activated.connect(self.load_scenario)
        self.fill_scenarios()
        self.step.setSingleStep(500)

''')
cut(R, "        layout = QVBoxLayout(self)\n", "        tabs[0].setChecked(True)",
    '''        layout = QVBoxLayout(self)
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

''')
sub(R, "    def _rule(self, s):\n", '''    def fill_scenarios(self):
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
''')

# ---------- main window: one filter row, menus, footer ----------
sub(M, "QMessageBox, QPushButton, QTableView,", "QMenu, QMessageBox, QPushButton, QTableView,")
sub(M, '        self.assign_to = combo([*named, ("حذف دپارتمان", "")])\n', "")
cut(M, '        layout.addWidget(card(button("باز کردن', "        self.setCentralWidget(root)",
    '''        selection = menu_button("انتخاب", [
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
''')
sub(M, "def combo(items):\n", '''def menu_button(text, actions):
    b = QPushButton(text)
    menu = QMenu(b)
    for label, slot in actions:
        menu.addAction(label).triggered.connect(lambda _=False, s=slot: s())
    b.setMenu(menu)
    return b


def combo(items):
''')
sub(M, "    def assign(self):\n", "    def assign(self, department):\n")
sub(M, "self.store.set_department(selected, self.assign_to.currentData())",
    "self.store.set_department(selected, department)")

# theme toggle moves into the footer, smaller controls
sub("price_studio/app.py", "window.statusBar().addPermanentWidget(toggle)",
    "window.footer.addWidget(toggle)")
sub("price_studio/ui/theme.py", "QTableView { background",
    """QLineEdit, QComboBox, QAbstractSpinBox, QPushButton { min-height: 30px; }
QPushButton { padding: 0 14px; }

QTableView { background""")

for path, text in files.items():
    Path(path).write_text(text, encoding="utf-8")
Path("price_studio/core/scenarios.py").write_text('''"""Named rule sets, stored locally as JSON."""
import json
import os
from pathlib import Path


def _path() -> Path:
    return Path(os.getenv("APPDATA") or Path.home()) / "PriceStudio" / "scenarios.json"


def load_all() -> dict:
    try:
        data = json.loads(_path().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def save(name: str, states: dict) -> None:
    path = _path()
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps({**load_all(), name: states}, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)
''', encoding="utf-8")
print("OK: UI updated")