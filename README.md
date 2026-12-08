# RentRideNow

Car and bike rental booking system. Flask + SQLite + plain HTML/CSS/JS.

## Run

    pip install -r requirements.txt
    python app.py

Open http://127.0.0.1:5000. On first run the database is created with demo data:
10 cars, 10 bikes, 3 shops, 3 customers, bookings and reviews.

If you ran an older version, delete `rentridenow.db` first so the new tables and demo data are created.

Demo logins:

| Role | Email | Password |
|------|-------|----------|
| Admin | admin@rentridenow.com | admin123 |
| Customer | demo@rentridenow.com | demo123 |
| Shop owner | owner1@rentridenow.com | owner123 |

(owner2 and owner3 also exist, same password. Customers priya@ and arun@ use demo123.)

Change these before any real deployment.

## Flow

1. User and shop owner register, admin approves them (Approvals page).
2. Owner adds vehicles (photo optional), adds a bank account.
3. User adds a bank account, searches and filters vehicles, books for a date range.
4. After the rental starts the user can post a review. Each review gets a sentiment label (positive, neutral, negative) from `sentiment.py`.
5. Owner sees bookings and reviews, admin sees all bookings.

## Structure

    app.py         routes and database helpers
    schema.sql     tables
    sentiment.py   review sentiment
    seed_data.py   demo shops, vehicles, reviews
    generate_images.py  draws the demo vehicle illustrations
    templates/     Jinja pages
    static/        css, js, uploaded vehicle photos

## Notes

- Passwords are hashed. Only the last 4 digits of a bank account number are stored.
- Set `SECRET_KEY` as an environment variable before deploying.
- Moving to MySQL later: schema.sql maps directly, only the `sqlite3` calls in `get_db()` need changing.
- Blockchain part (booking ledger, smart contracts, token payments) is intentionally left out for now. The `bookings` table is the place to hook it in.

- Demo vehicles use drawn illustrations. Vehicles added by owners use real uploaded photos.
- The vehicle list and detail pages are public, booking needs a customer login.
