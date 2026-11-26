"""STAGE 2 - CLEAN: turn raw Instacart files into analysis-ready tables.

Part A  Clean the REAL data (types, duplicates, keys, sampling).
Part B  Add SIMULATED quick-commerce fields that Instacart does not contain:
        city, zone, price, quantity, order timestamps, delivery logs.
        (Seeded, so results are reproducible.)

Input : data/raw/*.csv
Output: data/clean/{customers,products,orders,order_items,delivery_logs}.csv
        data/sample/*.csv          (small previews to commit to GitHub)
        reports/cleaning_log.csv   (rows before/after each step)
"""
import numpy as np
import pandas as pd

from config import (RAW_DIR, CLEAN_DIR, SAMPLE_DIR, REPORTS_DIR, SEED, SAMPLE_USERS,
                    USER_START_RANGE, OBSERVATION_END, PREVIEW_ROWS)

rng = np.random.default_rng(SEED)
log_rows = []


def log(step, before, after, note=""):
    log_rows.append({"step": step, "rows_before": before, "rows_after": after, "note": note})
    print(f"{step:<48}{before:>12,} -> {after:>12,}  {note}")


# =====================================================================
# PART A - CLEAN THE REAL DATA
# =====================================================================
def clean_orders():
    orders = pd.read_csv(RAW_DIR / "orders.csv", dtype={
        "order_id": "int32", "user_id": "int32", "eval_set": "category",
        "order_number": "int16", "order_dow": "int8", "order_hour_of_day": "int8",
        "days_since_prior_order": "float32"})

    n = len(orders)
    orders = orders.dropna(subset=["order_id", "user_id"])
    log("orders: drop null order_id / user_id", n, len(orders))

    n = len(orders)
    orders = orders.drop_duplicates("order_id")
    log("orders: drop duplicate order_id", n, len(orders))

    n = len(orders)
    valid = (orders["order_dow"].between(0, 6)
             & orders["order_hour_of_day"].between(0, 23)
             & (orders["order_number"] >= 1))
    orders = orders[valid]
    log("orders: drop out-of-range dow/hour/number", n, len(orders))

    # Only 'prior' orders have rows in order_products__prior.csv
    n = len(orders)
    orders = orders[orders["eval_set"] == "prior"].drop(columns="eval_set")
    log("orders: keep eval_set == 'prior'", n, len(orders), "train/test have no items here")

    # days_since_prior_order must be empty ONLY on a user's first order
    first = orders["order_number"] == 1
    assert orders["days_since_prior_order"].isna().equals(first), "unexpected nulls"
    orders["is_first_order"] = first.astype("int8")
    return orders.reset_index(drop=True)


def sample_users(orders):
    users = orders["user_id"].unique()
    if SAMPLE_USERS is None or len(users) <= SAMPLE_USERS:
        return orders
    keep = rng.choice(users, size=SAMPLE_USERS, replace=False)
    n = len(orders)
    orders = orders[orders["user_id"].isin(keep)].reset_index(drop=True)
    log(f"orders: sample {SAMPLE_USERS:,} users", n, len(orders), "whole user histories kept")
    return orders


def clean_products():
    products = pd.read_csv(RAW_DIR / "products.csv")
    aisles = pd.read_csv(RAW_DIR / "aisles.csv")
    departments = pd.read_csv(RAW_DIR / "departments.csv")

    n = len(products)
    products["product_name"] = products["product_name"].str.strip()
    products = products[products["product_name"].ne("") & products["product_name"].notna()]
    products = products.drop_duplicates("product_id")
    log("products: strip names, drop blank/duplicate id", n, len(products))

    n = len(products)
    products = (products.merge(aisles, on="aisle_id", how="left")
                        .merge(departments, on="department_id", how="left"))
    products[["aisle", "department"]] = products[["aisle", "department"]].fillna("unknown")
    log("products: attach aisle & department names", n, len(products))

    # 'missing' and 'other' are placeholders in the source, flag instead of deleting
    products["is_placeholder_dept"] = products["department"].isin(["missing", "other"]).astype("int8")
    return products


