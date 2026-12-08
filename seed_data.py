"""Demo data: 3 shops, 3 customers, 10 cars, 10 bikes, a few bookings and reviews.

Loaded automatically when the database is created (see init_db in app.py).
"""
import re
from datetime import date, timedelta

from werkzeug.security import generate_password_hash

import sentiment

SHOPS = [  # email, owner name, shop name, phone, address, city
    ("owner1@rentridenow.com", "Ravi Kumar", "Metro Wheels", "9840011111", "12 Anna Salai, Teynampet", "Chennai"),
    ("owner2@rentridenow.com", "Senthil Nathan", "Kovai Car Hub", "9840022222", "45 Avinashi Road, Peelamedu", "Coimbatore"),
    ("owner3@rentridenow.com", "Meena Lakshmi", "Madurai Ride Zone", "9840033333", "8 West Masi Street", "Madurai"),
]
CUSTOMERS = [  # email, name, phone, address, city
    ("demo@rentridenow.com", "Demo Customer", "9841000001", "7 Lake View Road, Adyar", "Chennai"),
    ("priya@rentridenow.com", "Priya S", "9841000002", "22 Race Course Road", "Coimbatore"),
    ("arun@rentridenow.com", "Arun Prakash", "9841000003", "3 KK Nagar Main Road", "Madurai"),
]

# type, brand, model, year, km driven, price/day, fuel, gearbox, seats, shop index, colour, drawing
VEHICLES = [
    ("Car", "Mahindra", "XUV700", 2023, 12400, 2800, "Diesel", "Automatic", 7, 0, "#c9ced6", "suv"),
    ("Car", "BMW", "7 Series", 2022, 18200, 6500, "Petrol", "Automatic", 5, 0, "#2b2e33", "sedan"),
    ("Car", "Hyundai", "Creta", 2023, 9800, 2200, "Petrol", "Manual", 5, 0, "#c9ced6", "suv"),
    ("Car", "Toyota", "Innova Crysta", 2022, 34000, 3200, "Diesel", "Manual", 7, 1, "#e6e6e6", "suv"),
    ("Car", "Maruti Suzuki", "Swift", 2023, 7600, 1300, "Petrol", "Manual", 5, 1, "#c0392b", "hatch"),
    ("Car", "Tata", "Nexon", 2023, 11200, 1900, "Diesel", "Manual", 5, 1, "#2f6fbd", "suv"),
    ("Car", "Kia", "Seltos", 2022, 22100, 2300, "Petrol", "Automatic", 5, 2, "#3d4349", "suv"),
    ("Car", "Honda", "City", 2022, 19800, 2000, "Petrol", "Automatic", 5, 2, "#8a1c2b", "sedan"),
    ("Car", "Mahindra", "Thar", 2023, 8900, 3000, "Diesel", "Manual", 4, 2, "#7a8450", "suv"),
    ("Car", "Mercedes-Benz", "E-Class", 2021, 26500, 7500, "Diesel", "Automatic", 5, 0, "#e9ecef", "sedan"),
    ("Bike", "Royal Enfield", "Classic 350", 2023, 6200, 750, "Petrol", "Manual", 2, 0, "#2e4a3e", "cruiser"),
    ("Bike", "Kawasaki", "Ninja 400", 2022, 9400, 1800, "Petrol", "Manual", 2, 0, "#2fae4f", "sport"),
    ("Bike", "Honda", "Activa 6G", 2023, 4100, 450, "Petrol", "Automatic", 2, 1, "#c9ced6", "scooter"),
    ("Bike", "TVS", "Apache RTR 160", 2023, 5300, 600, "Petrol", "Manual", 2, 1, "#b3261e", "sport"),
    ("Bike", "Bajaj", "Pulsar NS200", 2022, 12800, 700, "Petrol", "Manual", 2, 1, "#1f2a44", "sport"),
    ("Bike", "Yamaha", "R15 V4", 2023, 3900, 1100, "Petrol", "Manual", 2, 2, "#1f5fbf", "sport"),
    ("Bike", "KTM", "Duke 390", 2022, 10500, 1500, "Petrol", "Manual", 2, 2, "#f26a1b", "sport"),
    ("Bike", "Royal Enfield", "Himalayan", 2023, 7200, 1200, "Petrol", "Manual", 2, 2, "#6b7280", "cruiser"),
    ("Bike", "Suzuki", "Access 125", 2023, 3600, 500, "Petrol", "Automatic", 2, 0, "#2b2e33", "scooter"),
    ("Bike", "Hero", "Splendor Plus", 2022, 15400, 400, "Petrol", "Manual", 2, 1, "#8a1c2b", "cruiser"),
]

