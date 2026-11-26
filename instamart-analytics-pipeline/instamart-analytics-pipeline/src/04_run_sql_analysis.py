"""STAGE 4 - ANALYZE: run every query in sql/queries.sql and save the results.

Output: data/analysis/<query_name>.csv   (also usable as Power BI sources)
        reports/key_findings.md           (headline numbers for the README / resume)
"""
import re
import sqlite3
import pandas as pd
from config import ANALYSIS_DIR, DB_PATH, SQL_DIR, REPORTS_DIR

if not DB_PATH.exists():
    raise SystemExit("data/instamart.db not found - run src/03_load_sql.py first")

text = (SQL_DIR / "queries.sql").read_text(encoding="utf-8")
blocks = re.split(r"^-- name:\s*(\w+)\s*$", text, flags=re.MULTILINE)[1:]
queries = dict(zip(blocks[0::2], (b.strip() for b in blocks[1::2])))

ANALYSIS_DIR.mkdir(parents=True, exist_ok=True)
conn = sqlite3.connect(DB_PATH)
res = {}
for name, sql in queries.items():
    res[name] = pd.read_sql_query(sql, conn)
    res[name].to_csv(ANALYSIS_DIR / f"{name}.csv", index=False)
    print(f"{name:<26}{len(res[name]):>6} rows  -> data/analysis/{name}.csv")
conn.close()

# ---- headline findings (numbers come from the data, nothing hard-coded) ----
k = res["kpi_summary"].iloc[0]
cat = res["category_sales"]
top2 = cat.head(2)
hours = res["orders_by_hour"].head(3)
zones = res["high_delay_zones"]
overall = k["delay_pct"]
city = res["city_summary"]
slow = zones[zones["delay_pct"] >= overall + 10]
dh = res["delay_by_hour"]
worst_hr = dh.loc[dh["delay_pct"].idxmax()]
months = res["monthly_orders_by_city"].groupby("order_month")["orders"].sum()

md = f"""# Key findings (auto-generated from the SQL results)

| KPI | Value |
|---|---|
| Orders | {int(k.total_orders):,} |
| Customers | {int(k.total_customers):,} |
| Revenue | INR {int(k.total_revenue):,} |
| Average order value | INR {k.avg_order_value:,.0f} |
| Average delivery time | {k.avg_delivery_min:.1f} min |
| Delay % | {overall:.1f}% |

## 1. Category performance
- **{top2.iloc[0].category}** and **{top2.iloc[1].category}** generate **{top2.revenue_share_pct.sum():.1f}%** of revenue.
- Top 5 categories: {', '.join(cat.head(5).category)}.
- Lowest reorder rate: {cat.loc[cat.reorder_rate_pct.idxmin(), 'category']} ({cat.reorder_rate_pct.min():.1f}%).

## 2. Peak hours
- Busiest hours: {', '.join(f'{int(h)}:00' for h in hours.hour)} ({hours.pct_of_orders.sum():.1f}% of orders combined).
- Highest delay rate by hour: {int(worst_hr.hour)}:00 ({worst_hr.delay_pct:.1f}% delayed).

## 3. Delivery delays
- Overall delay rate is {overall:.1f}%; **{len(zones)} zones** are above it.
- **{len(slow)} zones** are 10+ points worse than average: {', '.join(f'{r.zone} ({r.city}, {r.delay_pct:.0f}%)' for r in slow.itertuples())}.

## 4. Cities
- Largest city by orders: **{city.iloc[0].city}** ({city.iloc[0].orders:,} orders, AOV INR {city.iloc[0].avg_order_value:,.0f}).
- Highest average order value: {city.loc[city.avg_order_value.idxmax(), 'city']}.
- Monthly orders grew from {int(months.iloc[0]):,} ({months.index[0]}) to {int(months.iloc[-1]):,} ({months.index[-1]}).
"""
REPORTS_DIR.mkdir(parents=True, exist_ok=True)
(REPORTS_DIR / "key_findings.md").write_text(md, encoding="utf-8")
print("\nsaved reports/key_findings.md")
