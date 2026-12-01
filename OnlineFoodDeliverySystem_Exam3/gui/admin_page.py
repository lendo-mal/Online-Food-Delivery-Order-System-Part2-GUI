"""admin_page.py - Admin / Staff Delivery Dispatch Console (four tabs)."""

import sqlite3

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (QComboBox, QGroupBox, QHBoxLayout, QLabel, QPushButton,
                             QTabWidget, QVBoxLayout, QWidget)

import config
from utils import peso
from gui.widgets import (OrdersTable, ask_yes_no, make_cell, make_monospace_box,
                         make_read_only_table, show_error, show_info)


class PendingOrdersTab(QWidget):
    """View orders that still need processing (not Delivered / Cancelled)."""

    def __init__(self, db):
        super().__init__()
        self.db = db
        self.table = OrdersTable()
        self.details = make_monospace_box()
        refresh_button = QPushButton("Refresh")

        top_row = QHBoxLayout()
        top_row.addWidget(QLabel("Orders awaiting processing:"))
        top_row.addStretch()
        top_row.addWidget(refresh_button)

        layout = QVBoxLayout(self)
        layout.addLayout(top_row)
        layout.addWidget(self.table, 1)
        layout.addWidget(QLabel("Select an order to see its full details:"))
        layout.addWidget(self.details, 2)

        refresh_button.clicked.connect(self.refresh)
        self.table.itemSelectionChanged.connect(self._show_details)

    def refresh(self):
        try:
            self.table.load_orders(self.db.get_active_orders())
        except (sqlite3.Error, ValueError) as error:
            show_error(self, f"Could not load orders.\n\n{error}")
        self.details.clear()

    def _show_details(self):
        order_id = self.table.selected_order_id()
        if order_id is None:
            self.details.clear()
            return
        order = self.db.get_order(order_id)
        if order is not None:
            self.details.setPlainText(order.get_receipt_text("ORDER DETAILS"))


class AssignRiderTab(QWidget):
    """Assign an available rider to a delivery order."""

    def __init__(self, db):
        super().__init__()
        self.db = db
        self.table = OrdersTable()
        self.info_label = QLabel("Select a delivery order.")
        self.info_label.setObjectName("summary")
        self.rider_combo = QComboBox()
        self.assign_button = QPushButton("Assign Rider")
        self.assign_button.setObjectName("primary")

        box = QGroupBox("Rider")
        box_layout = QVBoxLayout(box)
        box_layout.addWidget(self.info_label)
        row = QHBoxLayout()
        row.addWidget(QLabel("Available riders:"))
        row.addWidget(self.rider_combo, 1)
        row.addWidget(self.assign_button)
        box_layout.addLayout(row)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Delivery orders that are not finished yet "
                                "(pickup orders do not need a rider):"))
        layout.addWidget(self.table, 1)
        layout.addWidget(box)

        self.table.itemSelectionChanged.connect(self._show_current_rider)
        self.assign_button.clicked.connect(self.assign_rider)

    def refresh(self):
        self.rider_combo.clear()
        for rider in config.RIDERS:
            if rider["available"]:                 # only available riders are listed
                self.rider_combo.addItem(f"#{rider['rider_id']} - {rider['name']}", rider)
        try:
            orders = [order for order in self.db.get_active_orders()
                      if order.can_assign_rider()]
        except (sqlite3.Error, ValueError) as error:
            show_error(self, f"Could not load orders.\n\n{error}")
            return
        self.table.load_orders(orders)
        self.info_label.setText("Select a delivery order.")

    def _show_current_rider(self):
        order_id = self.table.selected_order_id()
        if order_id is None:
            return
        order = self.db.get_order(order_id)
        if order is None:
            return
        if order.rider is None:
            self.info_label.setText(f"Order #{order_id}: no rider assigned yet.")
        else:
            self.info_label.setText(f"Order #{order_id}: rider #{order.rider['rider_id']} "
                                    f"{order.rider['name']}")

    def assign_rider(self):
        order_id = self.table.selected_order_id()
        if order_id is None:
            show_error(self, "Please select an order first.")
            return
        rider = self.rider_combo.currentData()
        if rider is None:
            show_error(self, "No riders are available right now.")
            return
        try:
            order = self.db.get_order(order_id)
            if order.rider is not None and not ask_yes_no(
                    self, f"Order #{order_id} already has rider {order.rider['name']}.\n"
                          f"Change the assigned rider?"):
                return
            order.assign_rider(rider)
            self.db.update_order(order)
        except (ValueError, sqlite3.Error) as error:
            show_error(self, str(error))
            return
        show_info(self, f"Rider {rider['name']} was assigned to Order #{order_id}.")
        self.refresh()
        self.table.select_order_id(order_id)


