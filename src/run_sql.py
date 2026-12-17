"""Step 2: run every .sql file in sql/ and save each result as a CSV.

The CSVs in reports/sql_outputs/ are what you load into Power BI.
Run:  python src/run_sql.py
"""
import sqlite3

import pandas as pd

import config


def main():
    if not config.DB_PATH.exists():
        raise SystemExit("Database not found. Run  python src/build_db.py  first.")
    config.SQL_OUT_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(config.DB_PATH)
    pd.set_option("display.width", 140)
    pd.set_option("display.max_columns", 20)

    for sql_file in sorted(config.SQL_DIR.glob("*.sql")):
        result = pd.read_sql_query(sql_file.read_text(encoding="utf-8"), conn)
        out_path = config.SQL_OUT_DIR / f"{sql_file.stem}.csv"
        result.to_csv(out_path, index=False)
        print(f"\n--- {sql_file.name}  ({len(result)} rows) -> {out_path.relative_to(config.ROOT)}")
        print(result.head(8).to_string(index=False))
    conn.close()


if __name__ == "__main__":
    main()
