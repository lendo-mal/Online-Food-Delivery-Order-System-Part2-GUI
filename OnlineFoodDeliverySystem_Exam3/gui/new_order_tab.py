"""new_order_tab.py - Customer Console > Set Up a New Order."""

import sqlite3

from PyQt6.QtWidgets import (QComboBox, QDoubleSpinBox, QFormLayout, QGroupBox,
                             QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout,
                             QWidget)

from menu_data import get_restaurant_names
from models.delivery_order import DeliveryOrder
from models.pickup_order import PickupOrder
from utils import peso
from gui.meal_customizer import MealCustomizer
from gui.widgets import ask_yes_no, make_cell, make_items_table, show_error, show_receipt


class NewOrderTab(QWidget):
    def __init__(self, db):
        super().__init__()
        self.db = db
        self.cart = []                                # list of OrderItem objects
        self._build_ui()
        self._on_type_changed()
        self._update_zone_label()
        self._refresh_cart()

    # ---------------- screen layout ----------------
    def _build_ui(self):
        # --- 1. order details ---
        self.type_combo = QComboBox()
        self.type_combo.addItems(["Delivery", "Pickup"])
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Your name")
        self.address_edit = QLineEdit()
        self.address_edit.setPlaceholderText("Address / landmark")
        self.distance_spin = QDoubleSpinBox()
        self.distance_spin.setRange(0.0, 100.0)
        self.distance_spin.setDecimals(1)
        self.distance_spin.setSingleStep(0.5)
        self.distance_spin.setSuffix(" km")
        self.distance_spin.setValue(1.0)
        self.zone_label = QLabel()

        details_box = QGroupBox("1. Order Details")
        details_form = QFormLayout(details_box)
        details_form.addRow("Order type:", self.type_combo)
        details_form.addRow("Your name:", self.name_edit)
        details_form.addRow("Address:", self.address_edit)
        details_form.addRow("Distance:", self.distance_spin)
        details_form.addRow("", self.zone_label)

        # --- 2. restaurant and meal ---
        self.restaurant_combo = QComboBox()
        self.restaurant_combo.addItems(get_restaurant_names())
        self._current_restaurant = self.restaurant_combo.currentText()
        self.customizer = MealCustomizer()
        self.customizer.set_restaurant(self._current_restaurant)
        add_button = QPushButton("Add to Order")
        add_button.setObjectName("primary")

        meal_box = QGroupBox("2. Restaurant and Meal")
        meal_layout = QVBoxLayout(meal_box)
        restaurant_row = QFormLayout()
        restaurant_row.addRow("Restaurant:", self.restaurant_combo)
        meal_layout.addLayout(restaurant_row)
        meal_layout.addWidget(self.customizer)
        meal_layout.addWidget(add_button)

        # --- 3. the order (cart) ---
        self.cart_table = make_items_table()
        remove_button = QPushButton("Remove Selected")
        clear_button = QPushButton("Clear All")
        self.summary_label = QLabel()
        self.summary_label.setObjectName("summary")
        self.place_button = QPushButton("Place Order")
        self.place_button.setObjectName("primary")

        buttons_row = QHBoxLayout()
        buttons_row.addWidget(remove_button)
        buttons_row.addWidget(clear_button)
        buttons_row.addStretch()

        cart_box = QGroupBox("3. Your Order (review before placing)")
        cart_layout = QVBoxLayout(cart_box)
        cart_layout.addWidget(self.cart_table)
        cart_layout.addLayout(buttons_row)
        cart_layout.addWidget(self.summary_label)
        cart_layout.addWidget(self.place_button)

        left = QVBoxLayout()
        left.addWidget(details_box)
        left.addWidget(meal_box)
        left.addStretch()

        main_layout = QHBoxLayout(self)
        main_layout.addLayout(left, 1)
        main_layout.addWidget(cart_box, 1)

        # --- connect signals ---
        self.type_combo.currentIndexChanged.connect(self._on_type_changed)
        self.distance_spin.valueChanged.connect(self._on_distance_changed)
        self.restaurant_combo.activated.connect(self._on_restaurant_chosen)
        add_button.clicked.connect(self.add_to_cart)
        remove_button.clicked.connect(self.remove_selected)
        clear_button.clicked.connect(self.clear_cart)
        self.place_button.clicked.connect(self.place_order)

    def refresh(self):
        """Nothing to reload: this tab keeps its own cart."""

    # ---------------- reacting to the form ----------------
    def _is_delivery(self):
        return self.type_combo.currentText() == "Delivery"

    def _on_type_changed(self):
        delivery = self._is_delivery()
        self.address_edit.setEnabled(delivery)
        self.distance_spin.setEnabled(delivery)
        self._update_zone_label()
        self._update_summary()

    def _on_distance_changed(self):
        self._update_zone_label()
        self._update_summary()

    def _update_zone_label(self):
        self.zone_label.setObjectName("")
        if not self._is_delivery():
            self.zone_label.setText("Pickup: no delivery fee.")
            return
        try:
            zone, fee = DeliveryOrder.find_zone(self.distance_spin.value())
            self.zone_label.setText(f"{zone} - delivery fee {peso(fee)}")
        except ValueError as error:
            self.zone_label.setText(str(error))

    def _on_restaurant_chosen(self):
        new_restaurant = self.restaurant_combo.currentText()
        if new_restaurant == self._current_restaurant:
            return
        if self.cart and not ask_yes_no(
                self, "Changing the restaurant will clear your current order. Continue?"):
            self.restaurant_combo.setCurrentText(self._current_restaurant)
            return
        self.cart.clear()
        self._current_restaurant = new_restaurant
        self.customizer.set_restaurant(new_restaurant)
        self._refresh_cart()

    # ---------------- the cart ----------------
    def add_to_cart(self):
        try:
            self.cart.append(self.customizer.get_order_item())
        except ValueError as error:
            show_error(self, str(error))
            return
        self._refresh_cart()

    def remove_selected(self):
        row = self.cart_table.currentRow()
        if row < 0:
            show_error(self, "Please select a meal in your order first.")
            return
        self.cart.pop(row)
        self._refresh_cart()

    def clear_cart(self):
        if self.cart and ask_yes_no(self, "Remove all meals from your order?"):
            self.cart.clear()
            self._refresh_cart()

    def _refresh_cart(self):
        self.cart_table.setRowCount(0)
        for item in self.cart:
            row = self.cart_table.rowCount()
            self.cart_table.insertRow(row)
            self.cart_table.setItem(row, 0, make_cell(item.menu_item.name))
            self.cart_table.setItem(row, 1, make_cell(item.get_description()))
            self.cart_table.setItem(row, 2, make_cell(item.quantity))
            self.cart_table.setItem(row, 3, make_cell(peso(item.get_unit_price()), True))
            self.cart_table.setItem(row, 4, make_cell(peso(item.get_line_total()), True))
        self._update_summary()

    def _update_summary(self):
        subtotal = sum(item.get_line_total() for item in self.cart)
        fee_text = "-"
        total = subtotal
        if self._is_delivery():
            try:
                fee = DeliveryOrder.find_zone(self.distance_spin.value())[1]
                fee_text = peso(fee)
                total += fee
            except ValueError:
                fee_text = "invalid distance"
        else:
            fee_text = peso(0)
        self.summary_label.setText(f"Subtotal: {peso(subtotal)}    "
                                   f"Delivery fee: {fee_text}    TOTAL: {peso(total)}")

    # ---------------- placing the order ----------------
    def _build_order(self):
        """Create a DeliveryOrder or PickupOrder object (may raise ValueError)."""
        if not self.cart:
            raise ValueError("Your order is empty. Please add at least one meal.")
        name = self.name_edit.text()
        restaurant = self._current_restaurant
        if self._is_delivery():
            return DeliveryOrder(name, restaurant, self.address_edit.text(),
                                 self.distance_spin.value(), items=self.cart)
        return PickupOrder(name, restaurant, items=self.cart)

    def place_order(self):
        try:
            order = self._build_order()
        except ValueError as error:
            show_error(self, str(error))
            return
        if not ask_yes_no(self, f"Place this order?\n\nTotal: {peso(order.get_total())}"):
            return
        try:
            self.db.insert_order(order)
        except sqlite3.Error as error:
            show_error(self, f"The order could not be saved.\n\n{error}")
            return
        show_receipt(self, order.get_receipt_text("RECEIPT"), f"Receipt - Order #{order.order_id}")
        self._reset_form()

    def _reset_form(self):
        self.cart.clear()
        self.name_edit.clear()
        self.address_edit.clear()
        self.distance_spin.setValue(1.0)
        self.customizer.reset()
        self._refresh_cart()
