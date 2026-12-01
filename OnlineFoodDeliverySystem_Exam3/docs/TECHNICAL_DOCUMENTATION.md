# Online Food Delivery System – Technical Documentation

**CS 26 – Software Development Fundamentals · Exam 3**

---

## 1. Project Information

| Item | Details |
|---|---|
| Project title | Online Food Delivery System (Exam 3 upgrade) |
| Student name | [Your full name] |
| Course / Section | CS 26 – Software Development Fundamentals / [Section] |
| Instructor | [Instructor name] |
| Date submitted | [Date] |
| Language and tools | Python, `sqlite3` (built in), PyQt6, VS Code, Windows 11 |
| Based on | Exam 2 console application (`main.py`, `customer.py`, `admin.py`, `menu.py`, `delivery.py`, `storage.py`, `riders.py`, `helpers.py`, `orders.txt`) |

---

## 2. System Overview and Objectives

### 2.1 Overview
The system simulates a simplified food delivery platform. Customers choose delivery or pickup, select one of three restaurants (Jollibee, McDonald's, Chowking), customize combo meals, and place orders. Staff view pending orders, assign riders, update delivery statuses and read a daily report. All data is saved in an SQLite database, so it is kept when the program is closed.

### 2.2 Objectives
1. Reuse the Exam 2 application and keep all of its business rules.
2. Apply **Object-Oriented Programming**: classes, objects, constructors, attributes, methods, encapsulation, inheritance and polymorphism.
3. Replace the `orders.txt` file with an **SQLite database** with related tables and CRUD operations.
4. Replace the console menus with a **PyQt6 graphical interface**.
5. Validate user input so the program does not crash on wrong data.

### 2.3 What changed from Exam 2

| Exam 2 (console) | Exam 3 (this project) |
|---|---|
| Functions and dictionaries | Classes and objects (`models/`) |
| `orders.txt` (JSON lines) | SQLite database (`database/db_manager.py`) |
| `menu.py` (rules + menu data) | `config.py` (rules, riders) and `menu_data.py` (menus) |
| `delivery.py` (pricing, status logic) | Methods of `Order`, `DeliveryOrder`, `PickupOrder`, `OrderItem` |
| `storage.py` | `DatabaseManager` |
| `customer.py`, `admin.py` (text menus) | `gui/customer_page.py` + tabs, `gui/admin_page.py` |
| `main.py` (text main menu) | `main.py` + `gui/main_window.py` |
| `helpers.py` (input and printing) | `utils.py`, `gui/widgets.py`, `Order.get_receipt_text()` |

---

## 3. Functional Requirements and Workflow

### 3.1 Business rules (kept from Exam 2)

| Rule | Where it is enforced |
|---|---|
| Quantity 1 to 20 | `OrderItem.quantity` setter, `QSpinBox` range, database `CHECK` |
| Delivery distance 1–10 km | `DeliveryOrder.find_zone()` |
| 1–5 km = Zone 1 (₱49); above 5–10 km = Zone 2 (₱89); exactly 5 km is Zone 1 | `config.DELIVERY_ZONES`, `DeliveryOrder.find_zone()` |
| Pickup: no fee, distance, zone or rider | `PickupOrder`, `Order.assign_rider()` |
| Customers may edit only Pending or Confirmed orders | `Order.can_customer_edit()` |
| Cancellation allowed from Pending, Confirmed, Preparing | `config.DELIVERY_FLOW`, `config.PICKUP_FLOW` |
| Delivery flow: Pending → Confirmed → Preparing → Out for Delivery → Delivered | `config.DELIVERY_FLOW` |
| Pickup flow: Pending → Confirmed → Preparing → Ready for Pickup → Delivered | `config.PICKUP_FLOW` |
| Out for Delivery needs an assigned rider | `DeliveryOrder.update_status()` |
| Delivered and Cancelled orders cannot be processed again | `Order.update_status()` |
| Empty orders and empty customer names are rejected | `Order.__init__()` |
| An order cannot lose its last item (cancel it instead) | `Order.remove_item()` |
| Daily report counts only Delivered orders as sales | `DatabaseManager.get_daily_report()` |

### 3.2 Customer workflow
1. Main menu → **Customer Console**.
2. **Set Up a New Order**: choose Delivery/Pickup → enter name (and address/distance for delivery) → choose restaurant → choose meal, size, drink, side, extras, quantity → **Add to Order** (repeat) → review the order and totals → **Place Order** → confirm → receipt window; the order is saved as *Pending*.
3. **View Recent Orders**: table of the latest 10 orders (or all); selecting a row shows the full details.
4. **Manage Existing Orders**: select an order → Add Item / Modify Selected Item / Remove Selected Item / Cancel Order. Each change updates the same saved record and recalculates the total. The buttons are disabled when the order is no longer editable.

### 3.3 Admin / Staff workflow
1. Main menu → **Admin / Staff Console**.
2. **View Pending Orders**: orders that are not Delivered or Cancelled, with full details on selection.
3. **Assign Rider to Order**: only delivery orders are listed; only available riders are offered; changing an existing rider asks for confirmation.
4. **Update Delivery Status**: the drop-down shows only the valid next statuses for that order.
5. **Daily Delivery Report**: counts and totals for orders created today.

---

## 4. OOP Design

### 4.1 Classes

| Class | File | Purpose |
|---|---|---|
| `MenuItem` | `models/menu_item.py` | One combo meal: id, name, price, description and its size/drink/side/extra options |
| `OrderItem` | `models/order_item.py` | One customized meal in an order (choices + quantity); calculates its own price |
| `Order` | `models/order.py` | Base class: customer, restaurant, items, status, rider, totals, status rules, receipt text |
| `DeliveryOrder` | `models/delivery_order.py` | Child of `Order`: address, distance, zone, delivery fee, rider assignment |
| `PickupOrder` | `models/pickup_order.py` | Child of `Order`: no fee, zone or rider |
| `DatabaseManager` | `database/db_manager.py` | All SQLite operations; converts rows to `Order` objects |
| `MainWindow` | `gui/main_window.py` | The application window (main menu, Customer page, Admin page) |

Other GUI classes (`CustomerPage`, `NewOrderTab`, `RecentOrdersTab`, `ManageOrdersTab`, `AdminPage`, `PendingOrdersTab`, `AssignRiderTab`, `UpdateStatusTab`, `DailyReportTab`, `MealCustomizer`, `ItemDialog`, `OrdersTable`) are PyQt6 widgets.

### 4.2 Class relationships

```
MenuItem  <---- used by ----  OrderItem  <---- contained in ----  Order
                                                                    ^
                                                       inherits     |     inherits
                                                  DeliveryOrder ----+---- PickupOrder

DatabaseManager  saves / loads  Order objects (DeliveryOrder or PickupOrder)
MainWindow  ->  CustomerPage / AdminPage  ->  tabs  ->  DatabaseManager + model classes
```

### 4.3 OOP concepts and where they are demonstrated

| Concept | Evidence in the code |
|---|---|
| **Classes and objects** | `MenuItem("JB1", "Chickenjoy Solo", 99.00, ...)` objects are created in `menu_data.py`; `DeliveryOrder(...)` and `PickupOrder(...)` objects are created in `NewOrderTab._build_order()` and in `DatabaseManager._row_to_order()` |
| **Constructors** | `__init__` of every model class; constructors also validate data (empty name, empty order, bad price, bad distance) |
| **Attributes and methods** | e.g. `OrderItem.get_unit_price()`, `Order.get_total()`, `Order.update_status()` |
| **Encapsulation** | Private attributes `_price`, `_quantity`, `_items`, `_status`, `_rider`, `_fee`; changed only through methods/properties with validation (`update_price()`, the `quantity` setter, `add_item()`, `update_status()`). `Order.items` returns a **copy**, so outside code cannot change the list directly (tested) |
| **Inheritance** | `DeliveryOrder(Order)` and `PickupOrder(Order)` reuse items, totals, status handling and receipts from `Order` through `super().__init__()` |
| **Polymorphism** | The same method call behaves differently by class: `get_delivery_fee()` (0 for pickup, zone fee for delivery), `can_assign_rider()`, `assign_rider()`, `update_status()` (delivery version checks the rider first), `get_type_details()`, `get_fee_lines()`, and the class attribute `status_flow`. The GUI and database call these methods without checking the order type |

---

## 5. SQLite Database Design

Database file: `database/food_delivery.db` (created automatically). Only Python's built-in `sqlite3` module is used. Every query uses `?` placeholders (parameterized queries).

### 5.1 Table `orders`

| Column | Type | Notes |
|---|---|---|
| `order_id` | INTEGER, PRIMARY KEY AUTOINCREMENT | Unique order number |
| `customer_name` | TEXT, NOT NULL | |
| `restaurant` | TEXT, NOT NULL | |
| `order_type` | TEXT, NOT NULL | `CHECK` value is `Delivery` or `Pickup` |
| `address` | TEXT | NULL for pickup |
| `distance_km` | REAL | NULL for pickup |
| `delivery_zone` | TEXT | NULL for pickup |
| `delivery_fee` | REAL, NOT NULL, default 0 | |
| `subtotal` | REAL, NOT NULL | |
| `total` | REAL, NOT NULL | |
| `status` | TEXT, NOT NULL | |
| `rider_id`, `rider_name` | INTEGER, TEXT | NULL until a rider is assigned |
| `created_at` | TEXT, NOT NULL | `YYYY-MM-DD HH:MM:SS` |

### 5.2 Table `order_items`

| Column | Type | Notes |
|---|---|---|
| `item_id` | INTEGER, PRIMARY KEY AUTOINCREMENT | |
| `order_id` | INTEGER, NOT NULL | **Foreign key** → `orders(order_id)`, `ON DELETE CASCADE` |
| `menu_item_id` | TEXT | e.g. `JB1` |
| `item_name` | TEXT | name when the order was placed |
| `size_code`, `drink_code`, `side_code` | TEXT | used to rebuild the `OrderItem` |
| `size_name`, `drink_name`, `side_name` | TEXT | readable names |
| `extra_codes`, `extra_names` | TEXT | comma-separated |
| `quantity` | INTEGER | `CHECK` between 1 and 20 |
| `unit_price`, `line_total` | REAL | |

**Relationship:** one order has many order items (one-to-many). Foreign keys are switched on with `PRAGMA foreign_keys = ON` for every connection.

### 5.3 CRUD operations (`DatabaseManager`)

| Operation | Method | Used by |
|---|---|---|
| Create | `insert_order(order)` | Place Order |
| Read | `get_order(id)`, `get_orders(limit)`, `get_active_orders()` | Recent Orders, Manage Orders, all Admin tabs |
| Update | `update_order(order)` (updates the order row, then replaces its item rows in one transaction) | Add / modify / remove item, cancel, assign rider, update status |
| Delete | `delete_order(id)` (items are removed by `ON DELETE CASCADE`) | Available and unit-tested; the GUI does not show a delete button because customers **cancel** orders instead (business rule) |
| Report | `get_daily_report(day)` (SQL `COUNT` / `SUM` / `CASE`) | Daily Delivery Report |

The riders list and delivery-zone fees stay in `config.py` (predefined data, as in Exam 2); they are not stored in the database.

---

## 6. PyQt GUI Design and Integration

### 6.1 Screen structure

```
MainWindow (QStackedWidget)
├── HomePage            Customer Console | Admin / Staff Console | Exit
├── CustomerPage        (QTabWidget)
│   ├── NewOrderTab         Order details · Restaurant & meal · Your order (cart)
│   ├── RecentOrdersTab     table + details panel
│   └── ManageOrdersTab     orders table + items table + Add/Modify/Remove/Cancel
└── AdminPage           (QTabWidget)
    ├── PendingOrdersTab
    ├── AssignRiderTab
    ├── UpdateStatusTab
    └── DailyReportTab
```

### 6.2 Integration between layers
* The GUI never writes SQL. It calls `DatabaseManager` methods.
* The GUI never re-implements business rules. It calls the model classes (for example `order.update_status()`); a `ValueError` from the model is shown to the user in a message box.
* `DatabaseManager` rebuilds real `DeliveryOrder` / `PickupOrder` objects from the rows, so the customer and admin screens work with the same objects and the same saved records.
* Tabs reload from the database when they are opened, so a status change made by staff appears in the Customer Console.
* Validation and feedback: required fields, quantity limits (spin box + model), distance range (live zone/fee label + model), confirmation boxes before placing, removing or cancelling, success and error messages.

---

## 7. Implemented Functions

| Area | Function | Where |
|---|---|---|
| Main menu | Open Customer Console, Admin Console, Exit | `gui/main_window.py` |
| Customer | Choose Delivery or Pickup | `NewOrderTab` |
| Customer | Choose one of 3 restaurants, each with its own 3 combo meals | `menu_data.py`, `MealCustomizer` |
| Customer | Customize size, drink, side, extras, quantity; automatic price | `MealCustomizer`, `OrderItem` |
| Customer | Several meals per order, review totals, remove meals before placing | `NewOrderTab` |
| Customer | Place order, receipt, saved as Pending with date and time | `NewOrderTab.place_order()`, `DatabaseManager.insert_order()` |
| Customer | View recent orders and full details | `RecentOrdersTab` |
| Customer | Add / modify / remove items, cancel order (only Pending/Confirmed) | `ManageOrdersTab`, `Order` |
| Admin | View pending (unfinished) orders and details | `PendingOrdersTab` |
| Admin | Assign or change rider (delivery only, available riders only) | `AssignRiderTab`, `DeliveryOrder.assign_rider()` |
| Admin | Update status with validated transitions | `UpdateStatusTab`, `Order.update_status()` |
| Admin | Daily report from saved records | `DailyReportTab`, `get_daily_report()` |
| Data | Persistent SQLite storage, no duplicate records on update | `DatabaseManager` |

---

## 8. Testing, Debugging, and Results

### 8.1 Automated tests
Run from the project folder:

```
python -m unittest discover -s tests -v
python tests\smoke_gui.py
```

| Test file | What it checks | Number of checks |
|---|---|---|
| `tests/test_models.py` | `MenuItem`, `OrderItem` pricing and limits, zone boundaries (1, 5, 5.1, 10 km and invalid values), pickup rules, status flows, rider rules, customer edit rules, encapsulation (copy of items), polymorphism | part of 41 unit tests |
| `tests/test_database.py` | Tables exist, insert/read round trip (delivery and pickup), update without duplicates, delete with cascade, rider saved, active orders, daily report (only Delivered counted as sales), report ignores other days, special characters stored safely (parameterized SQL) | part of 41 unit tests |
| `tests/smoke_gui.py` | Drives the real GUI classes headlessly: empty order refused, distance 0.5 and 10.5 km refused, delivery and pickup orders saved, add/modify/remove item, last item cannot be removed, rider assignment, full status flow, customer sees the new status, delivered order cannot be edited, report values | 23 GUI checks |

**Result when the developer ran them during development (Linux, PyQt6 6.12.1, offscreen mode):** 41 of 41 unit tests passed, 23 of 23 GUI checks passed.

> **Student to complete:** run both commands on your own Windows computer and record the result here.
>
> | Command | Result on my computer | Date |
> |---|---|---|
> | `python -m unittest discover -s tests -v` | [ ] OK  [ ] Failures: ____ | |
> | `python tests\smoke_gui.py` | [ ] All passed  [ ] Failed: ____ | |

### 8.2 Manual GUI test checklist
Run `python main.py`, perform each test, tick the result and attach a screenshot from `screenshots/`.

| # | Test | Expected result | Result | Screenshot |
|---|---|---|---|---|
| 1 | Click *Place Order* with an empty order | Error: order is empty | [ ] Pass [ ] Fail | |
| 2 | Delivery, distance 0.5 km, add a meal, place | Error: distance must be 1–10 km | [ ] Pass [ ] Fail | |
| 3 | Delivery, distance 5.0 km | Label shows Zone 1, ₱49.00 | [ ] Pass [ ] Fail | |
| 4 | Delivery, distance 5.5 km | Label shows Zone 2, ₱89.00 | [ ] Pass [ ] Fail | |
| 5 | Delivery, empty name or address | Error message | [ ] Pass [ ] Fail | |
| 6 | Place a valid delivery order | Receipt shown, status Pending | [ ] Pass [ ] Fail | |
| 7 | Place a valid pickup order | No address/distance, no delivery fee | [ ] Pass [ ] Fail | |
| 8 | Change restaurant with meals in the cart | Confirmation, cart cleared | [ ] Pass [ ] Fail | |
| 9 | Recent Orders: select a row | Full details appear | [ ] Pass [ ] Fail | |
| 10 | Manage: add, modify, remove an item | Same order updated, new total | [ ] Pass [ ] Fail | |
| 11 | Manage: remove the only item | Error: cancel the order instead | [ ] Pass [ ] Fail | |
| 12 | Manage: cancel an order | Status becomes Cancelled | [ ] Pass [ ] Fail | |
| 13 | Admin: assign rider to a delivery order | Rider saved and shown | [ ] Pass [ ] Fail | |
| 14 | Admin: pickup order in the rider tab | Not listed | [ ] Pass [ ] Fail | |
| 15 | Admin: Out for Delivery without a rider | Error: assign a rider first | [ ] Pass [ ] Fail | |
| 16 | Admin: full status flow to Delivered | Each step accepted in order | [ ] Pass [ ] Fail | |
| 17 | Customer: edit an order that is Preparing or Delivered | Buttons disabled with explanation | [ ] Pass [ ] Fail | |
| 18 | Admin: Daily report | Sales include only Delivered orders | [ ] Pass [ ] Fail | |
| 19 | Close and reopen the program | Orders are still there | [ ] Pass [ ] Fail | |

### 8.3 Debugging notes
Record real problems you met and how you fixed them. Example from this project's setup:

| Problem | Cause | Fix |
|---|---|---|
| `ImportError: cannot import name 'MenuItem' from 'models.menu_item'` | The file did not contain the class `MenuItem` (class missing or file not saved) | Rewrote `models/menu_item.py` with the complete class and saved it |
| [Add your own] | | |

---

## 9. Conclusion and Limitations

### 9.1 Conclusion
The Exam 2 console program was upgraded into an object-oriented application with an SQLite database and a PyQt6 interface. The business rules from Exam 2 were kept and are checked by automated tests. The customer and admin consoles share the same saved records.

### 9.2 Limitations
* No user accounts or passwords: anyone can open the Admin console and all orders are visible in the Customer Console.
* No payment, maps or real-time tracking.
* The menu, riders and delivery fees are fixed in `config.py` and `menu_data.py`; there is no screen to edit them.
* Rider availability is a fixed flag; a rider is not automatically "busy" when assigned.
* Orders from the Exam 2 `orders.txt` file are not imported into the database.
* The database stores menu item IDs; if a menu item is removed from `menu_data.py`, older orders using it can no longer be loaded.
* Desktop, single-user application using a local database file.
* The manual test checklist and screenshots must be completed by the student on the final computer.

---

## 10. References

1. Python Software Foundation. *sqlite3 – DB-API 2.0 interface for SQLite databases.* https://docs.python.org/3/library/sqlite3.html
2. Python Software Foundation. *unittest – Unit testing framework.* https://docs.python.org/3/library/unittest.html
3. Python Software Foundation. *Classes (The Python Tutorial).* https://docs.python.org/3/tutorial/classes.html
4. Riverbank Computing. *PyQt6 Documentation.* https://www.riverbankcomputing.com/static/Docs/PyQt6/
5. The Qt Company. *Qt Documentation.* https://doc.qt.io/
6. SQLite Consortium. *SQLite Documentation.* https://www.sqlite.org/docs.html
7. Instructor's Exam 3 instructions and the Exam 2 project of the student.
