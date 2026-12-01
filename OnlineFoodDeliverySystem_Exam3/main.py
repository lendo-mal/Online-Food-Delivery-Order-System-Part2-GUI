"""main.py - starts the Online Food Delivery System (PyQt6 + SQLite).

Run:  python main.py
"""

import sqlite3
import sys

from PyQt6.QtWidgets import QApplication, QMessageBox

from database.db_manager import DatabaseManager
from gui.main_window import MainWindow
from gui.styles import STYLESHEET


def main():
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLESHEET)

    try:
        db = DatabaseManager()
    except sqlite3.Error as error:
        QMessageBox.critical(None, "Database error", f"Could not open the database.\n\n{error}")
        sys.exit(1)

    window = MainWindow(db)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
