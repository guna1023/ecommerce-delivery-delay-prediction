"""Step 3: turn the raw tables into ONE row per delivered order, ready for EDA and ML.

Key ideas
- Target  is_late = delivered on a calendar day AFTER the promised delivery date.
- Features use only information known when the order is placed (no data leakage):
  distance seller<->customer, promised delivery days, price, freight, weight, month...
- Review score and real delivery days are kept as extra columns for analysis only.

Run:  python src/features.py
"""
import json

import numpy as np
import pandas as pd

import config
from utils import haversine_km


def _read(name):
    path = config.DATA_DIR / config.CSV_FILES[name]
    if not path.exists():
        raise SystemExit(f"Missing {path.name} in {config.DATA_DIR}")
    return pd.read_csv(path)


def build_dataset(save=True):
    # ------------------------------------------------------------- orders
    orders = _read("orders")
    date_cols = ["order_purchase_timestamp", "order_delivered_customer_date", "order_estimated_delivery_date"]
    for col in date_cols:
        orders[col] = pd.to_datetime(orders[col], errors="coerce")
    orders = orders[(orders["order_status"] == "delivered") & orders["order_delivered_customer_date"].notna()].copy()
    orders = orders[orders["order_estimated_delivery_date"].notna()]

    customers = _read("customers")
    sellers = _read("sellers")
    products = _read("products")
    items = _read("order_items")

    # ------------------------------------------- zip prefix -> coordinates
    geo = _read("geolocation")
    geo = geo[geo["geolocation_lat"].between(-34, 6) & geo["geolocation_lng"].between(-74, -34)]  # inside Brazil
    zip_xy = (
        geo.groupby("geolocation_zip_code_prefix")[["geolocation_lat", "geolocation_lng"]]
        .median()
        .rename(columns={"geolocation_lat": "lat", "geolocation_lng": "lng"})
    )

    # ------------------------------------------------------------- items
    items["shipping_limit_date"] = pd.to_datetime(items["shipping_limit_date"], errors="coerce")
    products["volume_cm3"] = products["product_length_cm"] * products["product_height_cm"] * products["product_width_cm"]
    items = items.merge(
        products[["product_id", "product_category_name", "product_weight_g", "volume_cm3"]], on="product_id", how="left"
    )
    if (config.DATA_DIR / config.CSV_FILES["category_translation"]).exists():
        tr = _read("category_translation")
        items = items.merge(tr, on="product_category_name", how="left")
        items["product_category"] = items["product_category_name_english"].fillna(items["product_category_name"])
    else:
        items["product_category"] = items["product_category_name"]
    items["product_category"] = items["product_category"].fillna("unknown")
    items["product_weight_g"] = items["product_weight_g"].fillna(items["product_weight_g"].median())
    items["volume_cm3"] = items["volume_cm3"].fillna(items["volume_cm3"].median())

    items = items.merge(sellers[["seller_id", "seller_zip_code_prefix", "seller_state"]], on="seller_id", how="left")
    items = items.merge(orders[["order_id", "customer_id", "order_purchase_timestamp"]], on="order_id", how="inner")
    items = items.merge(
        customers[["customer_id", "customer_zip_code_prefix", "customer_state"]], on="customer_id", how="left"
    )
    items = items.merge(zip_xy.add_prefix("cust_"), left_on="customer_zip_code_prefix", right_index=True, how="left")
    items = items.merge(zip_xy.add_prefix("sell_"), left_on="seller_zip_code_prefix", right_index=True, how="left")
    items["distance_km"] = haversine_km(items["cust_lat"], items["cust_lng"], items["sell_lat"], items["sell_lng"])
    items["handling_days"] = (items["shipping_limit_date"] - items["order_purchase_timestamp"]).dt.total_seconds() / 86400

    # ---------------------------- state centres (used by the Streamlit app)
    pts = pd.concat(
        [
            items[["customer_state", "cust_lat", "cust_lng"]].set_axis(["state", "lat", "lng"], axis=1),
            items[["seller_state", "sell_lat", "sell_lng"]].set_axis(["state", "lat", "lng"], axis=1),
        ]
    ).dropna()
    centres = pts.groupby("state")[["lat", "lng"]].median().round(4)
    state_centres = {s: [float(r.lat), float(r.lng)] for s, r in centres.iterrows()}

    # ------------------------------------------------- one row per order
    items = items.sort_values(["order_id", "price"], ascending=[True, False])
    main = items.groupby("order_id")[["product_category", "customer_state", "seller_state"]].first()
    agg = items.groupby("order_id").agg(
        n_items=("order_item_id", "count"),
        n_sellers=("seller_id", "nunique"),
        total_price=("price", "sum"),
        total_freight=("freight_value", "sum"),
        total_weight_g=("product_weight_g", "sum"),
        total_volume_cm3=("volume_cm3", "sum"),
        distance_km=("distance_km", "max"),  # the slowest shipment decides when the order is complete
        handling_days=("handling_days", "max"),
    )
    df = orders[["order_id", *date_cols]].merge(agg, left_on="order_id", right_index=True)
    df = df.merge(main, left_on="order_id", right_index=True)

    # ------------------------------------------------ target + features
    purchase = df["order_purchase_timestamp"]
    df["delivery_days"] = (df["order_delivered_customer_date"] - purchase).dt.total_seconds() / 86400
    df["estimated_delivery_days"] = (df["order_estimated_delivery_date"] - purchase).dt.total_seconds() / 86400
    df[config.TARGET] = (
        df["order_delivered_customer_date"].dt.normalize() > df["order_estimated_delivery_date"].dt.normalize()
    ).astype(int)

    df["freight_ratio"] = df["total_freight"] / df["total_price"].clip(lower=1)
    df["same_state"] = (df["customer_state"] == df["seller_state"]).astype(int)
    df["purchase_month"] = purchase.dt.month
    df["purchase_dow"] = purchase.dt.dayofweek
    df["purchase_hour"] = purchase.dt.hour
    df["purchase_ts"] = purchase
    df["purchase_date"] = purchase.dt.date
    df["year_month"] = purchase.dt.strftime("%Y-%m")

    # --------------------------------------------------- basic cleaning
    df = df[(df["delivery_days"] > 0) & df["customer_state"].notna() & df["seller_state"].notna()]

    # review score = for analysis / dashboard only, never a feature
    rev_path = config.DATA_DIR / config.CSV_FILES["order_reviews"]
    if rev_path.exists():
        rev = pd.read_csv(rev_path).groupby("order_id")["review_score"].mean().rename("review_score")
        df = df.merge(rev, left_on="order_id", right_index=True, how="left")
    else:
        df["review_score"] = np.nan

    assert not set(config.FORBIDDEN_FEATURES) & set(config.FEATURES), "Leakage: a forbidden column is in FEATURES"
    df = df.reset_index(drop=True)

    if save:
        config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
        df.to_csv(config.DATASET_PATH, index=False)
        config.MODEL_DIR.mkdir(parents=True, exist_ok=True)
        (config.MODEL_DIR / "state_centres.json").write_text(json.dumps(state_centres, indent=1))
    return df


def load_dataset():
    """Read the saved model dataset (build it first with build_dataset())."""
    if not config.DATASET_PATH.exists():
        raise SystemExit("Dataset not found. Run  python src/features.py  first.")
    return pd.read_csv(config.DATASET_PATH, parse_dates=["purchase_ts"])


def main():
    df = build_dataset()
    print(f"  rows (delivered orders): {len(df):,}")
    print(f"  late orders: {df[config.TARGET].sum():,}  ({100 * df[config.TARGET].mean():.2f}%)")
    print(f"  missing distance: {df['distance_km'].isna().mean() * 100:.1f}% of orders")
    print(f"  saved -> {config.DATASET_PATH}")
    print(df[config.FEATURES].describe().T[["mean", "min", "max"]].round(2).to_string())


if __name__ == "__main__":
    main()
