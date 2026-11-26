"""STAGE 5 - VISUALIZE: turn the SQL results into charts for the README.

Input : data/analysis/*.csv
Output: reports/figures/*.png
(The interactive version of these visuals is the Power BI dashboard in dashboard/.)
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from config import ANALYSIS_DIR, FIGURES_DIR

BLUE, ORANGE, GREY = "#3d5a80", "#e07a5f", "#9a9a9a"
plt.rcParams.update({"axes.grid": True, "grid.color": "#e5e5e5", "axes.axisbelow": True,
                     "axes.titleweight": "bold", "axes.titlesize": 13, "figure.dpi": 110})
FIGURES_DIR.mkdir(parents=True, exist_ok=True)


def read(name):
    p = ANALYSIS_DIR / f"{name}.csv"
    if not p.exists():
        raise SystemExit(f"{p} not found - run src/04_run_sql_analysis.py first")
    return pd.read_csv(p)


def save(fig, name):
    fig.tight_layout()
    fig.savefig(FIGURES_DIR / f"{name}.png", bbox_inches="tight")
    plt.close(fig)
    print(f"saved reports/figures/{name}.png")


# 1. Orders by hour -------------------------------------------------------
h = read("orders_by_hour").sort_values("hour")
top3 = set(h.nlargest(3, "orders")["hour"])
fig, ax = plt.subplots(figsize=(11, 4.5))
ax.bar(h["hour"], h["orders"], color=[ORANGE if x in top3 else BLUE for x in h["hour"]])
ax.set(title="Peak ordering hours (top 3 highlighted)", xlabel="Hour of day",
       ylabel="Orders", xticks=range(24))
save(fig, "01_orders_by_hour")

# 2. Weekday x hour heatmap ----------------------------------------------
w = read("orders_by_weekday_hour")
order = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
heat = w.pivot(index="weekday", columns="hour", values="orders").reindex(order).fillna(0)
fig, ax = plt.subplots(figsize=(12, 4.2))
im = ax.imshow(heat / 1000, cmap="YlOrRd", aspect="auto")
ax.set_xticks(range(heat.shape[1]), heat.columns)
ax.set_yticks(range(heat.shape[0]), heat.index)
ax.grid(False)
fig.colorbar(im, ax=ax, label="Orders (thousands)")
ax.set(title="When orders happen: weekday x hour", xlabel="Hour of day")
save(fig, "02_weekday_hour_heatmap")

# 3. Category revenue -----------------------------------------------------
c = read("category_sales").sort_values("revenue")
fig, ax = plt.subplots(figsize=(9, 7))
bars = ax.barh(c["category"], c["revenue"] / 1e6, color=BLUE)
for b, p in zip(bars, c["revenue_share_pct"]):
    ax.text(b.get_width(), b.get_y() + b.get_height() / 2, f"  {p:.1f}%", va="center", fontsize=9)
ax.set(title="Revenue by category (INR millions, % share)", xlabel="Revenue (INR M)")
ax.set_xlim(0, c["revenue"].max() / 1e6 * 1.15)
save(fig, "03_category_revenue")

# 4. City demand trend ----------------------------------------------------
m = read("monthly_orders_by_city").pivot(index="order_month", columns="city", values="orders").fillna(0)
fig, ax = plt.subplots(figsize=(11, 4.8))
for city in m.sum().sort_values(ascending=False).index:
    ax.plot(m.index, m[city], marker="o", markersize=3, label=city)
ax.set(title="Monthly orders by city", xlabel="Month", ylabel="Orders")
ax.set_xticks(range(0, len(m), 2), m.index[::2], rotation=45)
ax.legend(ncol=4, fontsize=9)
save(fig, "04_city_demand_trend")

# 5. Delay % by zone ------------------------------------------------------
z = read("zone_delay").sort_values("delay_pct")
overall = read("kpi_summary").iloc[0]["delay_pct"]
fig, ax = plt.subplots(figsize=(9, 8))
ax.barh(z["zone"] + " (" + z["city"] + ")", z["delay_pct"],
        color=[ORANGE if s == "HIGH DELAY" else BLUE for s in z["status"]])
ax.axvline(overall, color="black", ls="--", lw=1)
ax.text(overall, -0.9, f" avg {overall:.1f}%", fontsize=9, va="top")
ax.set(title="Delivery delay % by zone (orange = above average)", xlabel="% of orders delayed")
save(fig, "05_delay_by_zone")

# 6. Delay % by hour ------------------------------------------------------
d = read("delay_by_hour")
fig, ax1 = plt.subplots(figsize=(11, 4.5))
ax1.bar(d["hour"], d["orders"], color=GREY, alpha=0.5, label="Orders")
ax1.set(xlabel="Hour of day", ylabel="Orders", xticks=range(24), title="Order volume vs delay % by hour")
ax2 = ax1.twinx()
ax2.plot(d["hour"], d["delay_pct"], color=ORANGE, marker="o", label="Delay %")
ax2.set_ylabel("Delay %")
ax2.grid(False)
save(fig, "06_delay_by_hour")

# 7. City summary: AOV -----------------------------------------------------
cs = read("city_summary").sort_values("avg_order_value")
fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
axes[0].barh(cs["city"], cs["avg_order_value"], color=BLUE)
axes[0].set(title="Average order value (INR)")
axes[1].barh(cs["city"], cs["delay_pct"], color=ORANGE)
axes[1].set(title="Delay % by city")
save(fig, "07_city_aov_and_delay")
