"""STAGE 1 - RAW: profile the untouched Instacart files.

Reads data/raw/*.csv (read-only) and writes reports/raw_data_profile.txt
with shapes, nulls, duplicates and broken-key checks. Nothing is modified.
"""
import pandas as pd
from config import RAW_DIR, REPORTS_DIR

REQUIRED = ["orders.csv", "order_products__prior.csv", "products.csv",
            "aisles.csv", "departments.csv"]

lines = []


def say(text=""):
    print(text)
    lines.append(str(text))


missing = [f for f in REQUIRED if not (RAW_DIR / f).exists()]
if missing:
    raise SystemExit(f"Missing raw files in {RAW_DIR}: {missing}\nSee data/raw/README.md")

orders = pd.read_csv(RAW_DIR / "orders.csv")
products = pd.read_csv(RAW_DIR / "products.csv")
aisles = pd.read_csv(RAW_DIR / "aisles.csv")
departments = pd.read_csv(RAW_DIR / "departments.csv")
items = pd.read_csv(
    RAW_DIR / "order_products__prior.csv",
    dtype={"order_id": "int32", "product_id": "int32",
           "add_to_cart_order": "int16", "reordered": "int8"},
)

say("=== RAW DATA PROFILE ===")
for name, df in [("orders", orders), ("order_products__prior", items),
                 ("products", products), ("aisles", aisles), ("departments", departments)]:
    say(f"\n[{name}] shape={df.shape}")
    nulls = df.isnull().sum()
    say("  nulls: " + (", ".join(f"{c}={n:,}" for c, n in nulls.items() if n) or "none"))
    say(f"  fully duplicated rows: {df.duplicated().sum():,}")

say("\n--- orders ---")
say(f"duplicate order_id: {orders['order_id'].duplicated().sum():,}")
say("eval_set counts:\n" + orders["eval_set"].value_counts().to_string())
first = orders["order_number"] == 1
ok = orders["days_since_prior_order"].isna().equals(first)
say(f"days_since_prior_order null only on first orders: {ok}")

say("\n--- order_products__prior ---")
say(f"duplicate (order_id, product_id): {items.duplicated(['order_id', 'product_id']).sum():,}")
say(f"order_ids not in orders:    {(~items['order_id'].isin(orders['order_id'])).sum():,}")
say(f"product_ids not in products: {(~items['product_id'].isin(products['product_id'])).sum():,}")
basket = items.groupby("order_id")["add_to_cart_order"].agg(["max", "count"])
say(f"orders with gaps in cart position: {(basket['max'] != basket['count']).sum():,}")
say("basket size:\n" + basket["count"].describe().round(2).to_string())

say("\n--- products ---")
say(f"duplicate product_id: {products['product_id'].duplicated().sum():,}")
say(f"blank product names:  {(products['product_name'].str.strip() == '').sum():,}")
say(f"unmapped aisle_id:    {(~products['aisle_id'].isin(aisles['aisle_id'])).sum():,}")
say(f"unmapped department_id: {(~products['department_id'].isin(departments['department_id'])).sum():,}")
ph = departments.loc[departments["department"].isin(["missing", "other"]), "department_id"]
say(f"products in placeholder departments (missing/other): {products['department_id'].isin(ph).sum():,}")

REPORTS_DIR.mkdir(parents=True, exist_ok=True)
(REPORTS_DIR / "raw_data_profile.txt").write_text("\n".join(lines), encoding="utf-8")
say(f"\nSaved -> {REPORTS_DIR / 'raw_data_profile.txt'}")
