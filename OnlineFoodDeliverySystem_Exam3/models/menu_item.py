"""menu_item.py - the MenuItem class (one combo meal on a restaurant menu)."""


class MenuItem:
    """A combo meal with its price and customization options.

    Each option group is a dictionary: code -> (option name, extra price).
    Groups: "size", "drink", "side", "extra".
    """

    def __init__(self, item_id, name, price, description="",
                 sizes=None, drinks=None, sides=None, extras=None):
        if price <= 0:
            raise ValueError("Price must be greater than 0.")
        self.item_id = item_id
        self.name = name
        self.description = description
        self._price = price                      # private: change it with update_price()
        self._options = {
            "size": sizes or {},
            "drink": drinks or {},
            "side": sides or {},
            "extra": extras or {},
        }

    @property
    def price(self):
        return self._price

    def update_price(self, new_price):
        """Change the price. Returns True if changed, False if the price is invalid."""
        if new_price > 0:
            self._price = new_price
            return True
        return False

    def get_details(self):
        return f"{self.name} - ₱{self._price:.2f}"

    def get_options(self, group):
        """Return the whole option dictionary of a group."""
        return self._options[group]

    def get_option(self, group, code):
        """Return (name, extra price) of one option, or raise ValueError."""
        options = self._options[group]
        if code not in options:
            raise ValueError(f"Invalid {group} option: {code}")
        return options[code]
