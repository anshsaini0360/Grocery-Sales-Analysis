# Power BI guide: Grocery delivery sales dashboard

Build time: about 45 minutes in Power BI Desktop (Windows). Source: `data/orders.csv`.

## 1. Load the data

1. Home → **Get data** → **Text/CSV** → pick `data/orders.csv` → **Transform Data**.
2. In Power Query set the column types:
   - `order_date` → Date/Time
   - `order_value` → Fixed decimal number
   - `delivery_minutes` → Whole number (blank values stay as null, which is correct)
   - `order_id` → Whole number, `city` and `category` → Text
3. Add two columns (Add Column → Custom Column):
   - `order_day` = `DateTime.Date([order_date])` (type Date)
   - `hour` = `Time.Hour([order_date])` (Whole number)
4. **Close & Apply**.

Optional: to read from the SQLite database instead, install the SQLite ODBC driver, then Get data → ODBC and use `SELECT * FROM orders_enriched`. The view already gives you month, hour, weekday and the late flag.

## 2. Date table and relationship

Modeling → **New table**:

```DAX
Date =
ADDCOLUMNS (
    CALENDAR ( DATE ( 2026, 1, 1 ), DATE ( 2026, 12, 31 ) ),
    "Year", YEAR ( [Date] ),
    "Month No", MONTH ( [Date] ),
    "Month", FORMAT ( [Date], "mmm" ),
    "Weekday No", WEEKDAY ( [Date], 2 ),
    "Weekday", FORMAT ( [Date], "ddd" )
)
```

Then select the `Month` column and **Sort by column** → `Month No`; select `Weekday` and sort by `Weekday No`.
In Model view drag `Date[Date]` onto `orders[order_day]` (one-to-many, single direction).
Mark `Date` as a date table (Table tools → Mark as date table).

## 3. Measures

Create a table for measures (Home → Enter data, name it `_Measures`) and add:

```DAX
Revenue = SUM ( orders[order_value] )

Orders = COUNTROWS ( orders )

Avg Order Value = DIVIDE ( [Revenue], [Orders] )

Avg Delivery Min = AVERAGE ( orders[delivery_minutes] )

Late Orders =
CALCULATE ( COUNTROWS ( orders ), orders[delivery_minutes] > 45 )

Orders With Time =
CALCULATE ( COUNTROWS ( orders ), NOT ISBLANK ( orders[delivery_minutes] ) )

Late % = DIVIDE ( [Late Orders], [Orders With Time] )

Revenue Prev Month =
CALCULATE ( [Revenue], DATEADD ( 'Date'[Date], -1, MONTH ) )

Revenue MoM % =
DIVIDE ( [Revenue] - [Revenue Prev Month], [Revenue Prev Month] )

Category Share % =
DIVIDE ( [Revenue], CALCULATE ( [Revenue], ALL ( orders[category] ) ) )

Weekend Orders Per Day =
CALCULATE (
    DIVIDE ( [Orders], DISTINCTCOUNT ( orders[order_day] ) ),
    'Date'[Weekday No] >= 6
)

Weekday Orders Per Day =
CALCULATE (
    DIVIDE ( [Orders], DISTINCTCOUNT ( orders[order_day] ) ),
    'Date'[Weekday No] <= 5
)
```

Format `Revenue` and `Avg Order Value` as Currency (₹, English India), `Late %` and `Category Share %` as percentages with one decimal.

## 4. Report page layout (one page, 16:9)

| Area | Visual | Fields |
|---|---|---|
| Top left | **Slicer** (dropdown) | `orders[city]` |
| Top row | 5 **Card** visuals | `Revenue`, `Orders`, `Avg Order Value`, `Avg Delivery Min`, `Late %` |
| Row 2, left (wide) | **Line chart** | X: `Date[Month]`, Y: `Revenue`. Tooltip: `Revenue MoM %`, `Orders` |
| Row 2, right | **Clustered bar chart** | Y: `orders[category]`, X: `Revenue`. Tooltip: `Category Share %`. Sort descending |
| Row 3, left | **Matrix** (heatmap) | Rows: `Date[Weekday]`, Columns: `orders[hour]`, Values: `Orders`. Cell elements → Background color → Gradient (light blue to dark blue) |
| Row 3, right | **Line chart** | X: `orders[hour]`, Y: `Avg Delivery Min` |
| Bottom | **Table** | `orders[city]`, `Orders`, `Revenue`, `Avg Order Value`, `Avg Delivery Min`, `Late %`. Add a data bar on `Late %` |

Tips:
- Turn off **Edit interactions** from the city slicer onto the bottom table if you want it to always show every city (the web page does this).
- Use one blue for every chart and a single accent colour for warnings. Avoid the default multi-colour theme.
- Give every visual a plain-language title, for example "Revenue by month", not "Sum of order_value by Month".
- Add a text box on the page: "Sample data, generated for this project. Not real sales."

## 5. Check your work

Before sharing, confirm these figures match `output/kpis.csv` (all cities, no slicer):

- Orders: 36,432
- Revenue: about ₹1.69 Cr
- Average order: ₹464
- Late %: 6.6%

If a figure is off, check that `delivery_minutes` blanks were not turned into zeros in Power Query.

## 6. Questions the dashboard answers

1. Is the business growing, and how fast? (monthly line, MoM %)
2. Which categories carry the revenue, and is that different from their share of orders? (category bar)
3. When should we staff up? (heatmap)
4. Which hours and cities have slow, late deliveries? (delivery line, city table)
