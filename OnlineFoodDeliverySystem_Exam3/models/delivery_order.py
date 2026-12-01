"""delivery_order.py - DeliveryOrder inherits from Order."""

import config
from models.order import Order
from utils import peso


class DeliveryOrder(Order):
    """An order delivered to an address. Has a distance, a zone and a rider."""

    order_type = "Delivery"
    status_flow = config.DELIVERY_FLOW

    def __init__(self, customer_name, restaurant, address, distance_km, items=None, **kwargs):
        super().__init__(customer_name, restaurant, items, **kwargs)
        address = str(address).strip()
        if address == "":
            raise ValueError("Delivery address cannot be empty.")
        self.address = address
        self.distance_km = float(distance_km)
        self.delivery_zone, self._fee = DeliveryOrder.find_zone(self.distance_km)

    @staticmethod
    def find_zone(distance_km):
        """Return (zone name, fee) for a distance, or raise ValueError."""
        # "not (a <= x <= b)" also rejects nan/inf
        if not (config.MIN_DISTANCE_KM <= distance_km <= config.MAX_DISTANCE_KM):
            raise ValueError(f"Delivery distance must be from {config.MIN_DISTANCE_KM:g} km "
                             f"to {config.MAX_DISTANCE_KM:g} km.")
        for zone_name, max_km, fee in config.DELIVERY_ZONES:
            if distance_km <= max_km:
                return zone_name, fee
        raise ValueError("No delivery zone covers this distance.")

    def get_delivery_fee(self):
        return self._fee

    def can_assign_rider(self):
        return True

    def assign_rider(self, rider):
        """rider is a dictionary from config.RIDERS."""
        if self.is_finished():
            raise ValueError(f"Order #{self.order_id} is already {self._status.lower()}.")
        if rider is None or not rider.get("available", False):
            raise ValueError("That rider is not available.")
        self._rider = {"rider_id": rider["rider_id"], "name": rider["name"]}

    def update_status(self, new_status):
        if (new_status == "Out for Delivery" and self._rider is None
                and not self.is_finished()):
            raise ValueError("Assign a rider before sending this order out for delivery.")
        super().update_status(new_status)

    def get_type_details(self):
        rider_text = "Not assigned yet"
        if self._rider is not None:
            rider_text = f"#{self._rider['rider_id']} {self._rider['name']}"
        return [("Deliver to", self.address),
                ("Distance", f"{self.distance_km:g} km ({self.delivery_zone})"),
                ("Rider", rider_text)]

    def get_fee_lines(self):
        return [("Delivery fee", peso(self._fee))]
