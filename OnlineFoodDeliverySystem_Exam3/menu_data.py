"""menu_data.py - the three restaurants and their menus (same menu as Exam 2)."""

from models.menu_item import MenuItem

# Option groups: code -> (name, extra price in PHP)

# ---------------- JOLLIBEE ----------------
J_SIZES = {"1": ("Regular", 0.00), "2": ("Large", 20.00)}
J_DRINKS = {"1": ("Iced Tea", 0.00), "2": ("Coke", 0.00), "3": ("Pineapple Juice", 15.00)}
J_SIDES = {"1": ("No side", 0.00), "2": ("Crispy Fries", 35.00),
           "3": ("Creamy Macaroni Soup", 45.00)}
J_PASTA_SIDES = {"1": ("No side", 0.00), "2": ("Garlic Bread", 25.00),
                 "3": ("Crispy Fries", 35.00)}

# ---------------- McDONALD'S ----------------
M_SIZES = {"1": ("Medium", 0.00), "2": ("Large", 25.00)}
M_DRINKS = {"1": ("Coke", 0.00), "2": ("Sprite", 0.00), "3": ("Coke Float", 25.00)}
M_BURGER_SIDES = {"1": ("Regular Fries", 0.00), "2": ("Corn Cup", 10.00),
                  "3": ("Chicken McNuggets 4pc", 60.00)}
M_RICE_SIDES = {"1": ("Steamed Rice", 0.00), "2": ("Fries instead of rice", 15.00)}

# ---------------- CHOWKING ----------------
C_SIZES = {"1": ("Regular", 0.00), "2": ("Large", 25.00)}
C_DRINKS = {"1": ("Iced Tea", 0.00), "2": ("Coke", 0.00), "3": ("Buko Pandan Shake", 35.00)}

# Dictionary: restaurant name -> list of MenuItem objects
RESTAURANTS = {
    "Jollibee": [
        MenuItem("JB1", "Chickenjoy Solo", 99.00, "Fried chicken with rice",
                 J_SIZES, J_DRINKS, J_SIDES,
                 {"1": ("Extra Gravy", 10.00), "2": ("Extra Rice", 20.00),
                  "3": ("Peach Mango Pie", 40.00)}),
        MenuItem("JB2", "Jolly Spaghetti Solo", 85.00, "Sweet-style spaghetti with hotdog",
                 J_SIZES, J_DRINKS, J_PASTA_SIDES,
                 {"1": ("Extra Hotdog", 25.00), "2": ("Extra Cheese", 15.00),
                  "3": ("Peach Mango Pie", 40.00)}),
        MenuItem("JB3", "Yumburger Meal", 79.00, "Burger meal",
                 J_SIZES, J_DRINKS, J_SIDES,
                 {"1": ("Extra Cheese Slice", 12.00), "2": ("Extra Patty", 35.00),
                  "3": ("Peach Mango Pie", 40.00)}),
    ],
    "McDonald's": [
        MenuItem("MC1", "Big Mac Meal", 175.00, "Double-patty burger meal",
                 M_SIZES, M_DRINKS, M_BURGER_SIDES,
                 {"1": ("Extra Cheese", 15.00), "2": ("Extra Patty", 55.00),
                  "3": ("Apple Pie", 45.00)}),
        MenuItem("MC2", "McChicken Meal", 150.00, "Chicken burger meal",
                 M_SIZES, M_DRINKS, M_BURGER_SIDES,
                 {"1": ("Extra Cheese", 15.00), "2": ("Extra Sauce", 8.00),
                  "3": ("Apple Pie", 45.00)}),
        MenuItem("MC3", "Chicken McDo 2pc with Rice", 140.00, "Two pieces of fried chicken with rice",
                 M_SIZES, M_DRINKS, M_RICE_SIDES,
                 {"1": ("Extra Gravy", 12.00), "2": ("Extra Rice", 25.00),
                  "3": ("Apple Pie", 45.00)}),
    ],
    "Chowking": [
        MenuItem("CK1", "Chicken Chao Fan Meal", 119.00, "Fried rice with chicken",
                 C_SIZES, C_DRINKS,
                 {"1": ("No side", 0.00), "2": ("Siomai 2pc", 40.00),
                  "3": ("Lumpiang Shanghai 3pc", 45.00)},
                 {"1": ("Extra Egg", 15.00), "2": ("Chili Garlic Sauce", 5.00),
                  "3": ("Halo-Halo", 75.00)}),
        MenuItem("CK2", "Beef Noodle Mami Meal", 109.00, "Noodle soup with beef",
                 C_SIZES, C_DRINKS,
                 {"1": ("No side", 0.00), "2": ("Siopao Asado", 55.00),
                  "3": ("Siomai 2pc", 40.00)},
                 {"1": ("Extra Egg", 15.00), "2": ("Extra Noodles", 30.00),
                  "3": ("Halo-Halo", 75.00)}),
        MenuItem("CK3", "Pancit Canton Meal", 99.00, "Stir-fried noodles",
                 C_SIZES, C_DRINKS,
                 {"1": ("No side", 0.00), "2": ("Lumpiang Shanghai 3pc", 45.00),
                  "3": ("Siomai 2pc", 40.00)},
                 {"1": ("Extra Egg", 15.00), "2": ("Calamansi", 5.00),
                  "3": ("Halo-Halo", 75.00)}),
    ],
}


def get_restaurant_names():
    return list(RESTAURANTS.keys())


def get_menu(restaurant_name):
    """Return the list of MenuItem objects of a restaurant."""
    if restaurant_name not in RESTAURANTS:
        raise ValueError(f"Restaurant '{restaurant_name}' does not exist.")
    return RESTAURANTS[restaurant_name]


def find_menu_item(item_id):
    """Return the MenuItem with this ID, or None."""
    for menu in RESTAURANTS.values():
        for item in menu:
            if item.item_id == item_id:
                return item
    return None
