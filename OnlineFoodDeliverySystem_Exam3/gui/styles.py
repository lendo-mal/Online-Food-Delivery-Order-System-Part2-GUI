"""styles.py - the look of the application (Qt style sheet)."""

STYLESHEET = """
QWidget { font-size: 10pt; }
QGroupBox { font-weight: bold; border: 1px solid #b0b0b0; border-radius: 6px;
            margin-top: 10px; padding-top: 8px; }
QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 4px; }
QPushButton { padding: 6px 14px; }
QPushButton#primary { background-color: #1976d2; color: white; font-weight: bold;
                      border: none; border-radius: 4px; padding: 8px 18px; }
QPushButton#primary:hover { background-color: #1565c0; }
QPushButton#primary:disabled { background-color: #9e9e9e; }
QPushButton#danger { background-color: #c62828; color: white; border: none;
                     border-radius: 4px; padding: 8px 18px; }
QPushButton#danger:hover { background-color: #b71c1c; }
QPushButton#danger:disabled { background-color: #9e9e9e; }
QLabel#title { font-size: 18pt; font-weight: bold; }
QLabel#subtitle { font-size: 11pt; color: #666666; }
QLabel#summary { font-size: 11pt; font-weight: bold; }
QLabel#hint { color: #c62828; }
QTableWidget { alternate-background-color: #f3f6fa; }
"""
