"""Central settings: folder paths, file names, feature lists, chart colours.

Every other script imports from here, so if you rename a folder or add a
feature you change it in ONE place.
"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Raw Kaggle CSVs live here. Override with the OLIST_DATA_DIR environment
# variable (used to test the pipeline on fake data without touching real data).
DATA_DIR = Path(os.environ.get("OLIST_DATA_DIR", ROOT / "data"))
DB_PATH = DATA_DIR / "olist.db"
PROCESSED_DIR = DATA_DIR / "processed"
DATASET_PATH = PROCESSED_DIR / "model_dataset.csv"

SQL_DIR = ROOT / "sql"
MODEL_DIR = ROOT / "models"
REPORT_DIR = ROOT / "reports"
FIG_DIR = REPORT_DIR / "figures"
SQL_OUT_DIR = REPORT_DIR / "sql_outputs"
POWERBI_DIR = REPORT_DIR / "powerbi"

# table name in SQLite -> CSV file name from Kaggle
CSV_FILES = {
    "orders": "olist_orders_dataset.csv",
    "customers": "olist_customers_dataset.csv",
    "order_items": "olist_order_items_dataset.csv",
    "products": "olist_products_dataset.csv",
    "sellers": "olist_sellers_dataset.csv",
    "geolocation": "olist_geolocation_dataset.csv",
    "order_reviews": "olist_order_reviews_dataset.csv",
    "order_payments": "olist_order_payments_dataset.csv",
    "category_translation": "product_category_name_translation.csv",
}
REQUIRED_TABLES = ["orders", "customers", "order_items", "products", "sellers", "geolocation"]

# ---------------------------------------------------------------- modelling
TARGET = "is_late"  # 1 = delivered AFTER the promised (estimated) delivery date
RANDOM_STATE = 42

# Only information that is known at the moment the customer places the order.
NUMERIC_FEATURES = [
    "n_items",
    "n_sellers",
    "total_price",
    "total_freight",
    "freight_ratio",
    "total_weight_g",
    "total_volume_cm3",
    "distance_km",
    "handling_days",
    "estimated_delivery_days",
    "purchase_month",
    "purchase_dow",
    "purchase_hour",
    "same_state",
]
CATEGORICAL_FEATURES = ["customer_state", "seller_state", "product_category"]
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES

# Columns that are only known AFTER delivery. Using them would be data leakage.
FORBIDDEN_FEATURES = [
    "order_delivered_customer_date",
    "order_delivered_carrier_date",
    "delivery_days",
    "review_score",
    "late_days",
]

# ------------------------------------------------------------ chart colours
BLUE = "#257de0"
ORANGE = "#f47230"
AQUA = "#00b894"
INK = "#191919"
INK_2 = "#666666"
GRID = "#e7e7e7"
BASELINE = "#c2c2c2"
