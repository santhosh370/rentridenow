import os
import re
import sqlite3
import uuid
from datetime import date
from functools import wraps

from flask import (Flask, abort, flash, g, redirect, render_template,
                   request, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash

import sentiment

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("SECRET_KEY", "change-this-before-deploying"),
    DATABASE=os.environ.get("DATABASE_PATH", os.path.join(BASE_DIR, "rentridenow.db")),
    UPLOAD_FOLDER=os.path.join(BASE_DIR, "static", "uploads"),
    MAX_CONTENT_LENGTH=2 * 1024 * 1024,
)
ALLOWED_IMAGES = {"png", "jpg", "jpeg", "webp"}
ALLOWED_HERO_IMAGES = {"png", "svg"}

VEHICLE_SELECT = """
    SELECT v.*, u.shop_name, u.city,
           (SELECT ROUND(AVG(rating), 1) FROM reviews r WHERE r.vehicle_id = v.id) AS avg_rating
    FROM vehicles v JOIN users u ON u.id = v.owner_id
    WHERE u.status = 'approved' AND v.available = 1
"""


# ---------------------------------------------------------------- database
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


@app.teardown_appcontext
def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def query(sql, args=(), one=False):
    rows = get_db().execute(sql, args).fetchall()
    if one:
        return rows[0] if rows else None
    return rows


def execute(sql, args=()):
    db = get_db()
    cur = db.execute(sql, args)
    db.commit()
    return cur.lastrowid


def init_db(seed=True):
    db = get_db()
    with open(os.path.join(BASE_DIR, "schema.sql")) as f:
        db.executescript(f.read())
    db.execute(
        "INSERT INTO users (role, name, email, phone, password_hash, status) "
        "VALUES ('admin', 'Administrator', 'admin@rentridenow.com', '0000000000', ?, 'approved')",
        (generate_password_hash("admin123"),),
    )
    db.commit()
    if seed:
        import seed_data
        seed_data.seed(db)


@app.cli.command("init-db")
def init_db_command():
    init_db()
    print("Database created with demo data. Admin: admin@rentridenow.com / admin123")


if not os.path.exists(app.config["DATABASE"]):
    with app.app_context():
        init_db()
os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)


def ensure_hero_schema():
    """Backfill colour, hero_colour, and hero_image columns on existing databases."""
    db = sqlite3.connect(app.config["DATABASE"])
    try:
        cols = {row[1] for row in db.execute("PRAGMA table_info(vehicles)").fetchall()}
        changed = False
        if "colour" not in cols:
            db.execute("ALTER TABLE vehicles ADD COLUMN colour TEXT NOT NULL DEFAULT '#2b2e33'")
            changed = True
        if "hero_colour" not in cols:
            db.execute("ALTER TABLE vehicles ADD COLUMN hero_colour TEXT")
            changed = True
        if "hero_image" not in cols:
            db.execute("ALTER TABLE vehicles ADD COLUMN hero_image TEXT")
            changed = True
        if changed:
            import seed_data
            hero_map = {
                ("Kawasaki", "Ninja 400"): ("hero/kawasaki-ninja-400.svg", None),
                ("KTM", "Duke 390"): ("hero/ktm-duke-390.svg", "#6e2e0a"),
                ("Mahindra", "XUV700"): ("hero/mahindra-xuv700.svg", "#1f2a44"),
            }
            for _vt, brand, model, *_rest, colour, _k in seed_data.VEHICLES:
                hero_img, hero_col = hero_map.get((brand, model), (None, None))
                db.execute(
                    "UPDATE vehicles SET colour = ?, hero_colour = ?, hero_image = ? WHERE brand = ? AND model = ?",
                    (colour, hero_col, hero_img, brand, model),
                )
            db.commit()
    finally:
        db.close()


ensure_hero_schema()


