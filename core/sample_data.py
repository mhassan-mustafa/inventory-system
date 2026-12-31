"""Plain data used by the seed_data command. No Django code here."""

CATEGORIES = {
    "Laptops": "Portable computers for work and study.",
    "Phones": "Smartphones and basic phones.",
    "Audio": "Headphones, speakers and microphones.",
    "Accessories": "Cables, chargers, bags and stands.",
    "Office": "Furniture and supplies for the workplace.",
    "Networking": "Routers, switches and adapters.",
}

# (category, name, sku, price, stock, reorder level)
# Some products are deliberately low or out of stock.
PRODUCTS = [
    ("Laptops", "UltraBook 13", "LAP-001", "1199.00", 80, 5),
    ("Laptops", "UltraBook 15", "LAP-002", "1499.00", 60, 5),
    ("Laptops", "Student Laptop 14", "LAP-003", "549.00", 90, 10),
    ("Laptops", "Gaming Laptop 17", "LAP-004", "1899.00", 3, 5),
    ("Phones", "Pocket Phone 6", "PHO-001", "399.00", 110, 15),
    ("Phones", "Pocket Phone 6 Max", "PHO-002", "599.00", 85, 15),
    ("Phones", "Classic Keypad Phone", "PHO-003", "39.90", 100, 20),
    ("Phones", "Rugged Phone", "PHO-004", "329.00", 0, 8),
    ("Audio", "Wireless Earbuds", "AUD-001", "79.00", 200, 25),
    ("Audio", "Studio Headphones", "AUD-002", "149.00", 95, 10),
    ("Audio", "Bluetooth Speaker", "AUD-003", "59.50", 120, 15),
    ("Audio", "USB Microphone", "AUD-004", "99.00", 7, 10),
    ("Accessories", "USB-C Cable 1m", "ACC-001", "9.90", 400, 50),
    ("Accessories", "USB-C Charger 65W", "ACC-002", "34.00", 220, 30),
    ("Accessories", "Laptop Sleeve 14", "ACC-003", "24.50", 130, 20),
    ("Accessories", "Aluminium Laptop Stand", "ACC-004", "45.00", 90, 15),
    ("Office", "Ergonomic Chair", "OFF-001", "259.00", 70, 5),
    ("Office", "Standing Desk", "OFF-002", "479.00", 4, 5),
    ("Office", "LED Desk Lamp", "OFF-003", "32.00", 140, 15),
    ("Office", "Notebook Pack of 5", "OFF-004", "12.50", 260, 40),
    ("Networking", "Dual-Band Router", "NET-001", "89.00", 100, 10),
    ("Networking", "8-Port Switch", "NET-002", "42.00", 85, 10),
    ("Networking", "USB Wi-Fi Adapter", "NET-003", "19.90", 150, 20),
    ("Networking", "Mesh Wi-Fi Kit", "NET-004", "229.00", 0, 5),
]

# (name, email, phone)
SUPPLIERS = [
    ("Northwind Electronics", "sales@northwind.example", "+1 555 0100"),
    ("Global Gadgets", "orders@globalgadgets.example", "+1 555 0101"),
    ("Office World", "hello@officeworld.example", "+1 555 0102"),
    ("CableCo", "contact@cableco.example", "+1 555 0103"),
]

# category -> [(supplier, cost as a share of the selling price, delivery days)]
SUPPLIERS_BY_CATEGORY = {
    "Laptops": [("Northwind Electronics", "0.70", 14), ("Global Gadgets", "0.74", 7)],
    "Phones": [("Global Gadgets", "0.68", 10)],
    "Audio": [("Global Gadgets", "0.55", 10), ("Northwind Electronics", "0.60", 5)],
    "Accessories": [("CableCo", "0.40", 4)],
    "Office": [("Office World", "0.60", 12)],
    "Networking": [("Northwind Electronics", "0.62", 9), ("CableCo", "0.65", 6)],
}

# sku -> (weight in grams, dimensions, warranty in months)
# Most products have no specification, so the optional side is visible too.
SPECIFICATIONS = {
    "LAP-001": (1190, "30 x 21 x 1.5 cm", 24),
    "LAP-002": (1450, "34 x 23 x 1.6 cm", 24),
    "LAP-004": (2800, "40 x 28 x 2.6 cm", 24),
    "PHO-001": (178, "15 x 7 x 0.8 cm", 12),
    "OFF-001": (14500, "65 x 65 x 120 cm", 36),
    "OFF-002": (32000, "140 x 70 x 125 cm", 60),
}

# (name, email, city)
CUSTOMERS = [
    ("Bright Studio", "office@brightstudio.example", "Lahore"),
    ("Cedar Clinic", "admin@cedarclinic.example", "Karachi"),
    ("Delta School", "it@deltaschool.example", "Islamabad"),
    ("Evergreen Cafe", "hello@evergreen.example", "Lahore"),
    ("Falcon Logistics", "supply@falcon.example", "Karachi"),
    ("Grand Hotel", "purchasing@grandhotel.example", "Islamabad"),
    ("Harbor Law", "office@harborlaw.example", "Karachi"),
    ("Iqra Bookstore", "contact@iqrabooks.example", "Lahore"),
]

ORDER_COUNT = 40
