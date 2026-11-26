"""Central settings for every pipeline stage. Edit here, nowhere else."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Pipeline folders: raw -> clean -> analysis -> figures
RAW_DIR = ROOT / "data" / "raw"
CLEAN_DIR = ROOT / "data" / "clean"
SAMPLE_DIR = ROOT / "data" / "sample"      # small previews, safe to commit
ANALYSIS_DIR = ROOT / "data" / "analysis"  # SQL query results
FIGURES_DIR = ROOT / "reports" / "figures"
REPORTS_DIR = ROOT / "reports"
SQL_DIR = ROOT / "sql"
DB_PATH = ROOT / "data" / "instamart.db"

# Reproducibility
SEED = 42

# The full file has ~206k users / 3.2M prior orders / 32M items.
# Sampling users (not random orders) keeps each user's history intact.
# Set to None to use everything (slow in SQLite / Power BI).
SAMPLE_USERS = 10_000

# Simulated observation window for order dates
# (Instacart only gives day-of-week and hour, not calendar dates)
USER_START_RANGE = ("2024-01-01", "2025-06-30")   # when a user places first order
OBSERVATION_END = "2025-12-31"                    # orders after this are cut off

# Instacart does not document which day is 0. We assume 0 = Saturday.
DOW_LABELS = {0: "Sat", 1: "Sun", 2: "Mon", 3: "Tue", 4: "Wed", 5: "Thu", 6: "Fri"}

PREVIEW_ROWS = 500