def ensure_hero_images():
    fallback_images = {
        ("Kawasaki", "Ninja 400"): "hero/kawasaki-ninja-400.svg",
        ("KTM", "Duke 390"): "hero/ktm-duke-390.svg",
        ("Mahindra", "XUV700"): "hero/mahindra-xuv700.svg",
    }
    db = sqlite3.connect(app.config["DATABASE"])
    try:
        rows = db.execute(
            "SELECT id, brand, model, hero_image FROM vehicles "
            "WHERE hero_image IS NOT NULL AND hero_image != ''"
        ).fetchall()
        for vehicle_id, brand, model, hero_image in rows:
            fallback = fallback_images.get((brand, model))
            if (fallback and not os.path.isfile(os.path.join(BASE_DIR, "static", hero_image))
                    and os.path.isfile(os.path.join(BASE_DIR, "static", fallback))):
                db.execute(
                    "UPDATE vehicles SET hero_image = ? WHERE id = ?",
                    (fallback, vehicle_id),
                )
        db.execute(
            "UPDATE vehicles SET hero_image = NULL "
            "WHERE brand = ? AND model = ?",
            ("Mahindra", "Thar"),
        )
        db.commit()
    finally:
        db.close()


ensure_hero_images()


def ensure_vehicle_images():
    db = sqlite3.connect(app.config["DATABASE"])
    try:
        db.execute(
            "UPDATE vehicles SET image = ? WHERE brand = ? AND model = ? AND image = ?",
            ("vehicles/kawasaki-ninja-png.png", "Kawasaki", "Ninja 400",
             "vehicles/kawasaki-ninja-400.svg"),
        )
        db.commit()
    finally:
        db.close()


ensure_vehicle_images()


# ---------------------------------------------------------------- auth helpers
@app.before_request
def load_user():
    uid = session.get("uid")
    g.user = query("SELECT * FROM users WHERE id = ?", (uid,), one=True) if uid else None


@app.context_processor
def inject_user():
    return {"user": g.get("user"), "today": date.today().isoformat()}


def role_required(*roles):
    def decorator(view):
        @wraps(view)
        def wrapper(*args, **kwargs):
            if g.user is None:
                flash("Please log in to continue.", "warning")
                return redirect(url_for("login", next=request.path))
            if g.user["role"] not in roles:
                abort(403)
            return view(*args, **kwargs)
        return wrapper
    return decorator


def landing_for(role):
    return {"user": "search", "owner": "owner_vehicles", "admin": "admin_approvals"}[role]


def safe_next(target):
    if target and target.startswith("/") and not target.startswith("//"):
        return target
    return None


def parse_date(value):
    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError):
        return None


@app.errorhandler(403)
def forbidden(_e):
    return render_template("error.html", code=403, message="You don't have access to this page."), 403


@app.errorhandler(404)
def not_found(_e):
    return render_template("error.html", code=404, message="That page doesn't exist."), 404


@app.errorhandler(413)
def too_large(_e):
    return render_template("error.html", code=413, message="Image is too large. Keep it under 2 MB."), 413


# ---------------------------------------------------------------- public pages
@app.route("/")
def index():
    if g.user:
        return redirect(url_for(landing_for(g.user["role"])))
    popular = VEHICLE_SELECT + (" AND v.vtype = ? ORDER BY (SELECT COUNT(*) FROM reviews r "
                                "WHERE r.vehicle_id = v.id) DESC, v.id LIMIT 4")
    hero_rows = query("""
        SELECT v.id, v.brand, v.model, v.vtype, v.price_per_day, v.fuel, v.transmission,
               v.seats, v.mileage, v.colour, v.hero_colour, v.hero_image,
               (SELECT ROUND(AVG(rating), 1) FROM reviews r WHERE r.vehicle_id = v.id) AS avg_rating
        FROM vehicles v JOIN users u ON u.id = v.owner_id
        WHERE u.status = 'approved'
          AND v.hero_image IS NOT NULL AND v.hero_image != ''
        ORDER BY CASE v.model
            WHEN 'Ninja 400' THEN 1
            WHEN 'Duke 390' THEN 2
            WHEN 'XUV700' THEN 3
            ELSE 5
        END, v.id DESC
        LIMIT 4
    """)
    hero_slides = [dict(r) for r in hero_rows]
    stats = query("""SELECT (SELECT COUNT(*) FROM vehicles) AS vehicles,
                            (SELECT COUNT(*) FROM users WHERE role = 'owner' AND status = 'approved') AS shops""",
                  one=True)
    return render_template("index.html", cars=query(popular, ("Car",)), bikes=query(popular, ("Bike",)),
                           stats=stats, hero_slides=hero_slides)