def load_items(order_ids, valid_products):
    """Stream the 32M-row file in chunks, keeping only the sampled orders."""
    path = RAW_DIR / "order_products__prior.csv"
    wanted = pd.Index(order_ids)
    parts, total = [], 0
    for chunk in pd.read_csv(path, chunksize=2_000_000, dtype={
            "order_id": "int32", "product_id": "int32",
            "add_to_cart_order": "int16", "reordered": "int8"}):
        total += len(chunk)
        parts.append(chunk[chunk["order_id"].isin(wanted)])
    items = pd.concat(parts, ignore_index=True)
    log("order_items: filter to sampled orders", total, len(items))

    n = len(items)
    items = items.drop_duplicates(["order_id", "product_id"])
    log("order_items: drop duplicate (order, product)", n, len(items))

    n = len(items)
    items = items[items["product_id"].isin(valid_products)]
    log("order_items: drop product_id not in products", n, len(items))
    return items.reset_index(drop=True)


# =====================================================================
# PART B - SIMULATED QUICK-COMMERCE FIELDS
# =====================================================================
# city -> share of customers
CITY_WEIGHTS = {"Hyderabad": 0.24, "Bengaluru": 0.26, "Mumbai": 0.16,
                "Delhi": 0.14, "Chennai": 0.08, "Pune": 0.07, "Kolkata": 0.05}

# city -> {zone: (share of city's customers, extra delivery minutes)}
# Big extra minutes = deliberately slow zones (far from dark stores / congested)
CITY_ZONES = {
    "Hyderabad": {"Gachibowli": (.26, 0), "Madhapur": (.26, 0), "Kukatpally": (.20, 2),
                  "Secunderabad": (.15, 3), "Uppal": (.13, 9)},
    "Bengaluru": {"Koramangala": (.26, 0), "Indiranagar": (.22, 0), "HSR Layout": (.20, 1),
                  "Whitefield": (.18, 10), "Electronic City": (.14, 8)},
    "Mumbai":    {"Bandra": (.28, 1), "Andheri": (.30, 2), "Powai": (.22, 1), "Thane": (.20, 8)},
    "Delhi":     {"Saket": (.28, 0), "Rohini": (.26, 2), "Dwarka": (.24, 8), "Noida Border": (.22, 6)},
    "Chennai":   {"Adyar": (.38, 0), "T Nagar": (.34, 1), "Velachery": (.28, 4)},
    "Pune":      {"Kothrud": (.38, 0), "Viman Nagar": (.34, 1), "Hinjewadi": (.28, 10)},
    "Kolkata":   {"Salt Lake": (.40, 0), "Park Street": (.32, 1), "Howrah": (.28, 9)},
}
ZONE_EXTRA = {z: extra for zones in CITY_ZONES.values() for z, (_, extra) in zones.items()}

# department -> (min, max) price in INR; skewed towards the low end
DEPT_PRICE = {
    "produce": (20, 120), "dairy eggs": (25, 180), "snacks": (10, 150),
    "beverages": (20, 250), "frozen": (60, 350), "pantry": (40, 400),
    "bakery": (30, 200), "canned goods": (50, 300), "deli": (80, 450),
    "dry goods pasta": (40, 250), "household": (50, 600), "breakfast": (60, 350),
    "meat seafood": (150, 700), "personal care": (60, 700), "babies": (100, 900),
    "international": (80, 500), "alcohol": (150, 2000), "pets": (100, 1200),
    "bulk": (100, 800),
}
DEFAULT_PRICE = (30, 300)


