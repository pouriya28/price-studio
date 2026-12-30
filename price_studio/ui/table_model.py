from decimal import Decimal

from PySide6.QtCore import QAbstractTableModel, QSortFilterProxyModel, Qt
from PySide6.QtGui import QColor

from price_studio.core.pricing import Result, calculate

HEADERS = ["", "کد", "نام کالا", "گروه", "قیمت قبل", "قیمت بعد", "اختلاف", "درصد", "هشدار",
           "دپارتمان"]
CHECK, NEW = 0, 5


def normalize(text: str) -> str:
    """Unify Arabic/Persian letters for searching only; stored data is untouched."""
    return text.replace("ي", "ی").replace("ك", "ک").casefold().strip()


class ProductModel(QAbstractTableModel):
    def __init__(self):
        super().__init__()
        self.products, self.checked, self.overrides, self.results = [], set(), {}, {}
        self.departments = {}
        self.rules = {}  # department -> (Change, Rounding); "" is the general rule

    def load(self, products):
        self.beginResetModel()
        self.products = products
        self.checked, self.overrides, self.results = set(), {}, {}
        self.endResetModel()

    def rowCount(self, parent=None):
        return len(self.products)

    def columnCount(self, parent=None):
        return len(HEADERS)

    def department(self, p) -> str:
        return self.departments.get((p.code, p.name), "")

    def rule_for(self, p):
        return self.rules.get(self.department(p)) or self.rules.get("")

    def result(self, p) -> Result:
        return self.results.get(p.code, Result(p.price, p.price))

    def recalculate(self):
        self.results = {}
        for p in self.products:
            if p.code not in self.checked:
                continue
            if p.code in self.overrides:
                self.results[p.code] = Result(p.price, self.overrides[p.code], "ویرایش دستی")
            elif rule := self.rule_for(p):
                self.results[p.code] = calculate(p.price, *rule)
        if self.products:
            self.dataChanged.emit(self.index(0, 0),
                                  self.index(len(self.products) - 1, len(HEADERS) - 1))

    def set_checked(self, codes, state: bool):
        self.checked = self.checked | set(codes) if state else self.checked - set(codes)
        self.recalculate()

    def changed(self):
        return [(p, self.results[p.code]) for p in self.products
                if p.code in self.results and self.results[p.code].new != p.price]

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return HEADERS[section]

    def data(self, index, role=Qt.DisplayRole):
        p, col = self.products[index.row()], index.column()
        r = self.result(p)
        diff = r.new - r.old
        if col == CHECK:
            if role == Qt.CheckStateRole:
                return Qt.Checked if p.code in self.checked else Qt.Unchecked
            return int(p.code in self.checked) if role == Qt.UserRole else None
        percent = diff * 100 / r.old if r.old else Decimal(0)
        values = [None, p.code, p.name, p.group, r.old, r.new, diff, percent, r.warning,
                  self.department(p)]
        value = values[col]
        if role == Qt.UserRole:  # sort key
            if col == 1 and p.code.isdigit():
                return int(p.code)
            return float(value) if isinstance(value, Decimal) else value
        if role in (Qt.DisplayRole, Qt.EditRole):
            if col == 7:
                return f"{value:.1f}٪"
            return f"{int(value):,}" if isinstance(value, Decimal) else value
        if role == Qt.ForegroundRole and col in (5, 6, 7) and diff:
            return QColor("#0f9d58" if diff > 0 else "#d93025")
        if role == Qt.BackgroundRole and r.warning:
            return QColor(255, 180, 60, 40)

    def flags(self, index):
        flags = Qt.ItemIsEnabled | Qt.ItemIsSelectable
        if index.column() == CHECK:
            flags |= Qt.ItemIsUserCheckable
        if index.column() == NEW and self.products[index.row()].code in self.checked:
            flags |= Qt.ItemIsEditable
        return flags

    def setData(self, index, value, role=Qt.EditRole):
        code = self.products[index.row()].code
        if role == Qt.CheckStateRole and index.column() == CHECK:
            self.set_checked([code], Qt.CheckState(value) == Qt.Checked)
            return True
        if role == Qt.EditRole and index.column() == NEW:
            text = str(value).replace(",", "").replace("٬", "").strip()
            if not text:
                self.overrides.pop(code, None)  # empty input restores the rule
            elif text.isdecimal() and int(text) > 0:
                self.overrides[code] = Decimal(int(text))
            else:
                return False
            self.recalculate()
            return True
        return False


class ProductFilter(QSortFilterProxyModel):
    def __init__(self, model):
        super().__init__()
        self.text, self.group, self.department = "", None, None
        self.setSourceModel(model)
        self.setSortRole(Qt.UserRole)

    def apply(self, text, group, department):
        self.text, self.group, self.department = normalize(text), group, department
        self.invalidate()

    def filterAcceptsRow(self, row, parent):
        model = self.sourceModel()
        p = model.products[row]
        return ((self.group is None or p.group == self.group)
                and (self.department is None or model.department(p) == self.department)
                and self.text in normalize(f"{p.code} {p.name}"))

    def visible_codes(self):
        products = self.sourceModel().products
        return [products[self.mapToSource(self.index(i, 0)).row()].code
                for i in range(self.rowCount())]
