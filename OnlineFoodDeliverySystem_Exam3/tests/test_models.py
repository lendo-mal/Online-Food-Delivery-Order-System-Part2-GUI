"""test_models.py - tests for the OOP classes and the business rules.

Run from the project folder:  python -m unittest discover -s tests -v
"""

import unittest

from menu_data import get_menu
from models.delivery_order import DeliveryOrder
from models.menu_item import MenuItem
from models.order_item import OrderItem
from models.pickup_order import PickupOrder


def chickenjoy(quantity=1, size="1", drink="1", side="1", extras=()):
    """Helper: an OrderItem of Jollibee's Chickenjoy Solo (99.00)."""
    return OrderItem(get_menu("Jollibee")[0], size, drink, side, list(extras), quantity)


def delivery(distance=3.0, items=None):
    return DeliveryOrder("Ana", "Jollibee", "Ortigas", distance, items or [chickenjoy()])


def pickup():
    return PickupOrder("Ben", "Chowking", [chickenjoy()])


class TestMenuItem(unittest.TestCase):
    def test_details_and_update_price(self):
        item = MenuItem(1, "Chickenjoy", 99.00)
        self.assertEqual(item.get_details(), "Chickenjoy - ₱99.00")
        self.assertTrue(item.update_price(109.00))
        self.assertEqual(item.get_details(), "Chickenjoy - ₱109.00")

    def test_invalid_price_is_rejected(self):
        item = MenuItem(1, "Chickenjoy", 99.00)
        self.assertFalse(item.update_price(0))
        self.assertEqual(item.price, 99.00)
        with self.assertRaises(ValueError):
            MenuItem(2, "Free item", 0)


class TestOrderItem(unittest.TestCase):
    def test_price_with_all_customizations(self):
        # 99 + large 20 + pineapple juice 15 + fries 35 + gravy 10 + rice 20 = 199
        item = chickenjoy(2, size="2", drink="3", side="2", extras=["1", "2"])
        self.assertEqual(item.get_unit_price(), 199.00)
        self.assertEqual(item.get_line_total(), 398.00)

    def test_quantity_limits(self):
        for bad in (0, 21, -1):
            with self.assertRaises(ValueError):
                chickenjoy(bad)
        self.assertEqual(chickenjoy(1).quantity, 1)
        self.assertEqual(chickenjoy(20).quantity, 20)

    def test_invalid_option_code(self):
        with self.assertRaises(ValueError):
            chickenjoy(size="9")

    def test_duplicate_extras_are_counted_once(self):
        item = chickenjoy(extras=["1", "1"])
        self.assertEqual(item.get_unit_price(), 109.00)


class TestDeliveryZones(unittest.TestCase):
    def test_zone_boundaries(self):
        self.assertEqual(DeliveryOrder.find_zone(1.0), ("Zone 1", 49.00))
        self.assertEqual(DeliveryOrder.find_zone(5.0), ("Zone 1", 49.00))   # exactly 5 km
        self.assertEqual(DeliveryOrder.find_zone(5.1), ("Zone 2", 89.00))
        self.assertEqual(DeliveryOrder.find_zone(10.0), ("Zone 2", 89.00))

    def test_distance_out_of_range(self):
        for bad in (0.9, 10.1, 0, -3):
            with self.assertRaises(ValueError):
                DeliveryOrder.find_zone(bad)


class TestOrderRules(unittest.TestCase):
    def test_delivery_total_includes_fee(self):
        order = delivery(distance=6.0)
        self.assertEqual(order.get_subtotal(), 99.00)
        self.assertEqual(order.get_delivery_fee(), 89.00)
        self.assertEqual(order.get_total(), 188.00)

    def test_pickup_has_no_fee_distance_zone_or_rider(self):
        order = pickup()
        self.assertEqual(order.get_delivery_fee(), 0.0)
        self.assertEqual(order.get_total(), order.get_subtotal())
        self.assertIsNone(order.distance_km)
        self.assertIsNone(order.delivery_zone)
        self.assertFalse(order.can_assign_rider())
        with self.assertRaises(ValueError):
            order.assign_rider({"rider_id": 1, "name": "X", "available": True})

    def test_empty_order_and_empty_name_rejected(self):
        with self.assertRaises(ValueError):
            PickupOrder("Ben", "Chowking", [])
        with self.assertRaises(ValueError):
            PickupOrder("   ", "Chowking", [chickenjoy()])
        with self.assertRaises(ValueError):
            DeliveryOrder("Ana", "Jollibee", "", 3.0, [chickenjoy()])

    def test_polymorphism_same_call_different_result(self):
        # the same method names give different answers for each class
        self.assertEqual(delivery().get_delivery_fee(), 49.00)
        self.assertEqual(pickup().get_delivery_fee(), 0.0)
        self.assertTrue(delivery().can_assign_rider())
        self.assertFalse(pickup().can_assign_rider())
        self.assertIn("Ready for Pickup", PickupOrder.status_flow["Preparing"])
        self.assertIn("Out for Delivery", DeliveryOrder.status_flow["Preparing"])