def make_customers(orders):
    users = np.sort(orders["user_id"].unique())
    cities = rng.choice(list(CITY_WEIGHTS), size=len(users), p=list(CITY_WEIGHTS.values()))
    zones = np.empty(len(users), dtype=object)
    for city, zdict in CITY_ZONES.items():
        idx = np.where(cities == city)[0]
        w = np.array([v[0] for v in zdict.values()])
        zones[idx] = rng.choice(list(zdict), size=len(idx), p=w / w.sum())
    start0 = pd.Timestamp(USER_START_RANGE[0])
    span = (pd.Timestamp(USER_START_RANGE[1]) - start0).days
    start = start0 + pd.to_timedelta(rng.integers(0, span + 1, size=len(users)), unit="D")
    return pd.DataFrame({"user_id": users, "city": cities, "zone": zones, "signup_date": start})


def add_prices(products):
    lo = products["department"].map(lambda d: DEPT_PRICE.get(d, DEFAULT_PRICE)[0]).to_numpy()
    hi = products["department"].map(lambda d: DEPT_PRICE.get(d, DEFAULT_PRICE)[1]).to_numpy()
    products["price"] = np.maximum(1, np.round(lo + (hi - lo) * rng.beta(1.5, 3.0, len(products)))).astype(int)
    return products


def add_dates(orders, customers):
    """order date = first order + cumulative days_since_prior_order, then nudged (+/-3 days)
    so the weekday matches order_dow (0 = Saturday). Hour comes from order_hour_of_day."""
    orders = orders.sort_values(["user_id", "order_number"]).reset_index(drop=True)
    orders = orders.merge(customers[["user_id", "city", "zone", "signup_date"]], on="user_id", how="left")
    gap = orders["days_since_prior_order"].fillna(0).astype("float64")
    base = orders["signup_date"] + pd.to_timedelta(gap.groupby(orders["user_id"]).cumsum(), unit="D")
    target_wd = (orders["order_dow"].astype(int) + 5) % 7          # python weekday: Mon=0 ... Sat=5
    shift = ((target_wd - base.dt.weekday + 3) % 7) - 3
    day = (base + pd.to_timedelta(shift, unit="D")).dt.normalize()
    # the +/-3 day nudge must not push anything before the simulated start of operations
    start0 = pd.Timestamp(USER_START_RANGE[0])
    day = day.where(day >= start0, day + pd.Timedelta(days=7))
    n = len(orders)
    orders["order_datetime"] = (day
                                + pd.to_timedelta(orders["order_hour_of_day"].astype(int), unit="h")
                                + pd.to_timedelta(rng.integers(0, 60, n), unit="m")
                                + pd.to_timedelta(rng.integers(0, 60, n), unit="s"))
    before = len(orders)
    orders = orders[orders["order_datetime"] < pd.Timestamp(OBSERVATION_END) + pd.Timedelta(days=1)]
    log("orders: cut off after observation window", before, len(orders), f"<= {OBSERVATION_END}")
    return orders.drop(columns="signup_date").reset_index(drop=True)


def make_delivery_logs(orders):
    n = len(orders)
    busy_hours = orders["order_hour_of_day"].value_counts().nlargest(6).index   # driven by real demand
    prep = rng.uniform(2, 5, n)                                  # packing time at the dark store
    travel = rng.gamma(shape=6.0, scale=2.0, size=n)             # ride time, mean ~12 min
    zone_extra = orders["zone"].map(ZONE_EXTRA).to_numpy()
    busy_extra = orders["order_hour_of_day"].isin(busy_hours).to_numpy() * 3.0
    basket_extra = 0.10 * orders["basket_size"].to_numpy()
    delivery = np.clip(prep + travel + zone_extra + busy_extra + basket_extra, 6, 90).round(1)
    promised = rng.choice([20, 25, 30], size=n, p=[0.30, 0.40, 0.30])
    t0 = orders["order_datetime"]
    return pd.DataFrame({
        "order_id": orders["order_id"].to_numpy(),
        "city": orders["city"].to_numpy(),
        "zone": orders["zone"].to_numpy(),
        "promised_minutes": promised.astype("int16"),
        "dispatch_time": (t0 + pd.to_timedelta(prep, unit="m")).dt.strftime("%Y-%m-%d %H:%M:%S").to_numpy(),
        "delivered_time": (t0 + pd.to_timedelta(delivery, unit="m")).dt.strftime("%Y-%m-%d %H:%M:%S").to_numpy(),
        "delivery_time_min": delivery,
        "delay_minutes": np.maximum(0, delivery - promised).round(1),
        "is_delayed": (delivery > promised).astype("int8"),
    })


