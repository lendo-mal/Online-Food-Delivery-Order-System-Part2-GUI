"""config.py - business rules and fixed settings (carried over from Exam 2)."""

# ---------------- ordering rules ----------------
MIN_QUANTITY = 1
MAX_QUANTITY = 20

# ---------------- delivery rules ----------------
MIN_DISTANCE_KM = 1.0
MAX_DISTANCE_KM = 10.0

# (zone name, farthest distance in km, delivery fee in PHP)
# Checked from top to bottom, so exactly 5 km belongs to Zone 1.
DELIVERY_ZONES = [
    ("Zone 1", 5.0, 49.00),
    ("Zone 2", 10.0, 89.00),
]

# ---------------- order status rules ----------------
STATUS_LIST = ["Pending", "Confirmed", "Preparing", "Ready for Pickup",
               "Out for Delivery", "Delivered", "Cancelled"]

FINISHED_STATUSES = ("Delivered", "Cancelled")
CUSTOMER_EDITABLE_STATUSES = ("Pending", "Confirmed")

# current status -> list of statuses it may move to next
DELIVERY_FLOW = {
    "Pending": ["Confirmed", "Cancelled"],
    "Confirmed": ["Preparing", "Cancelled"],
    "Preparing": ["Out for Delivery", "Cancelled"],
    "Out for Delivery": ["Delivered"],
}

PICKUP_FLOW = {
    "Pending": ["Confirmed", "Cancelled"],
    "Confirmed": ["Preparing", "Cancelled"],
    "Preparing": ["Ready for Pickup", "Cancelled"],
    "Ready for Pickup": ["Delivered"],     # "Delivered" = picked up / completed
}

# ---------------- predefined riders ----------------
RIDERS = [
    {"rider_id": 1, "name": "Juan Dela Cruz", "available": True},
    {"rider_id": 2, "name": "Mark Santos", "available": True},
    {"rider_id": 3, "name": "Paolo Reyes", "available": False},
    {"rider_id": 4, "name": "Carlo Mendoza", "available": True},
]
