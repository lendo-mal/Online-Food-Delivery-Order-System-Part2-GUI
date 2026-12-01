# Online Food Delivery System (CS 26 – Exam 3)

Python application with **OOP**, **SQLite** and a **PyQt6** graphical interface.
It is the upgraded version of the Exam 2 console program.

## How to run (Windows, CMD)

```
cd "C:\Computer Science General\Software Development\OnlineFoodDeliverySystem_Exam3"
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

The database file `database\food_delivery.db` is created automatically on the first run.

## How to run the tests

```
python -m unittest discover -s tests -v
python tests\smoke_gui.py
```

* `tests\test_models.py` and `tests\test_database.py` – automatic tests of the OOP classes, business rules and SQLite layer.
* `tests\smoke_gui.py` – drives the real GUI without opening windows (uses a temporary database).

## Project structure

```
OnlineFoodDeliverySystem_Exam3/
├── main.py                  starts the program
├── config.py                business rules (zones, fees, statuses, riders)
├── menu_data.py             3 restaurants and their menus
├── utils.py                 peso formatting and date helpers
├── requirements.txt
├── models/                  OOP classes
│   ├── menu_item.py         MenuItem
│   ├── order_item.py        OrderItem
│   ├── order.py             Order (base class)
│   ├── delivery_order.py    DeliveryOrder (inherits Order)
│   └── pickup_order.py      PickupOrder (inherits Order)
├── database/
│   └── db_manager.py        DatabaseManager (SQLite CRUD + report)
├── gui/                     PyQt6 screens
│   ├── main_window.py       MainWindow + main menu
│   ├── customer_page.py     Customer Console (3 tabs)
│   ├── new_order_tab.py     Set Up a New Order
│   ├── recent_orders_tab.py View Recent Orders
│   ├── manage_orders_tab.py Manage Existing Orders
│   ├── admin_page.py        Admin / Staff Console (4 tabs)
│   ├── meal_customizer.py   meal + customization widget and dialog
│   ├── widgets.py           shared tables and message boxes
│   └── styles.py            look of the application
├── tests/
├── docs/TECHNICAL_DOCUMENTATION.md
└── screenshots/             put your evidence screenshots here
```

## Cleaning up your old Exam 3 test files

These were only experiments and are no longer used: `test_gui.py`, `test_database.py`,
`check_tables.py`, `test_menu_item.py` (project root) and the old `database\orders.db`.
The new program uses `database\food_delivery.db` instead, so the old schema cannot clash.
