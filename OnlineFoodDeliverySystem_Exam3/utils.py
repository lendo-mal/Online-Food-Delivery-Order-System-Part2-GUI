"""utils.py - small helper functions used in many files."""

from datetime import datetime

DATE_TIME_FORMAT = "%Y-%m-%d %H:%M:%S"
DATE_FORMAT = "%Y-%m-%d"


def peso(amount):
    """Format a number as money, e.g. 1234.5 -> ₱1,234.50"""
    return f"₱{amount:,.2f}"


def now_text():
    return datetime.now().strftime(DATE_TIME_FORMAT)


def today_text():
    return datetime.now().strftime(DATE_FORMAT)
