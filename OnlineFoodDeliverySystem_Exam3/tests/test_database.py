"""test_database.py - tests for the SQLite layer (uses a temporary database file).

Run from the project folder:  python -m unittest discover -s tests -v
"""

import tempfile
import unittest
from pathlib import Path

from database.db_manager import DatabaseManager
from menu_data import get_menu
from models.delivery_order import DeliveryOrder
from models.order_item import OrderItem
from models.pickup_order import PickupOrder
from utils import today_text

RIDER = {"rider_id": 1, "name": "Juan Dela Cruz", "available": True}


def make_item(quantity=1, extras=()):
    return OrderItem(get_menu("Jollibee")[0], "2", "3", "2", list(extras), quantity)


class DatabaseTestCase(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.db = DatabaseManager(Path(self.folder.name) / "test.db")

    def tearDown(self):
        self.folder.cleanup()


class TestCreateAndRead(DatabaseTestCase):
    def test_tables_exist(self):
        connection = self.db.connect()
        names = [row["name"] for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'")]
        connection.close()
        self.assertIn("orders", names)
        self.assertIn("order_items", names)

    def test_delivery_order_round_trip(self):
        order = DeliveryOrder("Ana", "Jollibee", "Ortigas", 6.0,
                              [make_item(2, ["1", "2"]), make_item(1)])
        order_id = self.db.insert_order(order)
        self.assertEqual(order.order_id, order_id)

        loaded = self.db.get_order(order_id)
        self.assertIsInstance(loaded, DeliveryOrder)
        self.assertEqual(loaded.customer_name, "Ana")
        self.assertEqual(loaded.address, "Ortigas")
        self.assertEqual(loaded.delivery_zone, "Zone 2")
        self.assertEqual(loaded.get_delivery_fee(), 89.00)
        self.assertEqual(len(loaded.items), 2)
        self.assertEqual(loaded.items[0].extra_codes, ["1", "2"])
        self.assertEqual(loaded.get_total(), order.get_total())
        self.assertEqual(loaded.status, "Pending")

    def test_pickup_order_round_trip(self):
        order = PickupOrder("Ben", "Jollibee", [make_item()])
        loaded = self.db.get_order(self.db.insert_order(order))
        self.assertIsInstance(loaded, PickupOrder)
        self.assertEqual(loaded.get_delivery_fee(), 0.0)
        self.assertIsNone(loaded.address)

    def test_missing_order_returns_none(self):
        self.assertIsNone(self.db.get_order(999))

    def test_order_ids_are_unique_and_listing_is_newest_first(self):
        ids = [self.db.insert_order(PickupOrder(f"C{n}", "Jollibee", [make_item()]))
               for n in range(3)]
        self.assertEqual(len(set(ids)), 3)
        listed = [order.order_id for order in self.db.get_orders()]
        self.assertEqual(listed, sorted(ids, reverse=True))
        self.assertEqual(len(self.db.get_orders(limit=2)), 2)

    def test_parameterized_queries_store_special_text_safely(self):
        name = "Robert'); DROP TABLE orders;--"
        order_id = self.db.insert_order(PickupOrder(name, "Jollibee", [make_item()]))
        self.assertEqual(self.db.get_order(order_id).customer_name, name)
        self.assertEqual(len(self.db.get_orders()), 1)       # the table still exists


class TestUpdateAndDelete(DatabaseTestCase):
    def test_update_changes_the_same_record(self):
        order = PickupOrder("Ben", "Jollibee", [make_item()])
        order_id = self.db.insert_order(order)

        order.add_item(make_item(3))
        order.update_status("Confirmed")
        self.assertTrue(self.db.update_order(order))

        self.assertEqual(len(self.db.get_orders()), 1)       # no duplicate order
        loaded = self.db.get_order(order_id)
        self.assertEqual(len(loaded.items), 2)
        self.assertEqual(loaded.status, "Confirmed")
        connection = self.db.connect()
        count = connection.execute("SELECT COUNT(*) FROM order_items").fetchone()[0]
        connection.close()
        self.assertEqual(count, 2)                           # items not duplicated

    def test_remove_item_is_saved(self):
        order = PickupOrder("Ben", "Jollibee", [make_item(), make_item(2)])
        self.db.insert_order(order)
        order.remove_item(0)
        self.db.update_order(order)
        self.assertEqual(len(self.db.get_order(order.order_id).items), 1)

    def test_rider_assignment_is_saved(self):
        order = DeliveryOrder("Ana", "Jollibee", "Ortigas", 3.0, [make_item()])
        self.db.insert_order(order)
        order.assign_rider(RIDER)
        self.db.update_order(order)
        loaded = self.db.get_order(order.order_id)
        self.assertEqual(loaded.rider, {"rider_id": 1, "name": "Juan Dela Cruz"})

    def test_update_unknown_order_returns_false(self):
        order = PickupOrder("Ben", "Jollibee", [make_item()])
        order.order_id = 999
        self.assertFalse(self.db.update_order(order))

    def test_delete_removes_order_and_its_items(self):
        order = PickupOrder("Ben", "Jollibee", [make_item(), make_item()])
        order_id = self.db.insert_order(order)
        self.assertTrue(self.db.delete_order(order_id))
        self.assertIsNone(self.db.get_order(order_id))
        connection = self.db.connect()
        count = connection.execute("SELECT COUNT(*) FROM order_items").fetchone()[0]
        connection.close()
        self.assertEqual(count, 0)                           # ON DELETE CASCADE worked
        self.assertFalse(self.db.delete_order(order_id))


class TestActiveOrdersAndReport(DatabaseTestCase):
    def test_active_orders_exclude_finished_ones(self):
        pending = PickupOrder("A", "Jollibee", [make_item()])
        cancelled = PickupOrder("B", "Jollibee", [make_item()])
        self.db.insert_order(pending)
        self.db.insert_order(cancelled)
        cancelled.update_status("Cancelled")
        self.db.update_order(cancelled)
        active = self.db.get_active_orders()
        self.assertEqual([order.customer_name for order in active], ["A"])

    def test_daily_report_counts_only_delivered_as_sales(self):
        # delivered delivery order: 398 + 89 fee
        delivered = DeliveryOrder("D1", "Jollibee", "Ortigas", 6.0, [make_item(2, ["1", "2"])])
        self.db.insert_order(delivered)
        delivered.assign_rider(RIDER)
        for status in ("Confirmed", "Preparing", "Out for Delivery", "Delivered"):
            delivered.update_status(status)
        self.db.update_order(delivered)

        cancelled = PickupOrder("P1", "Jollibee", [make_item()])
        self.db.insert_order(cancelled)
        cancelled.update_status("Cancelled")
        self.db.update_order(cancelled)

        pending = PickupOrder("P2", "Jollibee", [make_item()])
        self.db.insert_order(pending)

        report = self.db.get_daily_report()
        self.assertEqual(report["date"], today_text())
        self.assertEqual(report["received"], 3)
        self.assertEqual(report["completed"], 1)
        self.assertEqual(report["cancelled"], 1)
        self.assertEqual(report["pending"], 1)
        self.assertEqual(report["in_progress"], 0)
        self.assertEqual(report["deliveries"], 1)
        self.assertEqual(report["pickups"], 2)
        self.assertEqual(report["sales"], delivered.get_total())      # 487.00
        self.assertEqual(report["fees"], 89.00)

    def test_daily_report_with_no_orders(self):
        report = self.db.get_daily_report()
        self.assertEqual(report["received"], 0)
        self.assertEqual(report["sales"], 0)

    def test_report_ignores_other_days(self):
        order = PickupOrder("Old", "Jollibee", [make_item()], created_at="2020-01-01 10:00:00")
        self.db.insert_order(order)
        self.assertEqual(self.db.get_daily_report()["received"], 0)
        self.assertEqual(self.db.get_daily_report("2020-01-01")["received"], 1)


if __name__ == "__main__":
    unittest.main()