class UpdateStatusTab(QWidget):
    """Move an order to its next status."""

    def __init__(self, db):
        super().__init__()
        self.db = db
        self.table = OrdersTable()
        self.current_label = QLabel("Select an order.")
        self.current_label.setObjectName("summary")
        self.status_combo = QComboBox()
        self.update_button = QPushButton("Update Status")
        self.update_button.setObjectName("primary")

        box = QGroupBox("Status")
        box_layout = QVBoxLayout(box)
        box_layout.addWidget(self.current_label)
        row = QHBoxLayout()
        row.addWidget(QLabel("New status:"))
        row.addWidget(self.status_combo, 1)
        row.addWidget(self.update_button)
        box_layout.addLayout(row)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Orders that are not finished yet:"))
        layout.addWidget(self.table, 1)
        layout.addWidget(box)

        self.table.itemSelectionChanged.connect(self._show_status_choices)
        self.update_button.clicked.connect(self.update_status)

    def refresh(self):
        try:
            self.table.load_orders(self.db.get_active_orders())
        except (sqlite3.Error, ValueError) as error:
            show_error(self, f"Could not load orders.\n\n{error}")
            return
        self.status_combo.clear()
        self.current_label.setText("Select an order.")

    def _show_status_choices(self):
        self.status_combo.clear()
        order_id = self.table.selected_order_id()
        if order_id is None:
            return
        order = self.db.get_order(order_id)
        if order is None:
            return
        self.current_label.setText(f"Order #{order_id} ({order.order_type}) - "
                                   f"current status: {order.status}")
        self.status_combo.addItems(order.get_next_statuses())   # only valid next steps

    def update_status(self):
        order_id = self.table.selected_order_id()
        if order_id is None:
            show_error(self, "Please select an order first.")
            return
        new_status = self.status_combo.currentText()
        if new_status == "":
            show_error(self, "There is no status to change to.")
            return
        if new_status == "Cancelled" and not ask_yes_no(self, f"Cancel Order #{order_id}?"):
            return
        try:
            order = self.db.get_order(order_id)
            order.update_status(new_status)
            self.db.update_order(order)
        except (ValueError, sqlite3.Error) as error:
            show_error(self, str(error))
            return
        show_info(self, f"Order #{order_id} is now '{new_status}'.")
        self.refresh()


class DailyReportTab(QWidget):
    """Report of today's orders, calculated from the saved records."""

    def __init__(self, db):
        super().__init__()
        self.db = db
        self.date_label = QLabel()
        self.date_label.setObjectName("summary")
        self.table = make_read_only_table(["Item", "Value"])
        refresh_button = QPushButton("Refresh Report")
        refresh_button.setObjectName("primary")

        layout = QVBoxLayout(self)
        layout.addWidget(self.date_label)
        layout.addWidget(self.table, 1)
        layout.addWidget(refresh_button)
        refresh_button.clicked.connect(self.refresh)

    def refresh(self):
        try:
            report = self.db.get_daily_report()
        except sqlite3.Error as error:
            show_error(self, f"Could not create the report.\n\n{error}")
            return
        self.date_label.setText(f"Daily Delivery Report - {report['date']}")
        rows = [
            ("Total orders received today", report["received"]),
            ("Completed orders", report["completed"]),
            ("Cancelled orders", report["cancelled"]),
            ("Pending orders", report["pending"]),
            ("In progress (other statuses)", report["in_progress"]),
            ("Delivery orders", report["deliveries"]),
            ("Pickup orders", report["pickups"]),
            ("Total sales (completed orders only)", peso(report["sales"])),
            ("Delivery fees collected (completed orders)", peso(report["fees"])),
        ]
        self.table.setRowCount(0)
        for label, value in rows:
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, make_cell(label))
            self.table.setItem(row, 1, make_cell(value, align_right=True))


class AdminPage(QWidget):
    logout_requested = pyqtSignal()

    def __init__(self, db):
        super().__init__()
        title = QLabel("DELIVERY DISPATCH CONSOLE")
        title.setObjectName("title")
        logout_button = QPushButton("Logout")
        logout_button.clicked.connect(self.logout_requested.emit)

        header = QHBoxLayout()
        header.addWidget(title)
        header.addStretch()
        header.addWidget(logout_button)

        self.tabs = QTabWidget()
        self.tabs.addTab(PendingOrdersTab(db), "View Pending Orders")
        self.tabs.addTab(AssignRiderTab(db), "Assign Rider to Order")
        self.tabs.addTab(UpdateStatusTab(db), "Update Delivery Status")
        self.tabs.addTab(DailyReportTab(db), "Daily Delivery Report")
        self.tabs.currentChanged.connect(self._refresh_tab)

        layout = QVBoxLayout(self)
        layout.addLayout(header)
        layout.addWidget(self.tabs)

    def _refresh_tab(self, index):
        self.tabs.widget(index).refresh()

    def refresh(self):
        self._refresh_tab(self.tabs.currentIndex())
