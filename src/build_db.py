"""Step 1: load the Kaggle CSV files into a SQLite database (data/olist.db).

Run:  python src/build_db.py
"""
import sqlite3

import pandas as pd

import config

INDEXES = [
    ("orders", "order_id"), ("orders", "customer_id"),
    ("order_items", "order_id"), ("order_items", "product_id"), ("order_items", "seller_id"),
    ("customers", "customer_id"), ("products", "product_id"), ("sellers", "seller_id"),
    ("order_reviews", "order_id"), ("geolocation", "geolocation_zip_code_prefix"),
]


def main():
    missing = [t for t in config.REQUIRED_TABLES if not (config.DATA_DIR / config.CSV_FILES[t]).exists()]
    if missing:
        names = ", ".join(config.CSV_FILES[t] for t in missing)
        raise SystemExit(
            f"\nCSV files not found in {config.DATA_DIR}:\n  {names}\n\n"
            "Download the 'Brazilian E-Commerce Public Dataset by Olist' from Kaggle, unzip it, "
            "and copy all the CSV files into the data/ folder."
        )

    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(config.DB_PATH)
    for table, file_name in config.CSV_FILES.items():
        path = config.DATA_DIR / file_name
        if not path.exists():
            print(f"  [skip] {file_name} (not found)")
            continue
        df = pd.read_csv(path)
        df.to_sql(table, conn, if_exists="replace", index=False)
        print(f"  loaded {table:<22} {len(df):>9,} rows x {df.shape[1]} cols")

    existing = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    for table, col in INDEXES:
        if table in existing:
            conn.execute(f"CREATE INDEX IF NOT EXISTS idx_{table}_{col} ON {table}({col})")
    conn.commit()
    conn.close()
    print(f"\nDatabase ready: {config.DB_PATH}")


if __name__ == "__main__":
    main()
