"""Generate sample grocery delivery orders and load them into SQLite.

Outputs
    data/orders.csv    one row per order (use this in Power BI)
    data/grocery.db    SQLite database built from schema.sql

The data is synthetic. It has a growth trend, weekend and evening peaks,
a festive-season bump and slower deliveries at peak hours, so the analysis
has something real to find. Run:  python generate_data.py
"""
import csv
import random
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).parent
DATA = ROOT / "data"
SEED = 2026

# city, share of volume, base delivery minutes
CITIES = [("Bengaluru", 1.00, 30), ("Hyderabad", 0.85, 32), ("Pune", 0.65, 29), ("Chennai", 0.50, 34)]
# category, share of orders, typical basket in rupees
CATEGORIES = [
    ("Fruits & vegetables", 0.27, 300),
    ("Dairy & eggs", 0.22, 250),
    ("Staples", 0.20, 760),
    ("Snacks & beverages", 0.19, 400),
    ("Household", 0.12, 560),
]
# relative order volume for each hour of the day (peaks at 8-9am and 6-9pm)
HOUR_WEIGHTS = [1, .5, .3, .2, .2, .5, 1.5, 3.2, 4.5, 4, 3, 2.6, 2.6, 2.4, 2, 2, 2.4, 3.4, 5, 5.6, 4.6, 3, 1.8, 1.1]
DOW_FACTOR = [1.0, 1.0, 1.0, 1.05, 1.12, 1.28, 1.22]  # Mon..Sun
START, DAYS = datetime(2026, 1, 1), 334                # 1 Jan to 30 Nov 2026


def make_orders():
    rnd = random.Random(SEED)
    cat_names = [c[0] for c in CATEGORIES]
    cat_weights = [c[1] for c in CATEGORIES]
    cat_basket = {c[0]: c[2] for c in CATEGORIES}
    rows, order_id = [], 1

    for i in range(DAYS):
        day = START + timedelta(days=i)
        dow, month = day.weekday(), day.month
        trend = 22 + i * 0.06
        season = (1.10 if month >= 10 else 1.0) * (1.05 if 6 <= month <= 8 else 1.0)

        for city, share, base_min in CITIES:
            n = round(trend * share * DOW_FACTOR[dow] * season * (0.9 + 0.2 * rnd.random()))
            for _ in range(n):
                hour = rnd.choices(range(24), HOUR_WEIGHTS)[0]
                minute = rnd.randrange(60)
                category = rnd.choices(cat_names, cat_weights)[0]
                value = cat_basket[category] * (0.55 + rnd.random() * 0.5 + rnd.random() * 0.5)
                if dow >= 5:
                    value *= 1.08
                peak = 9 if 18 <= hour <= 21 else 5 if 8 <= hour <= 9 else 0
                noise = (rnd.random() + rnd.random() + rnd.random() - 1.5) * 10
                minutes = max(12, round(base_min + peak + (2 if month >= 10 else 0) + noise))
                stamp = day.replace(hour=hour, minute=minute, second=rnd.randrange(60))
                rows.append((order_id, stamp.strftime("%Y-%m-%d %H:%M:%S"), city, category, round(value), minutes))
                order_id += 1

    # Real data is never complete: blank out about 2% of delivery times.
    for k in rnd.sample(range(len(rows)), int(len(rows) * 0.02)):
        rows[k] = rows[k][:5] + (None,)
    rows.sort(key=lambda r: r[1])
    return [(i + 1,) + r[1:] for i, r in enumerate(rows)]


def main():
    DATA.mkdir(exist_ok=True)
    rows = make_orders()

    csv_path = DATA / "orders.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["order_id", "order_date", "city", "category", "order_value", "delivery_minutes"])
        w.writerows([r[:5] + ("" if r[5] is None else r[5],) for r in rows])

    db_path = DATA / "grocery.db"
    if db_path.exists():
        db_path.unlink()
    con = sqlite3.connect(db_path)
    con.executescript((ROOT / "schema.sql").read_text(encoding="utf-8"))
    con.executemany("INSERT INTO orders VALUES (?,?,?,?,?,?)", rows)
    con.commit()
    n = con.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    con.close()
    print(f"Wrote {n:,} orders to {csv_path.name} and {db_path.name}")


if __name__ == "__main__":
    main()