# customer index, vehicle index, rating, comment, days ago
REVIEWS = [
    (0, 0, 5, "Very smooth drive and the car was spotless. Pickup was quick and the owner was helpful.", 20),
    (1, 0, 4, "Comfortable for a family trip. Good mileage on the highway.", 14),
    (0, 1, 5, "Excellent car, perfect for a wedding function. Highly recommend this shop.", 30),
    (2, 3, 4, "Spacious and reliable. Fast pickup and easy paperwork.", 9),
    (1, 4, 2, "The car was dirty and the pickup was late. Not a great experience.", 11),
    (2, 10, 5, "Great bike, awesome handling and very affordable.", 6),
    (0, 11, 3, "Powerful bike but the brakes needed some attention.", 18),
    (1, 12, 5, "Easy to ride in the city, fast and reliable scooter.", 8),
    (2, 15, 4, "Nice bike and a friendly owner. Smooth ride on the highway.", 12),
    (0, 16, 1, "Worst experience, the bike had a problem and the owner was rude.", 5),
]


def slug(brand, model):
    return re.sub(r"[^a-z0-9]+", "-", f"{brand} {model}".lower()).strip("-")


def seed(db):
    today = date.today()
    owner_ids, customer_ids, vehicle_ids = [], [], []

    for email, name, phone, address, city in [(s[0], s[1], s[3], s[4], s[5]) for s in SHOPS]:
        shop = next(s[2] for s in SHOPS if s[0] == email)
        cur = db.execute(
            "INSERT INTO users (role, name, email, phone, password_hash, address, city, shop_name, status) "
            "VALUES ('owner', ?, ?, ?, ?, ?, ?, ?, 'approved')",
            (name, email, phone, generate_password_hash("owner123"), address, city, shop))
        owner_ids.append(cur.lastrowid)

    for email, name, phone, address, city in CUSTOMERS:
        cur = db.execute(
            "INSERT INTO users (role, name, email, phone, password_hash, address, city, status) "
            "VALUES ('user', ?, ?, ?, ?, ?, ?, 'approved')",
            (name, email, phone, generate_password_hash("demo123"), address, city))
        customer_ids.append(cur.lastrowid)

    for uid, last4 in zip(owner_ids + customer_ids, ["4821", "7730", "1195", "5502", "8816", "3049"]):
        db.execute("INSERT INTO bank_accounts (user_id, holder_name, bank_name, ifsc, last4) "
                   "VALUES (?, (SELECT name FROM users WHERE id = ?), 'State Bank of India', 'SBIN0001234', ?)",
                   (uid, uid, last4))

    hero_map = {
        ("Kawasaki", "Ninja 400"): ("hero/kawasaki-ninja-400.svg", None),
        ("KTM", "Duke 390"): ("hero/ktm-duke-390.svg", "#6e2e0a"),
        ("Mahindra", "XUV700"): ("hero/mahindra-xuv700.svg", "#1f2a44"),
    }

    for i, (vt, brand, model, year, km, price, fuel, gear, seats, shop, colour, _k) in enumerate(VEHICLES):
        hero_img, hero_col = hero_map.get((brand, model), (None, None))
        image = ("vehicles/kawasaki-ninja-png.png"
                 if (brand, model) == ("Kawasaki", "Ninja 400")
                 else f"vehicles/{slug(brand, model)}.svg")
        cur = db.execute(
            "INSERT INTO vehicles (owner_id, vtype, brand, model, year, reg_no, mileage, price_per_day, "
            "fuel, transmission, seats, image, colour, hero_colour, hero_image) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (owner_ids[shop], vt, brand, model, year, f"TN{10 + i:02d}AB{1000 + i}", km, price,
             fuel, gear, seats, image, colour, hero_col, hero_img))
        vehicle_ids.append(cur.lastrowid)

    for cust, veh, rating, comment, days_ago in REVIEWS:
        start = today - timedelta(days=days_ago)
        price = VEHICLES[veh][5]
        db.execute("INSERT INTO bookings (user_id, vehicle_id, start_date, end_date, total_price) VALUES (?, ?, ?, ?, ?)",
                   (customer_ids[cust], vehicle_ids[veh], start.isoformat(), (start + timedelta(days=1)).isoformat(), price * 2))
        db.execute("INSERT INTO reviews (user_id, vehicle_id, rating, comment, sentiment) VALUES (?, ?, ?, ?, ?)",
                   (customer_ids[cust], vehicle_ids[veh], rating, comment, sentiment.analyse(comment, rating)))

    # one upcoming booking so "My bookings" isn't empty for the demo customer
    start = today + timedelta(days=3)
    db.execute("INSERT INTO bookings (user_id, vehicle_id, start_date, end_date, total_price) VALUES (?, ?, ?, ?, ?)",
               (customer_ids[0], vehicle_ids[2], start.isoformat(), (start + timedelta(days=2)).isoformat(), VEHICLES[2][5] * 3))
    db.commit()
