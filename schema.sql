DROP TABLE IF EXISTS reviews;
DROP TABLE IF EXISTS bookings;
DROP TABLE IF EXISTS bank_accounts;
DROP TABLE IF EXISTS vehicles;
DROP TABLE IF EXISTS users;

CREATE TABLE users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    role          TEXT NOT NULL CHECK (role IN ('user', 'owner', 'admin')),
    name          TEXT NOT NULL,
    email         TEXT NOT NULL UNIQUE,
    phone         TEXT,
    password_hash TEXT NOT NULL,
    address       TEXT,
    city          TEXT,
    shop_name     TEXT,
    status        TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'rejected')),
    created_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE vehicles (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    owner_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    vtype         TEXT NOT NULL CHECK (vtype IN ('Car', 'Bike')),
    brand         TEXT NOT NULL,
    model         TEXT NOT NULL,
    year          INTEGER NOT NULL,
    reg_no        TEXT NOT NULL UNIQUE,
    mileage       INTEGER NOT NULL DEFAULT 0,
    fuel          TEXT NOT NULL DEFAULT 'Petrol',
    transmission  TEXT NOT NULL DEFAULT 'Manual',
    seats         INTEGER NOT NULL DEFAULT 5,
    price_per_day INTEGER NOT NULL,
    image         TEXT,
    colour        TEXT NOT NULL DEFAULT '#2b2e33',
    hero_colour   TEXT,
    hero_image    TEXT,
    available     INTEGER NOT NULL DEFAULT 1,
    created_at    TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- only the last 4 digits of the account number are stored
CREATE TABLE bank_accounts (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    holder_name  TEXT NOT NULL,
    bank_name    TEXT NOT NULL,
    ifsc         TEXT NOT NULL,
    last4        TEXT NOT NULL,
    created_at   TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE bookings (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL REFERENCES users(id),
    vehicle_id  INTEGER NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
    start_date  TEXT NOT NULL,
    end_date    TEXT NOT NULL,
    total_price INTEGER NOT NULL,
    status      TEXT NOT NULL DEFAULT 'confirmed' CHECK (status IN ('confirmed', 'cancelled')),
    created_at  TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_bookings_vehicle_dates ON bookings (vehicle_id, start_date, end_date);

CREATE TABLE reviews (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL REFERENCES users(id),
    vehicle_id INTEGER NOT NULL REFERENCES vehicles(id) ON DELETE CASCADE,
    rating     INTEGER NOT NULL CHECK (rating BETWEEN 1 AND 5),
    comment    TEXT NOT NULL,
    sentiment  TEXT NOT NULL CHECK (sentiment IN ('positive', 'neutral', 'negative')),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
