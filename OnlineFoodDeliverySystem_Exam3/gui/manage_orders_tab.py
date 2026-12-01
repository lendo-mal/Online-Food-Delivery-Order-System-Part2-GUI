"""manage_orders_tab.py - Customer Console > Manage Existing Orders (CRUD)."""

import sqlite3

from PyQt6.QtWidgets import (QGroupBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout,
                             QWidget)

from utils import peso
from gui.meal_customizer import ItemDialog
from gui.widgets import (OrdersTable, ask_yes_no, make_cell, make_items_table,
                         show_error, show_info)


class ManageOrdersTab(QWidget):
    def __init__(self, db):
        super().__init__()
        self.db = db
        self.order = None                       # the Order object being managed

        self.orders_table = OrdersTable()
        self.status_label = QLabel("Select an order above.")
        self.status_label.setObjectName("summary")
        self.hint_label = QLabel()
        self.hint_label.setObjectName("hint")
        self.items_table = make_items_table()
        self.total_label = QLabel()
        self.total_label.setObjectName("summary")

        self.add_button = QPushButton("Add Item")
        self.modify_button = QPushButton("Modify Selected Item")
        self.remove_button = QPushButton("Remove Selected Item")
        self.cancel_button = QPushButton("Cancel Order")
        self.cancel_button.setObjectName("danger")

        buttons_row = QHBoxLayout()
        for button in (self.add_button, self.modify_button, self.remove_button):
            buttons_row.addWidget(button)
        buttons_row.addStretch()
        buttons_row.addWidget(self.cancel_button)

        box = QGroupBox("Selected Order")
        box_layout = QVBoxLayout(box)
        box_layout.addWidget(self.status_label)
        box_layout.addWidget(self.hint_label)
        box_layout.addWidget(self.items_table)
        box_layout.addWidget(self.total_label)
        box_layout.addLayout(buttons_row)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("All orders (newest first):"))
        layout.addWidget(self.orders_table, 1)
        layout.addWidget(box, 2)

        self.orders_table.itemSelectionChanged.connect(self._on_order_selected)
        self.add_button.clicked.connect(self.add_item)
        self.modify_button.clicked.connect(self.modify_item)
        self.remove_button.clicked.connect(self.remove_item)
        self.cancel_button.clicked.connect(self.cancel_order)
        self._show_order()

    # ---------------- loading ----------------
    def refresh(self):
        keep_id = self.order.order_id if self.order else None
        try:
            self.orders_table.load_orders(self.db.get_orders())
        except (sqlite3.Error, ValueError) as error:
            show_error(self, f"Could not load orders.\n\n{error}")
            return
        if keep_id is not None:
            self.orders_table.select_order_id(keep_id)
        if self.orders_table.selected_order_id() is None:
            self.order = None
            self._show_order()

    def _on_order_selected(self):
        order_id = self.orders_table.selected_order_id()
        if order_id is None:
            return
        self._load_order(order_id)

    def _load_order(self, order_id):
        try:
            self.order = self.db.get_order(order_id)
        except (sqlite3.Error, ValueError) as error:
            show_error(self, f"Could not load the order.\n\n{error}")
            self.order = None
        self._show_order()

    def _show_order(self):
        """Fill the lower half of the screen from self.order."""
        self.items_table.setRowCount(0)
        editable = self.order is not None and self.order.can_customer_edit()
        for button in (self.add_button, self.modify_button,
                       self.remove_button, self.cancel_button):
            button.setEnabled(editable)

        if self.order is None:
            self.status_label.setText("Select an order above.")
            self.hint_label.setText("")
            self.total_label.setText("")
            return

        self.status_label.setText(f"Order #{self.order.order_id} - {self.order.customer_name} - "
                                  f"{self.order.restaurant} - {self.order.order_type} - "
                                  f"Status: {self.order.status}")
        self.hint_label.setText("" if editable else self.order.get_edit_block_message())
        for item in self.order.items:
            row = self.items_table.rowCount()
            self.items_table.insertRow(row)
            self.items_table.setItem(row, 0, make_cell(item.menu_item.name))
            self.items_table.setItem(row, 1, make_cell(item.get_description()))
            self.items_table.setItem(row, 2, make_cell(item.quantity))
            self.items_table.setItem(row, 3, make_cell(peso(item.get_unit_price()), True))
            self.items_table.setItem(row, 4, make_cell(peso(item.get_line_total()), True))
        self.total_label.setText(
            f"Subtotal: {peso(self.order.get_subtotal())}    "
            f"Delivery fee: {peso(self.order.get_delivery_fee())}    "
            f"TOTAL: {peso(self.order.get_total())}")

    # ---------------- saving ----------------
    def _save(self, success_message):
        """Update the saved record. On failure, reload the order from the database."""
        try:
            saved = self.db.update_order(self.order)
        except sqlite3.Error as error:
            show_error(self, f"The change could not be saved.\n\n{error}")
            saved = False
        order_id = self.order.order_id
        if saved:
            show_info(self, success_message)
        else:
            show_error(self, "The change was not saved.")
        self.refresh()
        self._load_order(order_id)

    def _selected_item_index(self):
        row = self.items_table.currentRow()
        if row < 0:
            show_error(self, "Please select an item in the table first.")
            return None
        return row

    # ---------------- the four operations ----------------
    def add_item(self):
        dialog = ItemDialog(self, self.order.restaurant, "Add Item")
        if dialog.exec() == 0:
            return
        try:
            self.order.add_item(dialog.result_item)
        except ValueError as error:
            show_error(self, str(error))
            self._load_order(self.order.order_id)
            return
        self._save("Item added. The order total was updated.")

    def modify_item(self):
        index = self._selected_item_index()
        if index is None:
            return
        old_item = self.order.items[index]
        dialog = ItemDialog(self, self.order.restaurant, "Modify Item", old_item)
        if dialog.exec() == 0:
            return
        try:
            self.order.replace_item(index, dialog.result_item)
        except ValueError as error:
            show_error(self, str(error))
            self._load_order(self.order.order_id)
            return
        self._save("Item modified. The order total was updated.")

    def remove_item(self):
        index = self._selected_item_index()
        if index is None:
            return
        name = self.order.items[index].menu_item.name
        if not ask_yes_no(self, f"Remove '{name}' from this order?"):
            return
        try:
            self.order.remove_item(index)
        except ValueError as error:
            show_error(self, str(error))
            self._load_order(self.order.order_id)
            return
        self._save("Item removed. The order total was updated.")

    def cancel_order(self):
        if not ask_yes_no(self, f"Cancel Order #{self.order.order_id}? This cannot be undone."):
            return
        try:
            self.order.cancel_by_customer()
        except ValueError as error:
            show_error(self, str(error))
            self._load_order(self.order.order_id)
            return
        self._save(f"Order #{self.order.order_id} has been cancelled.")
