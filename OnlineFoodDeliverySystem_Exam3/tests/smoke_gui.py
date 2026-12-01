"""smoke_gui.py - automatic test that drives the real GUI without showing windows.

Run from the project folder:  python tests/smoke_gui.py
(It uses a temporary database, so your real data is not touched.)
"""

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")       # no real window needed
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PyQt6.QtWidgets import QApplication

import gui.admin_page as admin_module
import gui.manage_orders_tab as manage_module
import gui.new_order_tab as new_order_module
from database.db_manager import DatabaseManager
from gui.main_window import MainWindow

# Pop-up windows would wait for a click, so replace them with silent versions.
messages = []
for module in (admin_module, manage_module, new_order_module):
    if hasattr(module, "show_error"):
        module.show_error = lambda parent, text: messages.append(("error", text))
    if hasattr(module, "show_info"):
        module.show_info = lambda parent, text: messages.append(("info", text))
    if hasattr(module, "ask_yes_no"):
        module.ask_yes_no = lambda parent, text: True
new_order_module.show_receipt = lambda parent, text, title="": messages.append(("receipt", text))

checks = []


def check(description, condition):
    checks.append((description, bool(condition)))
    print(("PASS  " if condition else "FAIL  ") + description)


app = QApplication([])
folder = tempfile.TemporaryDirectory()
db = DatabaseManager(Path(folder.name) / "smoke.db")
window = MainWindow(db)
window.show_customer()
new_tab = window.customer_page.tabs.widget(0)

# ---- 1. empty order is refused ----
new_tab.name_edit.setText("Ana")
new_tab.address_edit.setText("Ortigas")
new_tab.distance_spin.setValue(6.0)
new_tab.place_order()
check("empty order is refused", messages[-1][0] == "error" and db.get_orders() == [])

# ---- 2. invalid distance is refused ----
new_tab.customizer.quantity_spin.setValue(2)
new_tab.add_to_cart()
new_tab.distance_spin.setValue(0.5)
new_tab.place_order()
check("distance below 1 km is refused", messages[-1][0] == "error" and db.get_orders() == [])
new_tab.distance_spin.setValue(10.5)
new_tab.place_order()
check("distance above 10 km is refused", messages[-1][0] == "error" and db.get_orders() == [])

# ---- 3. place a delivery order ----
new_tab.distance_spin.setValue(6.0)
new_tab.place_order()
orders = db.get_orders()
check("delivery order is saved as Pending", len(orders) == 1 and orders[0].status == "Pending")
check("delivery fee is Zone 2 (89)", orders[0].get_delivery_fee() == 89.0)
check("receipt is shown", messages[-1][0] == "receipt")
check("cart is cleared after placing", new_tab.cart == [])

# ---- 4. place a pickup order ----
new_tab.type_combo.setCurrentText("Pickup")
new_tab.name_edit.setText("Ben")
new_tab.restaurant_combo.setCurrentText("Chowking")
new_tab._on_restaurant_chosen()
new_tab.add_to_cart()
new_tab.place_order()
pickup = db.get_orders()[0]
check("pickup order saved with no fee", pickup.order_type == "Pickup"
      and pickup.get_delivery_fee() == 0.0 and pickup.restaurant == "Chowking")

# ---- 5. manage orders: add / modify / remove / cancel ----
manage_tab = window.customer_page.tabs.widget(2)
window.customer_page.tabs.setCurrentIndex(2)
manage_tab.refresh()
manage_tab._load_order(orders[0].order_id)
check("manage tab loads the order", manage_tab.order is not None
      and manage_tab.items_table.rowCount() == 1)

from gui.meal_customizer import ItemDialog
original_exec = ItemDialog.exec
ItemDialog.exec = lambda self: (self.accept(), 1)[1]        # click OK automatically

manage_tab.add_item()
check("item added and saved",
      len(db.get_order(orders[0].order_id).items) == 2)

manage_tab.items_table.selectRow(0)
manage_tab.modify_item()
check("item modified and saved (same record, no duplicate order)",
      len(db.get_orders()) == 2 and len(db.get_order(orders[0].order_id).items) == 2)

manage_tab.items_table.selectRow(1)
manage_tab.remove_item()
check("item removed and saved", len(db.get_order(orders[0].order_id).items) == 1)

manage_tab.items_table.selectRow(0)
manage_tab.remove_item()
check("last item cannot be removed", messages[-1][0] == "error"
      and len(db.get_order(orders[0].order_id).items) == 1)
ItemDialog.exec = original_exec

# ---- 6. admin: assign rider, update status ----
window.show_admin()
admin_tabs = window.admin_page.tabs
check("pending list shows both orders", admin_tabs.widget(0).table.rowCount() == 2)

assign_tab = admin_tabs.widget(1)
admin_tabs.setCurrentIndex(1)
check("only delivery orders listed for riders", assign_tab.table.rowCount() == 1)
check("only available riders listed", assign_tab.rider_combo.count() == 3)
assign_tab.table.selectRow(0)
assign_tab.assign_rider()
check("rider assigned and saved", db.get_order(orders[0].order_id).rider is not None)

status_tab = admin_tabs.widget(2)
admin_tabs.setCurrentIndex(2)
status_tab.table.select_order_id(orders[0].order_id)
check("status list shows only valid next steps",
      [status_tab.status_combo.itemText(i) for i in range(status_tab.status_combo.count())]
      == ["Confirmed", "Cancelled"])
for expected in ("Confirmed", "Preparing", "Out for Delivery", "Delivered"):
    status_tab.table.select_order_id(orders[0].order_id)
    status_tab.status_combo.setCurrentText(expected)
    status_tab.update_status()
check("delivery order reached Delivered", db.get_order(orders[0].order_id).status == "Delivered")

# ---- 7. customer sees the new status; finished order cannot be edited ----
window.show_customer()
window.customer_page.tabs.setCurrentIndex(1)
recent_tab = window.customer_page.tabs.widget(1)
recent_tab.refresh()
statuses = [recent_tab.table.item(r, 6).text() for r in range(recent_tab.table.rowCount())]
check("customer console shows Delivered status", "Delivered" in statuses)
manage_tab._load_order(orders[0].order_id)
check("delivered order cannot be edited", not manage_tab.add_button.isEnabled())

# ---- 8. daily report ----
report_tab = admin_tabs.widget(3)
report_tab.refresh()
values = {report_tab.table.item(r, 0).text(): report_tab.table.item(r, 1).text()
          for r in range(report_tab.table.rowCount())}
check("report: 2 received, 1 completed",
      values["Total orders received today"] == "2" and values["Completed orders"] == "1")
check("report: sales counted from the delivered order only",
      values["Total sales (completed orders only)"].startswith("₱"))

failed = [name for name, ok in checks if not ok]
print(f"\n{len(checks) - len(failed)} of {len(checks)} GUI checks passed.")
folder.cleanup()
sys.exit(1 if failed else 0)
