"""STAGE 3 - LOAD: create the SQLite database and load data/clean/*.csv into it.

Output: data/instamart.db (not committed - rebuilt by this script).
Swap sqlite3 for a MySQL/PostgreSQL connection (SQLAlchemy) if you prefer;
sql/schema.sql uses standard types.
"""
import sqlite3
import pandas as pd
from config import CLEAN_DIR, DB_PATH, SQL_DIR

TABLES = ["customers", "products", "orders", "order_items", "delivery_logs"]  # parents first

for t in TABLES:
    if not (CLEAN_DIR / f"{t}.csv").exists():
        raise SystemExit(f"data/clean/{t}.csv not found - run src/02_clean_data.py first")

if DB_PATH.exists():
    DB_PATH.unlink()

conn = sqlite3.connect(DB_PATH)
conn.executescript((SQL_DIR / "schema.sql").read_text(encoding="utf-8"))

for t in TABLES:
    df = pd.read_csv(CLEAN_DIR / f"{t}.csv")
    df.to_sql(t, conn, if_exists="append", index=False, chunksize=50_000)
    print(f"loaded {t:<14}{len(df):>10,} rows")

conn.execute("PRAGMA foreign_keys = ON")
bad = conn.execute("PRAGMA foreign_key_check").fetchall()
assert not bad, f"foreign key violations: {bad[:5]}"
print("foreign_key_check: OK")
conn.commit()
conn.close()
print(f"database -> {DB_PATH}")
