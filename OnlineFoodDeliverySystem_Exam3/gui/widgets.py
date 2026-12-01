"""widgets.py - small reusable pieces: message boxes, orders table, receipt window."""

from PyQt6.QtGui import QFontDatabase
from PyQt6.QtWidgets import (QAbstractItemView, QDialog, QHeaderView, QMessageBox,
                             QPlainTextEdit, QPushButton, QTableWidget,
                             QTableWidgetItem, QVBoxLayout)
from PyQt6.QtCore import Qt

from utils import peso


def show_error(parent, message):
    QMessageBox.warning(parent, "Error", message)


def show_info(parent, message):
    QMessageBox.information(parent, "Success", message)


def ask_yes_no(parent, message):
    answer = QMessageBox.question(parent, "Please confirm", message)
    return answer == QMessageBox.StandardButton.Yes


def make_monospace_box():
    """A read-only text box with a fixed-width font (for receipts)."""
    box = QPlainTextEdit()
    box.setReadOnly(True)
    box.setFont(QFontDatabase.systemFont(QFontDatabase.SystemFont.FixedFont))
    return box


def show_receipt(parent, text, title="Receipt"):
    """Open a small window that shows the receipt text."""
    dialog = QDialog(parent)
    dialog.setWindowTitle(title)
    dialog.resize(520, 560)
    layout = QVBoxLayout(dialog)
    box = make_monospace_box()
    box.setPlainText(text)
    close_button = QPushButton("Close")
    close_button.clicked.connect(dialog.accept)
    layout.addWidget(box)
    layout.addWidget(close_button)
    dialog.exec()


def make_read_only_table(headers):
    """A table that cannot be edited and selects whole rows."""
    table = QTableWidget(0, len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
    table.setAlternatingRowColors(True)
    table.verticalHeader().setVisible(False)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    return table


def make_items_table():
    """Table for meals: the Customization column gets the extra width."""
    table = make_read_only_table(["Meal", "Customization", "Qty", "Each", "Total"])
    header = table.horizontalHeader()
    for column in (0, 2, 3, 4):
        header.setSectionResizeMode(column, QHeaderView.ResizeMode.ResizeToContents)
    header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
    return table


def make_cell(text, align_right=False):
    cell = QTableWidgetItem(str(text))
    if align_right:
        cell.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
    return cell


class OrdersTable(QTableWidget):
    """Table that lists Order objects (used by the customer and admin screens)."""

    HEADERS = ["ID", "Customer", "Restaurant", "Date / Time", "Type", "Total", "Status"]

    def __init__(self):
        super().__init__(0, len(self.HEADERS))
        self.setHorizontalHeaderLabels(self.HEADERS)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.setAlternatingRowColors(True)
        self.verticalHeader().setVisible(False)
        self.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.setColumnWidth(0, 50)
        self.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)

    def load_orders(self, orders):
        self.setRowCount(0)
        for order in orders:
            row = self.rowCount()
            self.insertRow(row)
            self.setItem(row, 0, make_cell(order.order_id))
            self.setItem(row, 1, make_cell(order.customer_name))
            self.setItem(row, 2, make_cell(order.restaurant))
            self.setItem(row, 3, make_cell(order.created_at))
            self.setItem(row, 4, make_cell(order.order_type))
            self.setItem(row, 5, make_cell(peso(order.get_total()), align_right=True))
            self.setItem(row, 6, make_cell(order.status))

    def selected_order_id(self):
        """The ID of the selected row, or None."""
        selected = self.selectedItems()
        if not selected:
            return None
        return int(self.item(selected[0].row(), 0).text())

    def select_order_id(self, order_id):
        """Select the row that shows this order ID (if it is in the table)."""
        for row in range(self.rowCount()):
            if int(self.item(row, 0).text()) == order_id:
                self.selectRow(row)
                return
