"""recent_orders_tab.py - Customer Console > View Recent Orders."""

import sqlite3

from PyQt6.QtWidgets import (QCheckBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout,
                             QWidget)

from gui.widgets import OrdersTable, make_monospace_box, show_error

RECENT_LIMIT = 10


class RecentOrdersTab(QWidget):
    def __init__(self, db):
        super().__init__()
        self.db = db

        self.table = OrdersTable()
        self.details = make_monospace_box()
        self.show_all_check = QCheckBox("Show all orders (default: latest "
                                        f"{RECENT_LIMIT})")
        refresh_button = QPushButton("Refresh")

        top_row = QHBoxLayout()
        top_row.addWidget(self.show_all_check)
        top_row.addStretch()
        top_row.addWidget(refresh_button)

        layout = QVBoxLayout(self)
        layout.addLayout(top_row)
        layout.addWidget(self.table, 1)
        layout.addWidget(QLabel("Select an order to see its full details:"))
        layout.addWidget(self.details, 2)

        refresh_button.clicked.connect(self.refresh)
        self.show_all_check.stateChanged.connect(self.refresh)
        self.table.itemSelectionChanged.connect(self._show_details)

    def refresh(self):
        limit = None if self.show_all_check.isChecked() else RECENT_LIMIT
        try:
            orders = self.db.get_orders(limit)
        except (sqlite3.Error, ValueError) as error:
            show_error(self, f"Could not load orders.\n\n{error}")
            return
        self.table.load_orders(orders)
        self.details.clear()

    def _show_details(self):
        order_id = self.table.selected_order_id()
        if order_id is None:
            self.details.clear()
            return
        try:
            order = self.db.get_order(order_id)
        except (sqlite3.Error, ValueError) as error:
            show_error(self, f"Could not load the order.\n\n{error}")
            return
        if order is not None:
            self.details.setPlainText(order.get_receipt_text("ORDER DETAILS"))
