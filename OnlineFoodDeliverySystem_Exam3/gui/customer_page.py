"""customer_page.py - Customer Console (three tabs)."""

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QTabWidget, QVBoxLayout, QWidget

from gui.manage_orders_tab import ManageOrdersTab
from gui.new_order_tab import NewOrderTab
from gui.recent_orders_tab import RecentOrdersTab


class CustomerPage(QWidget):
    back_requested = pyqtSignal()               # sent when "Back to Main Menu" is clicked

    def __init__(self, db):
        super().__init__()
        title = QLabel("CUSTOMER CONSOLE")
        title.setObjectName("title")
        back_button = QPushButton("Back to Main Menu")
        back_button.clicked.connect(self.back_requested.emit)

        header = QHBoxLayout()
        header.addWidget(title)
        header.addStretch()
        header.addWidget(back_button)

        self.tabs = QTabWidget()
        self.tabs.addTab(NewOrderTab(db), "Set Up a New Order")
        self.tabs.addTab(RecentOrdersTab(db), "View Recent Orders")
        self.tabs.addTab(ManageOrdersTab(db), "Manage Existing Orders")
        self.tabs.currentChanged.connect(self._refresh_tab)

        layout = QVBoxLayout(self)
        layout.addLayout(header)
        layout.addWidget(self.tabs)

    def _refresh_tab(self, index):
        self.tabs.widget(index).refresh()

    def refresh(self):
        self._refresh_tab(self.tabs.currentIndex())
