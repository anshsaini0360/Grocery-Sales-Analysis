-- Queries behind every panel of the dashboard.
-- analysis.py reads this file and runs each block that starts with "-- name: <id>".
-- Dialect: SQLite. For PostgreSQL use to_char(order_date,'YYYY-MM'), EXTRACT(HOUR ...)
-- and EXTRACT(ISODOW ...) - 1; for MySQL use DATE_FORMAT, HOUR() and WEEKDAY().

-- name: kpis
SELECT
    COUNT(*)                                          AS orders,
    ROUND(SUM(order_value), 0)                        AS revenue,
    ROUND(AVG(order_value), 0)                        AS avg_order_value,
    ROUND(AVG(delivery_minutes), 1)                   AS avg_delivery_min,
    ROUND(100.0 * SUM(is_late) / COUNT(delivery_minutes), 1) AS late_pct
FROM orders_enriched;

-- name: monthly
SELECT
    month,
    COUNT(*)                       AS orders,
    ROUND(SUM(order_value), 0)     AS revenue,
    ROUND(AVG(order_value), 0)     AS avg_order_value
FROM orders_enriched
GROUP BY month
ORDER BY month;

-- name: monthly_growth
-- Month-over-month revenue change using LAG().
WITH m AS (
    SELECT month, SUM(order_value) AS revenue
    FROM orders_enriched
    GROUP BY month
)
SELECT
    month,
    ROUND(revenue, 0) AS revenue,
    ROUND(100.0 * (revenue - LAG(revenue) OVER (ORDER BY month))
          / LAG(revenue) OVER (ORDER BY month), 1) AS mom_growth_pct
FROM m
ORDER BY month;

-- name: category_share
-- Share of revenue and of orders per category, using a window total.
SELECT
    category,
    COUNT(*)                                              AS orders,
    ROUND(SUM(order_value), 0)                            AS revenue,
    ROUND(AVG(order_value), 0)                            AS avg_order_value,
    ROUND(100.0 * SUM(order_value) / SUM(SUM(order_value)) OVER (), 1) AS revenue_share_pct,
    ROUND(100.0 * COUNT(*)         / SUM(COUNT(*))         OVER (), 1) AS order_share_pct
FROM orders_enriched
GROUP BY category
ORDER BY revenue DESC;

-- name: weekday_hour
-- Feeds the heatmap: orders by weekday (Mon = 0) and hour.
SELECT weekday_no, hour, COUNT(*) AS orders
FROM orders_enriched
GROUP BY weekday_no, hour
ORDER BY weekday_no, hour;

-- name: busiest_slots
SELECT
    CASE weekday_no WHEN 0 THEN 'Mon' WHEN 1 THEN 'Tue' WHEN 2 THEN 'Wed' WHEN 3 THEN 'Thu'
                    WHEN 4 THEN 'Fri' WHEN 5 THEN 'Sat' ELSE 'Sun' END AS weekday,
    hour,
    COUNT(*) AS orders
FROM orders_enriched
GROUP BY weekday_no, hour
ORDER BY orders DESC
LIMIT 5;

-- name: weekend_vs_weekday
-- Average orders per day, weekdays against weekends.
WITH daily AS (
    SELECT order_day, weekday_no, COUNT(*) AS orders
    FROM orders_enriched
    GROUP BY order_day, weekday_no
)
SELECT
    CASE WHEN weekday_no >= 5 THEN 'Weekend' ELSE 'Weekday' END AS day_type,
    COUNT(*)                     AS days,
    ROUND(AVG(orders), 0)        AS avg_orders_per_day
FROM daily
GROUP BY day_type;

-- name: delivery_by_hour
SELECT
    hour,
    COUNT(delivery_minutes)                                        AS orders_with_time,
    ROUND(AVG(delivery_minutes), 1)                                AS avg_delivery_min,
    ROUND(100.0 * SUM(is_late) / COUNT(delivery_minutes), 1)       AS late_pct
FROM orders_enriched
WHERE delivery_minutes IS NOT NULL
GROUP BY hour
HAVING COUNT(delivery_minutes) >= 10
ORDER BY hour;

-- name: city_summary
SELECT
    city,
    COUNT(*)                                                     AS orders,
    ROUND(SUM(order_value), 0)                                   AS revenue,
    ROUND(AVG(order_value), 0)                                   AS avg_order_value,
    ROUND(AVG(delivery_minutes), 1)                              AS avg_delivery_min,
    ROUND(100.0 * SUM(is_late) / COUNT(delivery_minutes), 1)     AS late_pct,
    RANK() OVER (ORDER BY SUM(order_value) DESC)                 AS revenue_rank
FROM orders_enriched
GROUP BY city
ORDER BY revenue DESC;

-- name: category_by_city
-- Revenue share of each category inside each city.
SELECT
    city,
    category,
    ROUND(SUM(order_value), 0) AS revenue,
    ROUND(100.0 * SUM(order_value) / SUM(SUM(order_value)) OVER (PARTITION BY city), 1) AS share_in_city_pct
FROM orders_enriched
GROUP BY city, category
ORDER BY city, revenue DESC;