@app.route("/register/<role>", methods=["GET", "POST"])
def register(role):
    if role not in ("user", "owner"):
        abort(404)
    if request.method == "POST":
        f = request.form
        name = f.get("name", "").strip()
        email = f.get("email", "").strip().lower()
        phone = f.get("phone", "").strip()
        address = f.get("address", "").strip()
        city = f.get("city", "").strip()
        shop = f.get("shop_name", "").strip()
        password = f.get("password", "")

        error = None
        if not (name and email and phone and address and city):
            error = "Fill in all the fields."
        elif role == "owner" and not shop:
            error = "Enter your shop name."
        elif not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            error = "Enter a valid email address."
        elif not re.fullmatch(r"\d{10}", phone):
            error = "Phone number must be 10 digits."
        elif len(password) < 6:
            error = "Password must be at least 6 characters."
        elif query("SELECT 1 FROM users WHERE email = ?", (email,), one=True):
            error = "That email is already registered."

        if error:
            flash(error, "error")
            return render_template("register.html", role=role, form=f)

        execute(
            "INSERT INTO users (role, name, email, phone, password_hash, address, city, shop_name) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (role, name, email, phone, generate_password_hash(password), address, city, shop or None),
        )
        flash("Registered. You can log in once the admin approves your account.", "success")
        return redirect(url_for("login"))
    return render_template("register.html", role=role, form={})


