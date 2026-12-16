-- Schema for the grocery delivery sales analysis (SQLite).
-- To run on MySQL or PostgreSQL, change the date functions noted in queries.sql.

DROP VIEW  IF EXISTS orders_enriched;
DROP TABLE IF EXISTS orders;

CREATE TABLE orders (
    order_id         INTEGER PRIMARY KEY,
    order_date       TEXT    NOT NULL,   -- 'YYYY-MM-DD HH:MM:SS'
    city             TEXT    NOT NULL,
    category         TEXT    NOT NULL,   -- main category of the order
    order_value      REAL    NOT NULL CHECK (order_value > 0),
    delivery_minutes INTEGER             -- NULL when not recorded
);

CREATE INDEX idx_orders_date ON orders (order_date);
CREATE INDEX idx_orders_city ON orders (city);

-- One place that derives month, hour, weekday and the late flag,
-- so every query below stays short.
CREATE VIEW orders_enriched AS
SELECT
    order_id,
    order_date,
    date(order_date)                                        AS order_day,
    strftime('%Y-%m', order_date)                           AS month,
    CAST(strftime('%H', order_date) AS INTEGER)             AS hour,
    (CAST(strftime('%w', order_date) AS INTEGER) + 6) % 7   AS weekday_no,   -- Mon = 0 ... Sun = 6
    city,
    category,
    order_value,
    delivery_minutes,
    CASE WHEN delivery_minutes > 45 THEN 1 ELSE 0 END       AS is_late
FROM orders;
