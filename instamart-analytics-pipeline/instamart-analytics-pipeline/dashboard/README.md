# Power BI dashboard (Stage 5)

Save your finished file here as `instamart_dashboard.pbix` and add screenshots to `dashboard/screenshots/`.

## 1. Connect
Power BI Desktop → **Get Data → Text/CSV**, load these five files from `data/clean/`:
`customers`, `products`, `orders`, `order_items`, `delivery_logs`.

In Power Query set data types: `orders[order_date]` = **Date**, `orders[order_datetime]`, `delivery_logs[dispatch_time]` and `[delivered_time]` = **Date/Time**, `products[price]` and `orders[total_amount]` = **Fixed decimal**.
(Alternative: connect to `data/instamart.db` through an SQLite ODBC driver.)

## 2. Model view: relationships (all single direction, one-to-many)
| From (one) | To (many) |
|---|---|
| customers[user_id] | orders[user_id] |
| orders[order_id] | order_items[order_id] |
| products[product_id] | order_items[product_id] |
| orders[order_id] | delivery_logs[order_id] (one-to-one) |
| Calendar[Date] | orders[order_date] |

Create the Calendar table (Modeling → New table):
```DAX
Calendar = CALENDAR(DATE(2024,1,1), DATE(2025,12,31))
```

## 3. Measures
Copy from `measures.dax`.

## 4. Report page
| Visual | Fields |
|---|---|
| 4 KPI cards | Total Orders, Avg Delivery Time, Avg Order Value, Delay % |
| Line chart: city-wise demand trend | X: Calendar[Date] (month) · Y: Total Orders · Legend: orders[city] |
| Bar: revenue by category | Y: products[department] · X: Revenue |
| Matrix heatmap: peak hours | Rows: orders[order_dow] · Columns: orders[order_hour_of_day] · Values: Total Orders (conditional formatting) |
| Bar or map: high-delay zones | Axis: delivery_logs[zone] · Values: Delay % (colour rule: red above overall) |
| Slicers | orders[city], products[department], Calendar[Date] |

`order_dow` uses 0 = Saturday (assumption, see `src/config.py`). Add a sort-by column or a label table for readable weekday names.

## 5. Screenshot
Export the page as PNG into `dashboard/screenshots/` and reference it in the main README.

## Shortcut
`data/analysis/*.csv` already holds the SQL results (e.g. `zone_delay.csv`, `monthly_orders_by_city.csv`) if you want a lighter report with no model.