@app.route("/login", methods=["GET", "POST"])
def login():
    nxt = safe_next(request.values.get("next"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        u = query("SELECT * FROM users WHERE email = ?", (email,), one=True)
        if u is None or not check_password_hash(u["password_hash"], password):
            flash("Wrong email or password.", "error")
        elif u["status"] == "pending":
            flash("Your account is waiting for admin approval.", "warning")
        elif u["status"] == "rejected":
            flash("Your registration was rejected by the admin.", "error")
        else:
            session.clear()
            session["uid"] = u["id"]
            return redirect(nxt or url_for(landing_for(u["role"])))
    return render_template("login.html", next=nxt)


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


# ---------------------------------------------------------------- customer
@app.route("/vehicles")
def search():
    a = request.args
    sql, args = VEHICLE_SELECT, []
    if a.get("vtype") in ("Car", "Bike"):
        sql += " AND v.vtype = ?"
        args.append(a["vtype"])
    if a.get("brand"):
        sql += " AND v.brand = ?"
        args.append(a["brand"])
    if a.get("max_price", "").isdigit():
        sql += " AND v.price_per_day <= ?"
        args.append(int(a["max_price"]))
    if a.get("owner", "").isdigit():
        sql += " AND v.owner_id = ?"
        args.append(int(a["owner"]))
    start, end = parse_date(a.get("start")), parse_date(a.get("end"))
    if start and end and end >= start:
        sql += (" AND v.id NOT IN (SELECT vehicle_id FROM bookings WHERE status = 'confirmed' "
                "AND start_date <= ? AND end_date >= ?)")
        args += [end.isoformat(), start.isoformat()]
    order = {"price_desc": "v.price_per_day DESC", "newest": "v.year DESC, v.id DESC"}.get(a.get("sort"), "v.price_per_day")
    vehicles = query(sql + " ORDER BY " + order, args)
    brands = [r["brand"] for r in query("SELECT DISTINCT brand FROM vehicles ORDER BY brand")]
    return render_template("search.html", vehicles=vehicles, brands=brands, f=a)


@app.route("/vehicle/<int:vid>")
def vehicle(vid):
    v = query("""SELECT v.*, u.shop_name, u.city, u.address, u.phone,
                        (SELECT ROUND(AVG(rating), 1) FROM reviews r WHERE r.vehicle_id = v.id) AS avg_rating
                 FROM vehicles v JOIN users u ON u.id = v.owner_id WHERE v.id = ?""", (vid,), one=True)
    if v is None:
        abort(404)
    reviews = query("""SELECT r.*, u.name FROM reviews r JOIN users u ON u.id = r.user_id
                       WHERE r.vehicle_id = ? ORDER BY r.created_at DESC, r.id DESC""", (vid,))
    positive_pct = None
    if reviews:
        positive_pct = round(100 * sum(r["sentiment"] == "positive" for r in reviews) / len(reviews))
    can_review = bool(g.user and g.user["role"] == "user" and query(
        "SELECT 1 FROM bookings WHERE user_id = ? AND vehicle_id = ? AND status = 'confirmed' AND start_date <= ?",
        (g.user["id"], vid, date.today().isoformat()), one=True))
    return render_template("vehicle.html", v=v, reviews=reviews, can_review=can_review,
                           positive_pct=positive_pct, f=request.args)


@app.route("/book/<int:vid>", methods=["POST"])
@role_required("user")
def book(vid):
    v = query("SELECT * FROM vehicles WHERE id = ? AND available = 1", (vid,), one=True)
    if v is None:
        abort(404)
    start, end = parse_date(request.form.get("start")), parse_date(request.form.get("end"))

    if not start or not end:
        flash("Pick both a start and an end date.", "error")
    elif start < date.today():
        flash("Start date can't be in the past.", "error")
    elif end < start:
        flash("End date must be on or after the start date.", "error")
    elif not query("SELECT 1 FROM bank_accounts WHERE user_id = ?", (g.user["id"],), one=True):
        flash("Add a bank account before booking.", "warning")
        return redirect(url_for("account"))
    elif query("""SELECT 1 FROM bookings WHERE vehicle_id = ? AND status = 'confirmed'
                  AND start_date <= ? AND end_date >= ?""",
               (vid, end.isoformat(), start.isoformat()), one=True):
        flash("This vehicle is already booked for those dates.", "error")
    else:
        days = (end - start).days + 1
        execute("INSERT INTO bookings (user_id, vehicle_id, start_date, end_date, total_price) "
                "VALUES (?, ?, ?, ?, ?)",
                (g.user["id"], vid, start.isoformat(), end.isoformat(), days * v["price_per_day"]))
        flash(f"Booking confirmed for {days} day(s). Total: Rs. {days * v['price_per_day']}.", "success")
        return redirect(url_for("my_bookings"))
    return redirect(url_for("vehicle", vid=vid, start=request.form.get("start"), end=request.form.get("end")))


@app.route("/my-bookings")
@role_required("user")
def my_bookings():
    rows = query("""SELECT b.*, v.brand, v.model, v.image, u.shop_name FROM bookings b
                    JOIN vehicles v ON v.id = b.vehicle_id JOIN users u ON u.id = v.owner_id
                    WHERE b.user_id = ? ORDER BY b.created_at DESC""", (g.user["id"],))
    return render_template("bookings.html", bookings=rows)


@app.route("/cancel/<int:bid>", methods=["POST"])
@role_required("user")
def cancel(bid):
    b = query("SELECT * FROM bookings WHERE id = ? AND user_id = ?", (bid, g.user["id"]), one=True)
    if b is None:
        abort(404)
    if b["status"] != "confirmed" or b["start_date"] <= date.today().isoformat():
        flash("Only upcoming bookings can be cancelled.", "error")
    else:
        execute("UPDATE bookings SET status = 'cancelled' WHERE id = ?", (bid,))
        flash("Booking cancelled.", "success")
    return redirect(url_for("my_bookings"))


@app.route("/review/<int:vid>", methods=["POST"])
@role_required("user")
def review(vid):
    allowed = query("SELECT 1 FROM bookings WHERE user_id = ? AND vehicle_id = ? "
                    "AND status = 'confirmed' AND start_date <= ?",
                    (g.user["id"], vid, date.today().isoformat()), one=True)
    if not allowed:
        abort(403)
    comment = request.form.get("comment", "").strip()
    rating = request.form.get("rating", "")
    if not comment or not rating.isdigit() or not 1 <= int(rating) <= 5:
        flash("Give a rating from 1 to 5 and write a short comment.", "error")
    else:
        label = sentiment.analyse(comment, int(rating))
        execute("INSERT INTO reviews (user_id, vehicle_id, rating, comment, sentiment) VALUES (?, ?, ?, ?, ?)",
                (g.user["id"], vid, int(rating), comment, label))
        flash("Thanks, your review is posted.", "success")
    return redirect(url_for("vehicle", vid=vid) + "#reviews")


@app.route("/nearby")
@role_required("user")
def nearby():
    city = request.args.get("city", g.user["city"] or "").strip()
    shops = query("""
        SELECT u.id, u.shop_name, u.address, u.city, u.phone,
               (SELECT COUNT(*) FROM vehicles v WHERE v.owner_id = u.id AND v.available = 1) AS vehicle_count,
               (SELECT ROUND(AVG(r.rating), 1) FROM reviews r JOIN vehicles v ON v.id = r.vehicle_id
                 WHERE v.owner_id = u.id) AS avg_rating,
               (SELECT COUNT(*) FROM reviews r JOIN vehicles v ON v.id = r.vehicle_id
                 WHERE v.owner_id = u.id) AS review_count,
               (SELECT COUNT(*) FROM reviews r JOIN vehicles v ON v.id = r.vehicle_id
                 WHERE v.owner_id = u.id AND r.sentiment = 'positive') AS positive_count
        FROM users u WHERE u.role = 'owner' AND u.status = 'approved' AND u.city LIKE ?
        ORDER BY u.shop_name""", (f"%{city}%",))
    return render_template("nearby.html", shops=shops, city=city)


# ---------------------------------------------------------------- bank account (user + owner)
@app.route("/account", methods=["GET", "POST"])
@role_required("user", "owner")
def account():
    if request.method == "POST":
        f = request.form
        holder, bank = f.get("holder_name", "").strip(), f.get("bank_name", "").strip()
        ifsc = f.get("ifsc", "").strip().upper()
        number = re.sub(r"\s", "", f.get("account_number", ""))
        if not (holder and bank):
            flash("Fill in all the fields.", "error")
        elif not re.fullmatch(r"[A-Z]{4}0[A-Z0-9]{6}", ifsc):
            flash("Enter a valid IFSC code (for example SBIN0001234).", "error")
        elif not re.fullmatch(r"\d{9,18}", number):
            flash("Account number must be 9 to 18 digits.", "error")
        else:
            # never keep the full number, last 4 is enough for display
            execute("INSERT INTO bank_accounts (user_id, holder_name, bank_name, ifsc, last4) "
                    "VALUES (?, ?, ?, ?, ?)", (g.user["id"], holder, bank, ifsc, number[-4:]))
            flash("Bank account saved.", "success")
            return redirect(url_for("account"))
    accounts = query("SELECT * FROM bank_accounts WHERE user_id = ? ORDER BY id DESC", (g.user["id"],))
    return render_template("account.html", accounts=accounts)


@app.route("/account/delete/<int:aid>", methods=["POST"])
@role_required("user", "owner")
def delete_account(aid):
    execute("DELETE FROM bank_accounts WHERE id = ? AND user_id = ?", (aid, g.user["id"]))
    flash("Bank account removed.", "success")
    return redirect(url_for("account"))


# ---------------------------------------------------------------- shop owner
@app.route("/owner/vehicles")
@role_required("owner")
def owner_vehicles():
    rows = query("SELECT * FROM vehicles WHERE owner_id = ? ORDER BY id DESC", (g.user["id"],))
    return render_template("owner_vehicles.html", vehicles=rows)


@app.route("/owner/add-vehicle", methods=["GET", "POST"])
@role_required("owner")
def add_vehicle():
    if request.method == "POST":
        f = request.form
        vtype, brand, model = f.get("vtype", ""), f.get("brand", "").strip(), f.get("model", "").strip()
        reg_no = f.get("reg_no", "").strip().upper()
        year, mileage, price = f.get("year", ""), f.get("mileage", ""), f.get("price_per_day", "")
        fuel, gearbox, seats = f.get("fuel", ""), f.get("transmission", ""), f.get("seats", "")
        colour = f.get("colour", "#2b2e33").strip()
        image = request.files.get("image")
        hero_img = request.files.get("hero_image")

        error = None
        if vtype not in ("Car", "Bike") or not (brand and model and reg_no):
            error = "Fill in all the fields."
        elif fuel not in ("Petrol", "Diesel", "Electric", "CNG") or gearbox not in ("Manual", "Automatic"):
            error = "Choose the fuel type and transmission."
        elif not re.fullmatch(r"#[0-9a-fA-F]{6}", colour):
            error = "Choose a valid vehicle colour."
        elif not (seats.isdigit() and 1 <= int(seats) <= 9):
            error = "Seats must be between 1 and 9."
        elif not (year.isdigit() and 1990 <= int(year) <= date.today().year + 1):
            error = "Enter a valid year."
        elif not (mileage.isdigit() and price.isdigit() and int(price) > 0):
            error = "Kilometres driven and price must be positive numbers."
        elif query("SELECT 1 FROM vehicles WHERE reg_no = ?", (reg_no,), one=True):
            error = "A vehicle with this registration number already exists."

        filename = None
        if not error and image and image.filename:
            ext = image.filename.rsplit(".", 1)[-1].lower()
            if ext not in ALLOWED_IMAGES:
                error = "Image must be png, jpg or webp."
            else:
                name = f"{uuid.uuid4().hex}.{ext}"
                image.save(os.path.join(app.config["UPLOAD_FOLDER"], name))
                filename = "uploads/" + name

        hero_filename = None
        if not error and hero_img and hero_img.filename:
            ext = hero_img.filename.rsplit(".", 1)[-1].lower()
            if ext not in ALLOWED_HERO_IMAGES:
                error = "Hero carousel image must be a transparent png or svg."
            else:
                name = f"hero_{uuid.uuid4().hex}.{ext}"
                hero_img.save(os.path.join(app.config["UPLOAD_FOLDER"], name))
                hero_filename = "uploads/" + name

        if error:
            flash(error, "error")
            return render_template("owner_add.html", form=f)

        execute("INSERT INTO vehicles (owner_id, vtype, brand, model, year, reg_no, mileage, price_per_day, "
                "fuel, transmission, seats, image, colour, hero_image) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (g.user["id"], vtype, brand, model, int(year), reg_no, int(mileage), int(price),
                 fuel, gearbox, int(seats), filename, colour, hero_filename))
        flash("Vehicle added.", "success")
        return redirect(url_for("owner_vehicles"))
    return render_template("owner_add.html", form={})


@app.route("/owner/toggle/<int:vid>", methods=["POST"])
@role_required("owner")
def toggle_vehicle(vid):
    execute("UPDATE vehicles SET available = 1 - available WHERE id = ? AND owner_id = ?", (vid, g.user["id"]))
    return redirect(url_for("owner_vehicles"))


@app.route("/owner/bookings")
@role_required("owner")
def owner_bookings():
    rows = query("""SELECT b.*, v.brand, v.model, u.name AS customer, u.phone FROM bookings b
                    JOIN vehicles v ON v.id = b.vehicle_id JOIN users u ON u.id = b.user_id
                    WHERE v.owner_id = ? ORDER BY b.created_at DESC""", (g.user["id"],))
    return render_template("owner_bookings.html", bookings=rows)


@app.route("/owner/reviews")
@role_required("owner")
def owner_reviews():
    rows = query("""SELECT r.*, v.brand, v.model, u.name FROM reviews r
                    JOIN vehicles v ON v.id = r.vehicle_id JOIN users u ON u.id = r.user_id
                    WHERE v.owner_id = ? ORDER BY r.created_at DESC""", (g.user["id"],))
    counts = {"positive": 0, "neutral": 0, "negative": 0}
    for r in rows:
        counts[r["sentiment"]] += 1
    return render_template("owner_reviews.html", reviews=rows, counts=counts)


# ---------------------------------------------------------------- admin
@app.route("/admin/approvals")
@role_required("admin")
def admin_approvals():
    pending = query("SELECT * FROM users WHERE status = 'pending' AND role != 'admin' ORDER BY created_at")
    return render_template("admin_approvals.html", pending=pending)


@app.route("/admin/decision/<int:uid>/<action>", methods=["POST"])
@role_required("admin")
def admin_decision(uid, action):
    if action not in ("approve", "reject"):
        abort(404)
    execute("UPDATE users SET status = ? WHERE id = ? AND role != 'admin'",
            ("approved" if action == "approve" else "rejected", uid))
    flash(f"Account {action}d.", "success")
    return redirect(url_for("admin_approvals"))


@app.route("/admin/bookings")
@role_required("admin")
def admin_bookings():
    rows = query("""SELECT b.*, v.brand, v.model, c.name AS customer, o.shop_name FROM bookings b
                    JOIN vehicles v ON v.id = b.vehicle_id
                    JOIN users c ON c.id = b.user_id JOIN users o ON o.id = v.owner_id
                    ORDER BY b.created_at DESC""")
    return render_template("admin_bookings.html", bookings=rows)


if __name__ == "__main__":
    app.run(debug=True)
