"""main_window.py - the MainWindow class: main menu + Customer / Admin consoles."""

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (QApplication, QLabel, QMainWindow, QPushButton, QStackedWidget,
                             QVBoxLayout, QWidget)

from gui.admin_page import AdminPage
from gui.customer_page import CustomerPage


class HomePage(QWidget):
    """The main menu shown when the program starts."""

    customer_clicked = pyqtSignal()
    admin_clicked = pyqtSignal()
    exit_clicked = pyqtSignal()

    def __init__(self):
        super().__init__()
        title = QLabel("ONLINE FOOD DELIVERY SYSTEM")
        title.setObjectName("title")
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle = QLabel("Jollibee  |  McDonald's  |  Chowking")
        subtitle.setObjectName("subtitle")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)

        customer_button = QPushButton("Customer Console")
        customer_button.setObjectName("primary")
        admin_button = QPushButton("Admin / Staff Console")
        admin_button.setObjectName("primary")
        exit_button = QPushButton("Exit")
        for button in (customer_button, admin_button, exit_button):
            button.setMinimumHeight(48)
            button.setMaximumWidth(360)

        layout = QVBoxLayout(self)
        layout.addStretch()
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(30)
        for button in (customer_button, admin_button, exit_button):
            layout.addWidget(button, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addStretch()

        customer_button.clicked.connect(self.customer_clicked.emit)
        admin_button.clicked.connect(self.admin_clicked.emit)
        exit_button.clicked.connect(self.exit_clicked.emit)


class MainWindow(QMainWindow):
    def __init__(self, db):
        super().__init__()
        self.setWindowTitle("Online Food Delivery System")
        self.resize(1150, 740)

        self.home_page = HomePage()
        self.customer_page = CustomerPage(db)
        self.admin_page = AdminPage(db)

        self.stack = QStackedWidget()
        self.stack.addWidget(self.home_page)
        self.stack.addWidget(self.customer_page)
        self.stack.addWidget(self.admin_page)
        self.setCentralWidget(self.stack)

        self.home_page.customer_clicked.connect(self.show_customer)
        self.home_page.admin_clicked.connect(self.show_admin)
        self.home_page.exit_clicked.connect(QApplication.quit)
        self.customer_page.back_requested.connect(self.show_home)
        self.admin_page.logout_requested.connect(self.show_home)

    def show_home(self):
        self.stack.setCurrentWidget(self.home_page)

    def show_customer(self):
        self.customer_page.refresh()
        self.stack.setCurrentWidget(self.customer_page)

    def show_admin(self):
        self.admin_page.refresh()
        self.stack.setCurrentWidget(self.admin_page)
