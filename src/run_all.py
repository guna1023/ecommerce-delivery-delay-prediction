"""Run the whole pipeline in order: database -> SQL -> features -> EDA -> model.

Run (from the project root):  python src/run_all.py
"""
import build_db
import eda
import features
import run_sql
import train

STEPS = [
    ("1/5  Load CSVs into SQLite", build_db.main),
    ("2/5  Run SQL analysis queries", run_sql.main),
    ("3/5  Build model dataset (features + target)", features.main),
    ("4/5  EDA charts", eda.main),
    ("5/5  Train and evaluate models", train.main),
]

if __name__ == "__main__":
    for title, step in STEPS:
        print(f"\n{'=' * 70}\n{title}\n{'=' * 70}")
        step()
    print("\nAll done. Next: streamlit run app/streamlit_app.py")
