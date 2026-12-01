"""meal_customizer.py - the widget where a customer picks and customizes a meal."""

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (QComboBox, QDialog, QDialogButtonBox, QFormLayout, QLabel,
                             QListWidget, QListWidgetItem, QSpinBox, QVBoxLayout, QWidget)

import config
from menu_data import get_menu
from models.order_item import OrderItem
from utils import peso
from gui.widgets import show_error


def option_label(name, price):
    """Text shown in a drop-down, e.g. 'Large (+₱20.00)'."""
    if price == 0:
        return name
    return f"{name} (+{peso(price)})"


class MealCustomizer(QWidget):
    """Choose a meal, size, drink, side, extras and quantity.

    Call set_restaurant() first. get_order_item() returns an OrderItem.
    """

    def __init__(self):
        super().__init__()
        self._menu = []

        self.meal_combo = QComboBox()
        self.size_combo = QComboBox()
        self.drink_combo = QComboBox()
        self.side_combo = QComboBox()
        self.extras_list = QListWidget()
        self.extras_list.setMaximumHeight(90)
        self.quantity_spin = QSpinBox()
        self.quantity_spin.setRange(config.MIN_QUANTITY, config.MAX_QUANTITY)
        self.price_label = QLabel()
        self.price_label.setObjectName("summary")

        form = QFormLayout(self)
        form.setContentsMargins(0, 0, 0, 0)
        form.addRow("Combo meal:", self.meal_combo)
        form.addRow("Size:", self.size_combo)
        form.addRow("Drink:", self.drink_combo)
        form.addRow("Side dish:", self.side_combo)
        form.addRow("Extras:", self.extras_list)
        form.addRow("Quantity:", self.quantity_spin)
        form.addRow("", self.price_label)

        self.meal_combo.currentIndexChanged.connect(self._fill_options)
        self.size_combo.currentIndexChanged.connect(self._update_price)
        self.drink_combo.currentIndexChanged.connect(self._update_price)
        self.side_combo.currentIndexChanged.connect(self._update_price)
        self.extras_list.itemChanged.connect(self._update_price)
        self.quantity_spin.valueChanged.connect(self._update_price)

    # ---------------- filling the drop-downs ----------------
    def set_restaurant(self, restaurant_name):
        self._menu = get_menu(restaurant_name)
        self.meal_combo.blockSignals(True)
        self.meal_combo.clear()
        for meal in self._menu:
            self.meal_combo.addItem(f"{meal.name} - {peso(meal.price)}", meal.item_id)
        self.meal_combo.blockSignals(False)
        self._fill_options()

    def _current_meal(self):
        index = self.meal_combo.currentIndex()
        if index < 0:
            return None
        return self._menu[index]

    def _fill_options(self):
        meal = self._current_meal()
        if meal is None:
            return
        for combo, group in ((self.size_combo, "size"), (self.drink_combo, "drink"),
                             (self.side_combo, "side")):
            combo.blockSignals(True)
            combo.clear()
            for code, (name, price) in meal.get_options(group).items():
                combo.addItem(option_label(name, price), code)
            combo.blockSignals(False)

        self.extras_list.blockSignals(True)
        self.extras_list.clear()
        for code, (name, price) in meal.get_options("extra").items():
            row = QListWidgetItem(option_label(name, price))
            row.setFlags(row.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            row.setCheckState(Qt.CheckState.Unchecked)
            row.setData(Qt.ItemDataRole.UserRole, code)
            self.extras_list.addItem(row)
        self.extras_list.blockSignals(False)
        self._update_price()

    # ---------------- reading the choices ----------------
    def _checked_extra_codes(self):
        codes = []
        for index in range(self.extras_list.count()):
            row = self.extras_list.item(index)
            if row.checkState() == Qt.CheckState.Checked:
                codes.append(row.data(Qt.ItemDataRole.UserRole))
        return codes

    def get_order_item(self):
        """Build an OrderItem from the current choices (may raise ValueError)."""
        meal = self._current_meal()
        if meal is None:
            raise ValueError("Please select a meal.")
        return OrderItem(meal, self.size_combo.currentData(), self.drink_combo.currentData(),
                         self.side_combo.currentData(), self._checked_extra_codes(),
                         self.quantity_spin.value())

    def _update_price(self):
        try:
            item = self.get_order_item()
            self.price_label.setText(f"Each: {peso(item.get_unit_price())}   "
                                     f"Total: {peso(item.get_line_total())}")
        except ValueError:
            self.price_label.setText("")

    def reset(self):
        """Back to the first meal with default choices."""
        if self.meal_combo.count() > 0:
            self.meal_combo.setCurrentIndex(0)
        self._fill_options()
        self.quantity_spin.setValue(config.MIN_QUANTITY)

    # ---------------- editing an existing item ----------------
    def load_item(self, order_item):
        """Show the choices of an existing OrderItem (used by Modify Item)."""
        meal_index = self.meal_combo.findData(order_item.menu_item.item_id)
        if meal_index >= 0:
            self.meal_combo.setCurrentIndex(meal_index)
        self._fill_options()
        self.size_combo.setCurrentIndex(self.size_combo.findData(order_item.size_code))
        self.drink_combo.setCurrentIndex(self.drink_combo.findData(order_item.drink_code))
        self.side_combo.setCurrentIndex(self.side_combo.findData(order_item.side_code))
        for index in range(self.extras_list.count()):
            row = self.extras_list.item(index)
            checked = row.data(Qt.ItemDataRole.UserRole) in order_item.extra_codes
            row.setCheckState(Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked)
        self.quantity_spin.setValue(order_item.quantity)


class ItemDialog(QDialog):
    """Pop-up window used to add a new item or modify an existing one."""

    def __init__(self, parent, restaurant_name, title, existing_item=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(460)
        self.result_item = None

        self.customizer = MealCustomizer()
        self.customizer.set_restaurant(restaurant_name)
        if existing_item is not None:
            self.customizer.load_item(existing_item)

        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok |
                                   QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(f"Restaurant: {restaurant_name}"))
        layout.addWidget(self.customizer)
        layout.addWidget(buttons)

    def accept(self):
        try:
            self.result_item = self.customizer.get_order_item()
        except ValueError as error:
            show_error(self, str(error))
            return
        super().accept()
