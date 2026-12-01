"""pickup_order.py - PickupOrder inherits from Order."""

import config
from models.order import Order


class PickupOrder(Order):
    """An order the customer collects. No address, distance, zone, fee or rider."""

    order_type = "Pickup"
    status_flow = config.PICKUP_FLOW

    def get_type_details(self):
        return [("Pickup", "Collect at the restaurant")]
