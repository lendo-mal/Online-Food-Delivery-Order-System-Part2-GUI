"""db_manager.py - all SQLite work (create tables, CRUD, reports).

Every SQL statement uses "?" placeholders (parameterized queries), so typed
text can never change the meaning of the SQL command.
"""

import sqlite3
from pathlib import Path

import config
from menu_data import find_menu_item
from models.delivery_order import DeliveryOrder
from models.order_item import OrderItem
from models.pickup_order import PickupOrder
from utils import today_text

DEFAULT_DB_PATH = Path(__file__).parent / "food_delivery.db"


class DatabaseManager:
    """Saves and loads Order objects using SQLite."""

    def __init__(self, db_path=None):
        self.db_path = Path(db_path) if db_path else DEFAULT_DB_PATH
        self.create_tables()

    # ---------------- connection and tables ----------------
    def connect(self):
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row          # rows can be read by column name
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def create_tables(self):
        connection = self.connect()
        try:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS orders (
                    order_id      INTEGER PRIMARY KEY AUTOINCREMENT,
                    customer_name TEXT NOT NULL,
                    restaurant    TEXT NOT NULL,
                    order_type    TEXT NOT NULL CHECK (order_type IN ('Delivery', 'Pickup')),
                    address       TEXT,
                    distance_km   REAL,
                    delivery_zone TEXT,
                    delivery_fee  REAL NOT NULL DEFAULT 0,
                    subtotal      REAL NOT NULL,
                    total         REAL NOT NULL,
                    status        TEXT NOT NULL,
                    rider_id      INTEGER,
                    rider_name    TEXT,
                    created_at    TEXT NOT NULL
                )
            """)
            connection.execute("""
                CREATE TABLE IF NOT EXISTS order_items (
                    item_id      INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_id     INTEGER NOT NULL,
                    menu_item_id TEXT NOT NULL,
                    item_name    TEXT NOT NULL,
                    size_code    TEXT NOT NULL,
                    size_name    TEXT NOT NULL,
                    drink_code   TEXT NOT NULL,
                    drink_name   TEXT NOT NULL,
                    side_code    TEXT NOT NULL,
                    side_name    TEXT NOT NULL,
                    extra_codes  TEXT NOT NULL DEFAULT '',
                    extra_names  TEXT NOT NULL DEFAULT '',
                    quantity     INTEGER NOT NULL CHECK (quantity BETWEEN 1 AND 20),
                    unit_price   REAL NOT NULL,
                    line_total   REAL NOT NULL,
                    FOREIGN KEY (order_id) REFERENCES orders (order_id) ON DELETE CASCADE
                )
            """)
            connection.commit()
        finally:
            connection.close()

    # ---------------- CREATE ----------------
    def insert_order(self, order):
        """Save a new order and its items. Returns the new order ID."""
        connection = self.connect()
        try:
            cursor = connection.execute(
                """INSERT INTO orders (customer_name, restaurant, order_type, address,
                       distance_km, delivery_zone, delivery_fee, subtotal, total,
                       status, rider_id, rider_name, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                self._order_values(order))
            new_id = cursor.lastrowid
            self._insert_items(connection, new_id, order.items)
            connection.commit()
            order.order_id = new_id
            return new_id
        except sqlite3.Error:
            connection.rollback()
            raise
        finally:
            connection.close()

    # ---------------- READ ----------------
    def get_order(self, order_id):
        """Return one Order object, or None if the ID does not exist."""
        connection = self.connect()
        try:
            row = connection.execute(
                "SELECT * FROM orders WHERE order_id = ?", (order_id,)).fetchone()
            if row is None:
                return None
            return self._row_to_order(connection, row)
        finally:
            connection.close()

    def get_orders(self, limit=None):
        """All orders, newest first. limit=10 gives only the 10 newest."""
        sql = "SELECT * FROM orders ORDER BY order_id DESC"
        params = ()
        if limit is not None:
            sql += " LIMIT ?"
            params = (limit,)
        return self._fetch_orders(sql, params)

    def get_active_orders(self):
        """Orders that are not Delivered or Cancelled yet (oldest first)."""
        marks = ", ".join("?" for _ in config.FINISHED_STATUSES)
        sql = f"SELECT * FROM orders WHERE status NOT IN ({marks}) ORDER BY order_id"
        return self._fetch_orders(sql, tuple(config.FINISHED_STATUSES))

    # ---------------- UPDATE ----------------
    def update_order(self, order):
        """Update the saved record (and its items) of an existing order."""
        connection = self.connect()
        try:
            values = self._order_values(order) + (order.order_id,)
            cursor = connection.execute(
                """UPDATE orders SET customer_name = ?, restaurant = ?, order_type = ?,
                       address = ?, distance_km = ?, delivery_zone = ?, delivery_fee = ?,
                       subtotal = ?, total = ?, status = ?, rider_id = ?, rider_name = ?,
                       created_at = ?
                   WHERE order_id = ?""", values)
            if cursor.rowcount == 0:
                connection.rollback()
                return False
            connection.execute("DELETE FROM order_items WHERE order_id = ?", (order.order_id,))
            self._insert_items(connection, order.order_id, order.items)
            connection.commit()
            return True
        except sqlite3.Error:
            connection.rollback()
            raise
        finally:
            connection.close()

    # ---------------- DELETE ----------------
    def delete_order(self, order_id):
        """Delete an order; its items are deleted too (ON DELETE CASCADE)."""
        connection = self.connect()
        try:
            cursor = connection.execute("DELETE FROM orders WHERE order_id = ?", (order_id,))
            connection.commit()
            return cursor.rowcount > 0
        finally:
            connection.close()

    # ---------------- REPORT ----------------
    def get_daily_report(self, day=None):
        """Summary of the orders created on one day (default: today)."""
        day = day or today_text()
        connection = self.connect()
        try:
            row = connection.execute(
                """SELECT
                       COUNT(*) AS received,
                       COALESCE(SUM(CASE WHEN status = 'Delivered' THEN 1 ELSE 0 END), 0) AS completed,
                       COALESCE(SUM(CASE WHEN status = 'Cancelled' THEN 1 ELSE 0 END), 0) AS cancelled,
                       COALESCE(SUM(CASE WHEN status = 'Pending'   THEN 1 ELSE 0 END), 0) AS pending,
                       COALESCE(SUM(CASE WHEN order_type = 'Delivery' THEN 1 ELSE 0 END), 0) AS deliveries,
                       COALESCE(SUM(CASE WHEN order_type = 'Pickup'   THEN 1 ELSE 0 END), 0) AS pickups,
                       COALESCE(SUM(CASE WHEN status = 'Delivered' THEN total END), 0) AS sales,
                       COALESCE(SUM(CASE WHEN status = 'Delivered' THEN delivery_fee END), 0) AS fees
                   FROM orders
                   WHERE substr(created_at, 1, 10) = ?""", (day,)).fetchone()
        finally:
            connection.close()

        report = dict(row)
        report["in_progress"] = (report["received"] - report["completed"]
                                 - report["cancelled"] - report["pending"])
        report["date"] = day
        return report

    # ---------------- private helpers ----------------
    def _order_values(self, order):
        """The values of the orders table, in column order (without order_id)."""
        rider = order.rider
        return (order.customer_name, order.restaurant, order.order_type, order.address,
                order.distance_km, order.delivery_zone, order.get_delivery_fee(),
                order.get_subtotal(), order.get_total(), order.status,
                rider["rider_id"] if rider else None,
                rider["name"] if rider else None,
                order.created_at)

    def _insert_items(self, connection, order_id, items):
        for item in items:
            connection.execute(
                """INSERT INTO order_items (order_id, menu_item_id, item_name,
                       size_code, size_name, drink_code, drink_name, side_code, side_name,
                       extra_codes, extra_names, quantity, unit_price, line_total)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (order_id, item.menu_item.item_id, item.menu_item.name,
                 item.size_code, item.get_size_name(),
                 item.drink_code, item.get_drink_name(),
                 item.side_code, item.get_side_name(),
                 ",".join(item.extra_codes), ", ".join(item.get_extra_names()),
                 item.quantity, item.get_unit_price(), item.get_line_total()))

    def _fetch_orders(self, sql, params):
        connection = self.connect()
        try:
            rows = connection.execute(sql, params).fetchall()
            return [self._row_to_order(connection, row) for row in rows]
        finally:
            connection.close()

    def _row_to_order(self, connection, row):
        """Turn one database row (plus its item rows) into an Order object."""
        item_rows = connection.execute(
            "SELECT * FROM order_items WHERE order_id = ? ORDER BY item_id",
            (row["order_id"],)).fetchall()

        items = []
        for item_row in item_rows:
            menu_item = find_menu_item(item_row["menu_item_id"])
            if menu_item is None:
                raise ValueError(f"Menu item {item_row['menu_item_id']} no longer exists.")
            extra_codes = [code for code in item_row["extra_codes"].split(",") if code]
            items.append(OrderItem(menu_item, item_row["size_code"], item_row["drink_code"],
                                   item_row["side_code"], extra_codes, item_row["quantity"]))

        rider = None
        if row["rider_id"] is not None:
            rider = {"rider_id": row["rider_id"], "name": row["rider_name"]}

        common = {"items": items, "order_id": row["order_id"], "status": row["status"],
                  "created_at": row["created_at"], "rider": rider}
        if row["order_type"] == "Delivery":
            return DeliveryOrder(row["customer_name"], row["restaurant"], row["address"],
                                 row["distance_km"], **common)
        return PickupOrder(row["customer_name"], row["restaurant"], **common)
