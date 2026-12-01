"""order.py - the Order base class (shared behaviour of all orders)."""

import config
from utils import peso, now_text


class Order:
    """General order. DeliveryOrder and PickupOrder inherit from this class."""

    order_type = "Order"          # overridden by the child classes
    status_flow = {}              # overridden by the child classes
    address = None                # only delivery orders have these three
    distance_km = None
    delivery_zone = None

    def __init__(self, customer_name, restaurant, items=None, order_id=None,
                 status="Pending", created_at=None, rider=None):
        customer_name = str(customer_name).strip()
        if customer_name == "":
            raise ValueError("Customer name cannot be empty.")
        if not items:
            raise ValueError("An order must contain at least one item.")
        if status not in config.STATUS_LIST:
            raise ValueError(f"Unknown order status: {status}")

        self.order_id = order_id                  # set by the database when saved
        self.customer_name = customer_name
        self.restaurant = restaurant
        self.created_at = created_at or now_text()
        self._items = list(items)                 # private list of OrderItem objects
        self._status = status
        self._rider = rider                       # None or {"rider_id": .., "name": ..}

    # ---------------- read-only access (encapsulation) ----------------
    @property
    def items(self):
        return list(self._items)                  # a copy, so outside code cannot break it

    @property
    def status(self):
        return self._status

    @property
    def rider(self):
        return self._rider

    # ---------------- items (customer edits) ----------------
    def can_customer_edit(self):
        return self._status in config.CUSTOMER_EDITABLE_STATUSES

    def get_edit_block_message(self):
        label = f"Order #{self.order_id}"
        if self.is_finished():
            return f"{label} is already {self._status.lower()} and cannot be changed."
        return (f"{label} is already '{self._status}' (being prepared or dispatched) "
                f"and can no longer be changed.")

    def _check_editable(self):
        if not self.can_customer_edit():
            raise ValueError(self.get_edit_block_message())

    def _check_index(self, index):
        if index < 0 or index >= len(self._items):
            raise ValueError("Invalid item number.")

    def add_item(self, item):
        self._check_editable()
        self._items.append(item)

    def replace_item(self, index, item):
        self._check_editable()
        self._check_index(index)
        self._items[index] = item

    def remove_item(self, index):
        self._check_editable()
        self._check_index(index)
        if len(self._items) == 1:
            raise ValueError("An order cannot be empty. Cancel the order instead.")
        self._items.pop(index)

    # ---------------- money ----------------
    def get_subtotal(self):
        total = 0.0
        for item in self._items:
            total += item.get_line_total()
        return total

    def get_delivery_fee(self):
        return 0.0                                # polymorphic: DeliveryOrder overrides it

    def get_total(self):
        return self.get_subtotal() + self.get_delivery_fee()

    # ---------------- status ----------------
    def is_finished(self):
        return self._status in config.FINISHED_STATUSES

    def get_next_statuses(self):
        if self.is_finished():
            return []
        return list(self.status_flow.get(self._status, []))

    def update_status(self, new_status):
        if self.is_finished():
            raise ValueError(f"Order #{self.order_id} is already {self._status} "
                             f"and cannot be processed again.")
        if new_status not in self.get_next_statuses():
            raise ValueError(f"Cannot change status from '{self._status}' "
                             f"to '{new_status}' for a {self.order_type.lower()} order.")
        self._status = new_status

    def cancel_by_customer(self):
        if not self.can_customer_edit():
            raise ValueError(self.get_edit_block_message())
        self.update_status("Cancelled")

    # ---------------- riders ----------------
    def can_assign_rider(self):
        return False                              # polymorphic: DeliveryOrder says True

    def assign_rider(self, rider):
        raise ValueError(f"Riders cannot be assigned to {self.order_type.lower()} orders.")

    # ---------------- text output (polymorphic parts) ----------------
    def get_type_details(self):
        """Extra (label, value) lines for this order type."""
        return []

    def get_fee_lines(self):
        """Extra (label, value) money lines shown above the total."""
        return []

    def get_receipt_text(self, title="ORDER DETAILS"):
        width = 48
        order_id = "(not saved yet)" if self.order_id is None else self.order_id
        lines = ["=" * width, title.center(width), "=" * width,
                 f"Order ID   : {order_id}",
                 f"Customer   : {self.customer_name}",
                 f"Restaurant : {self.restaurant}",
                 f"Order type : {self.order_type}",
                 f"Date/Time  : {self.created_at}",
                 f"Status     : {self._status}"]
        for label, value in self.get_type_details():
            lines.append(f"{label:<11}: {value}")
        lines.append("-" * width)
        number = 1
        for item in self._items:
            lines.append(f"{number}. {item.menu_item.name} x{item.quantity}")
            lines.append(f"   {item.get_description()}")
            lines.append(f"   {peso(item.get_unit_price())} each = {peso(item.get_line_total())}")
            number += 1
        lines.append("-" * width)
        lines.append(f"Subtotal     : {peso(self.get_subtotal()):>14}")
        for label, value in self.get_fee_lines():
            lines.append(f"{label:<13}: {value:>14}")
        lines.append(f"GRAND TOTAL  : {peso(self.get_total()):>14}")
        lines.append("=" * width)
        return "\n".join(lines)