class TestStatusFlow(unittest.TestCase):
    RIDER = {"rider_id": 1, "name": "Juan", "available": True}

    def test_full_delivery_flow(self):
        order = delivery()
        order.assign_rider(self.RIDER)
        for status in ("Confirmed", "Preparing", "Out for Delivery", "Delivered"):
            order.update_status(status)
        self.assertEqual(order.status, "Delivered")

    def test_full_pickup_flow(self):
        order = pickup()
        for status in ("Confirmed", "Preparing", "Ready for Pickup", "Delivered"):
            order.update_status(status)
        self.assertEqual(order.status, "Delivered")

    def test_out_for_delivery_needs_a_rider(self):
        order = delivery()
        order.update_status("Confirmed")
        order.update_status("Preparing")
        with self.assertRaises(ValueError):
            order.update_status("Out for Delivery")

    def test_wrong_status_for_order_type(self):
        order = pickup()
        for status in ("Confirmed", "Preparing"):
            order.update_status(status)
        with self.assertRaises(ValueError):
            order.update_status("Out for Delivery")       # delivery-only status
        order2 = delivery()
        order2.update_status("Confirmed")
        order2.update_status("Preparing")
        with self.assertRaises(ValueError):
            order2.update_status("Ready for Pickup")      # pickup-only status

    def test_cancel_allowed_until_preparing_only(self):
        for stop_at in ([], ["Confirmed"], ["Confirmed", "Preparing"]):
            order = pickup()
            for status in stop_at:
                order.update_status(status)
            order.update_status("Cancelled")
            self.assertEqual(order.status, "Cancelled")
        order = pickup()
        for status in ("Confirmed", "Preparing", "Ready for Pickup"):
            order.update_status(status)
        with self.assertRaises(ValueError):
            order.update_status("Cancelled")

    def test_finished_orders_cannot_be_processed_again(self):
        order = pickup()
        order.update_status("Cancelled")
        with self.assertRaises(ValueError):
            order.update_status("Confirmed")
        self.assertEqual(order.get_next_statuses(), [])

    def test_cannot_skip_statuses(self):
        with self.assertRaises(ValueError):
            pickup().update_status("Delivered")

    def test_unavailable_rider_rejected(self):
        order = delivery()
        with self.assertRaises(ValueError):
            order.assign_rider({"rider_id": 3, "name": "Paolo", "available": False})


class TestCustomerEditing(unittest.TestCase):
    def test_edit_only_pending_or_confirmed(self):
        order = pickup()
        self.assertTrue(order.can_customer_edit())
        order.update_status("Confirmed")
        self.assertTrue(order.can_customer_edit())
        order.update_status("Preparing")
        self.assertFalse(order.can_customer_edit())
        with self.assertRaises(ValueError):
            order.add_item(chickenjoy())

    def test_add_modify_remove(self):
        order = pickup()
        order.add_item(chickenjoy(2))
        self.assertEqual(len(order.items), 2)
        order.replace_item(0, chickenjoy(3))
        self.assertEqual(order.items[0].quantity, 3)
        order.remove_item(1)
        self.assertEqual(len(order.items), 1)

    def test_cannot_remove_last_item(self):
        with self.assertRaises(ValueError):
            pickup().remove_item(0)

    def test_invalid_item_number(self):
        with self.assertRaises(ValueError):
            pickup().remove_item(5)

    def test_customer_cancel(self):
        order = pickup()
        order.cancel_by_customer()
        self.assertEqual(order.status, "Cancelled")
        with self.assertRaises(ValueError):
            order.cancel_by_customer()

    def test_items_property_returns_a_copy(self):
        order = pickup()
        order.items.clear()                    # changes only the copy
        self.assertEqual(len(order.items), 1)


if __name__ == "__main__":
    unittest.main()
