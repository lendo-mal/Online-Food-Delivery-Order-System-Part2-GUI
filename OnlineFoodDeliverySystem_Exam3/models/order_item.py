"""order_item.py - the OrderItem class (one customized meal + quantity)."""

import config


class OrderItem:
    """One line of an order: a MenuItem with the customer's choices."""

    def __init__(self, menu_item, size_code, drink_code, side_code, extra_codes, quantity):
        self.menu_item = menu_item
        self.size_code = size_code
        self.drink_code = drink_code
        self.side_code = side_code

        self.extra_codes = []                    # remove duplicates, keep order
        for code in extra_codes:
            if code not in self.extra_codes:
                self.extra_codes.append(code)

        # these lines raise ValueError if a code is not valid for this meal
        menu_item.get_option("size", size_code)
        menu_item.get_option("drink", drink_code)
        menu_item.get_option("side", side_code)
        for code in self.extra_codes:
            menu_item.get_option("extra", code)

        self._quantity = config.MIN_QUANTITY
        self.quantity = quantity                 # goes through the validating setter

    @property
    def quantity(self):
        return self._quantity

    @quantity.setter
    def quantity(self, value):
        if not isinstance(value, int) or isinstance(value, bool):
            raise ValueError("Quantity must be a whole number.")
        if value < config.MIN_QUANTITY or value > config.MAX_QUANTITY:
            raise ValueError(f"Quantity must be between {config.MIN_QUANTITY} "
                             f"and {config.MAX_QUANTITY}.")
        self._quantity = value

    # ---- names of the chosen options ----
    def get_size_name(self):
        return self.menu_item.get_option("size", self.size_code)[0]

    def get_drink_name(self):
        return self.menu_item.get_option("drink", self.drink_code)[0]

    def get_side_name(self):
        return self.menu_item.get_option("side", self.side_code)[0]

    def get_extra_names(self):
        return [self.menu_item.get_option("extra", code)[0] for code in self.extra_codes]

    # ---- prices ----
    def get_unit_price(self):
        """Meal price + size + drink + side + all extras (for ONE meal)."""
        price = self.menu_item.price
        price += self.menu_item.get_option("size", self.size_code)[1]
        price += self.menu_item.get_option("drink", self.drink_code)[1]
        price += self.menu_item.get_option("side", self.side_code)[1]
        for code in self.extra_codes:
            price += self.menu_item.get_option("extra", code)[1]
        return price

    def get_line_total(self):
        return self.get_unit_price() * self._quantity

    def get_description(self):
        """Short text of the customizations."""
        text = f"{self.get_size_name()}, {self.get_drink_name()}, {self.get_side_name()}"
        extras = self.get_extra_names()
        if extras:
            text += " | Extras: " + ", ".join(extras)
        return text
