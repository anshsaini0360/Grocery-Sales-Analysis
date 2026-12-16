"""Run every query in queries.sql, save the results and draw the charts.

Needs: pandas, matplotlib.   Run after generate_data.py:  python analysis.py

Outputs
    output/<query name>.csv     one file per query (handy as Power BI sources too)
    output/*.png                three charts
    output/findings.txt         the headline findings in plain words
"""
import re
import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).parent
OUT = ROOT / "output"
DB = ROOT / "data" / "grocery.db"
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
BLUE = "#257de0"


def load_queries(path):
    """Split queries.sql into {name: sql} using the '-- name:' markers."""
    text = path.read_text(encoding="utf-8")
    parts = re.split(r"^-- name:\s*(\w+)\s*$", text, flags=re.M)
    return {parts[i]: parts[i + 1].strip() for i in range(1, len(parts), 2)}


def rupees(v):
    return f"₹{v / 1e7:.2f} Cr" if v >= 1e7 else f"₹{v / 1e5:.1f} L" if v >= 1e5 else f"₹{v:,.0f}"


def hour_label(h):
    return f"{h % 12 or 12}{'am' if h < 12 else 'pm'}"


def style(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    ax.grid(axis="y", color="#e7e7e7", linewidth=0.8)
    ax.set_axisbelow(True)


def chart_monthly(df):
    fig, ax = plt.subplots(figsize=(8, 3.6))
    ax.plot(df["month"], df["revenue"] / 1e5, color=BLUE, linewidth=2)
    ax.fill_between(df["month"], df["revenue"] / 1e5, color=BLUE, alpha=0.1)
    ax.scatter(df["month"].iloc[-1], df["revenue"].iloc[-1] / 1e5, color=BLUE, zorder=3)
    ax.set_ylim(bottom=0)
    ax.set_ylabel("Revenue (₹ lakh)")
    ax.set_title("Revenue by month", loc="left", fontweight="bold")
    style(ax)
    fig.tight_layout()
    fig.savefig(OUT / "monthly_revenue.png", dpi=160)
    plt.close(fig)


def chart_category(df):
    fig, ax = plt.subplots(figsize=(8, 3.2))
    d = df.sort_values("revenue")
    ax.barh(d["category"], d["revenue"] / 1e5, color=BLUE, height=0.55)
    for y, (rev, share) in enumerate(zip(d["revenue"], d["revenue_share_pct"])):
        ax.text(rev / 1e5 + 0.4, y, f"{rupees(rev)}  ({share:.0f}%)", va="center", fontsize=9)
    ax.set_xlim(right=d["revenue"].max() / 1e5 * 1.28)
    ax.set_xlabel("Revenue (₹ lakh)")
    ax.set_title("Revenue by category", loc="left", fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT / "category_revenue.png", dpi=160)
    plt.close(fig)


def chart_heatmap(df):
    grid = df.pivot(index="weekday_no", columns="hour", values="orders").reindex(index=range(7), columns=range(24)).fillna(0)
    fig, ax = plt.subplots(figsize=(9, 3.4))
    im = ax.imshow(grid.values, cmap="Blues", aspect="auto")
    ax.set_yticks(range(7), DAYS)
    ax.set_xticks(range(0, 24, 3), [hour_label(h) for h in range(0, 24, 3)])
    ax.set_title("When people order (orders by weekday and hour)", loc="left", fontweight="bold")
    fig.colorbar(im, ax=ax, label="Orders", pad=0.01)
    fig.tight_layout()
    fig.savefig(OUT / "order_heatmap.png", dpi=160)
    plt.close(fig)


def main():
    OUT.mkdir(exist_ok=True)
    con = sqlite3.connect(DB)
    results = {}
    for name, sql in load_queries(ROOT / "queries.sql").items():
        df = pd.read_sql_query(sql, con)
        df.to_csv(OUT / f"{name}.csv", index=False)
        results[name] = df
        print(f"\n== {name} ({len(df)} rows)")
        print(df.head(8).to_string(index=False))
    con.close()

    chart_monthly(results["monthly"])
    chart_category(results["category_share"])
    chart_heatmap(results["weekday_hour"])

    # ---- findings in words ----
    k = results["kpis"].iloc[0]
    m = results["monthly"]
    cat = results["category_share"].iloc[0]
    slot = results["busiest_slots"].iloc[0]
    wk = results["weekend_vs_weekday"].set_index("day_type")["avg_orders_per_day"]
    dh = results["delivery_by_hour"]
    slow = dh.loc[dh["avg_delivery_min"].idxmax()]
    city = results["city_summary"]
    worst = city.loc[city["late_pct"].idxmax()]
    growth = (m["revenue"].iloc[-1] / m["revenue"].iloc[0] - 1) * 100

    lines = [
        f"Total: {int(k.orders):,} orders, {rupees(k.revenue)} revenue, average order ₹{k.avg_order_value:,.0f}.",
        f"Monthly revenue grew {growth:.0f}% from {m['month'].iloc[0]} to {m['month'].iloc[-1]}.",
        f"{cat.category} is the biggest category: {cat.revenue_share_pct:.0f}% of revenue from {cat.order_share_pct:.0f}% of orders.",
        f"Busiest slot: {slot.weekday} {hour_label(int(slot.hour))}, {int(slot.orders):,} orders.",
        f"Weekends average {wk['Weekend']:.0f} orders a day against {wk['Weekday']:.0f} on weekdays.",
        f"Slowest deliveries are for orders placed at {hour_label(int(slow.hour))}: {slow.avg_delivery_min:.0f} min on average, {slow.late_pct:.0f}% late (overall {k.late_pct:.1f}%).",
        f"{worst.city} has the highest late share at {worst.late_pct:.1f}%.",
    ]
    (OUT / "findings.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\nFindings\n" + "\n".join("- " + s for s in lines))


if __name__ == "__main__":
    main()
