"""Run the whole pipeline: raw -> clean -> SQL -> analysis -> charts.

    python run_pipeline.py            # all stages
    python run_pipeline.py 2 3 4 5    # only the stages you list (skip profiling)
"""
import subprocess
import sys
from pathlib import Path

STAGES = {
    1: "src/01_profile_raw.py",
    2: "src/02_clean_data.py",
    3: "src/03_load_sql.py",
    4: "src/04_run_sql_analysis.py",
    5: "src/05_visualize.py",
}
root = Path(__file__).parent
chosen = [int(a) for a in sys.argv[1:]] or list(STAGES)
for n in chosen:
    print(f"\n{'=' * 70}\nSTAGE {n}: {STAGES[n]}\n{'=' * 70}")
    subprocess.run([sys.executable, str(root / STAGES[n])], check=True)
print("\nPipeline finished.")