# =====================================================================
# MAIN
# =====================================================================
def main():
    print(f"{'STEP':<48}{'BEFORE':>12}    {'AFTER':>12}")
    orders = sample_users(clean_orders())
    products = clean_products()
    items = load_items(orders["order_id"], set(products["product_id"]))

    # Every order needs at least one item; every item needs an order
    n = len(orders)
    basket = items.groupby("order_id").size().rename("basket_size").astype("int16")
    orders = orders.merge(basket, on="order_id", how="inner")
    log("orders: drop orders with no items", n, len(orders))

    # ---- simulated fields -------------------------------------------
    customers = make_customers(orders)
    products = add_prices(products)
    orders = add_dates(orders, customers)
    items = items[items["order_id"].isin(orders["order_id"])].reset_index(drop=True)
    items["quantity"] = rng.choice([1, 2, 3], size=len(items), p=[0.82, 0.14, 0.04]).astype("int8")

    line = items.merge(products[["product_id", "price"]], on="product_id")
    totals = (line["quantity"] * line["price"]).groupby(line["order_id"]).sum()
    orders["total_amount"] = orders["order_id"].map(totals).round(2)
    orders["order_date"] = orders["order_datetime"].dt.strftime("%Y-%m-%d")
    orders["order_month"] = orders["order_datetime"].dt.strftime("%Y-%m")

    delivery = make_delivery_logs(orders)
    orders["order_datetime"] = orders["order_datetime"].dt.strftime("%Y-%m-%d %H:%M:%S")

    # customers: signup = first order actually kept
    first_day = orders.groupby("user_id")["order_date"].min()
    customers = customers[customers["user_id"].isin(first_day.index)].copy()
    customers["signup_date"] = customers["user_id"].map(first_day)

    # ---- final integrity checks -------------------------------------
    assert orders["order_id"].is_unique and customers["user_id"].is_unique
    assert orders["user_id"].isin(customers["user_id"]).all(), "orphan orders"
    assert items["order_id"].isin(orders["order_id"]).all(), "orphan items"
    assert items["product_id"].isin(products["product_id"]).all(), "orphan products"
    assert delivery["order_id"].isin(orders["order_id"]).all() and len(delivery) == len(orders)
    assert not orders[["order_datetime", "city", "zone", "total_amount"]].isnull().any().any()
    print("\nForeign-key and null checks: OK")

    order_cols = ["order_id", "user_id", "order_number", "order_dow", "order_hour_of_day",
                  "days_since_prior_order", "is_first_order", "order_datetime", "order_date",
                  "order_month", "city", "zone", "basket_size", "total_amount"]
    tables = {
        "customers": customers[["user_id", "city", "zone", "signup_date"]],
        "products": products[["product_id", "product_name", "aisle_id", "department_id", "aisle",
                              "department", "is_placeholder_dept", "price"]],
        "orders": orders[order_cols],
        "order_items": items[["order_id", "product_id", "add_to_cart_order", "reordered", "quantity"]],
        "delivery_logs": delivery,
    }

    for d in (CLEAN_DIR, SAMPLE_DIR, REPORTS_DIR):
        d.mkdir(parents=True, exist_ok=True)
    print()
    for name, df in tables.items():
        df.to_csv(CLEAN_DIR / f"{name}.csv", index=False)
        df.head(PREVIEW_ROWS).to_csv(SAMPLE_DIR / f"{name}.csv", index=False)
        print(f"saved data/clean/{name}.csv  {df.shape}")
    pd.DataFrame(log_rows).to_csv(REPORTS_DIR / "cleaning_log.csv", index=False)
    print("saved reports/cleaning_log.csv")


if __name__ == "__main__":
    main()
