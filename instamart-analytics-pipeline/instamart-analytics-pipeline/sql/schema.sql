-- STAGE 3: database schema (SQLite). Loaded by src/03_load_sql.py
--
--   customers 1---* orders 1---* order_items *---1 products
--                   orders 1---1 delivery_logs

DROP TABLE IF EXISTS delivery_logs;
DROP TABLE IF EXISTS order_items;
DROP TABLE IF EXISTS orders;
DROP TABLE IF EXISTS products;
DROP TABLE IF EXISTS customers;

CREATE TABLE customers (
    user_id      INTEGER PRIMARY KEY,
    city         TEXT NOT NULL,
    zone         TEXT NOT NULL,
    signup_date  TEXT                      -- date of first order in the dataset
);

CREATE TABLE products (
    product_id          INTEGER PRIMARY KEY,
    product_name        TEXT NOT NULL,
    aisle_id            INTEGER,
    department_id       INTEGER,
    aisle               TEXT,
    department          TEXT,              -- used as "category"
    is_placeholder_dept INTEGER,           -- 1 for 'missing' / 'other'
    price               REAL NOT NULL      -- simulated, INR
);

CREATE TABLE orders (
    order_id               INTEGER PRIMARY KEY,
    user_id                INTEGER NOT NULL REFERENCES customers(user_id),
    order_number           INTEGER,
    order_dow              INTEGER,         -- 0=Sat, 1=Sun, 2=Mon ... 6=Fri (assumed)
    order_hour_of_day      INTEGER,
    days_since_prior_order REAL,
    is_first_order         INTEGER,
    order_datetime         TEXT,            -- simulated, 'YYYY-MM-DD HH:MM:SS'
    order_date             TEXT,
    order_month            TEXT,            -- 'YYYY-MM'
    city                   TEXT,
    zone                   TEXT,
    basket_size            INTEGER,
    total_amount           REAL
);

CREATE TABLE order_items (
    order_id          INTEGER NOT NULL REFERENCES orders(order_id),
    product_id        INTEGER NOT NULL REFERENCES products(product_id),
    add_to_cart_order INTEGER,
    reordered         INTEGER,
    quantity          INTEGER,              -- simulated
    PRIMARY KEY (order_id, product_id)
);

CREATE TABLE delivery_logs (
    order_id          INTEGER PRIMARY KEY REFERENCES orders(order_id),
    city              TEXT,
    zone              TEXT,
    promised_minutes  INTEGER,
    dispatch_time     TEXT,
    delivered_time    TEXT,
    delivery_time_min REAL,
    delay_minutes     REAL,
    is_delayed        INTEGER               -- 1 if delivery_time_min > promised_minutes
);

CREATE INDEX idx_orders_user    ON orders(user_id);
CREATE INDEX idx_orders_city    ON orders(city);
CREATE INDEX idx_orders_month   ON orders(order_month);
CREATE INDEX idx_items_product  ON order_items(product_id);
CREATE INDEX idx_delivery_zone  ON delivery_logs(zone);
