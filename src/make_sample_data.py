"""Create FAKE data that has the same tables and columns as the Olist Kaggle dataset.

Why: lets you check that your setup and every script works BEFORE you download
the real dataset (or if Kaggle is slow).

!! The numbers produced from this data are NOT real. Never put results from
!! fake data in your README, resume or LinkedIn. Run the pipeline again on the
!! real Kaggle files for your real results.

Usage (from the project root):
    python src/make_sample_data.py                # writes to data_sample/
    set OLIST_DATA_DIR=data_sample                # Windows cmd
    $env:OLIST_DATA_DIR="data_sample"             # Windows PowerShell
    export OLIST_DATA_DIR=data_sample             # Mac / Linux
    python src/run_all.py
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

import config
from utils import haversine_km

# Rough state centres (lat, lng) - only used to make believable fake data.
STATES = {
    "SP": (-22.3, -48.6), "RJ": (-22.2, -43.0), "MG": (-18.5, -44.5), "RS": (-29.7, -53.2),
    "PR": (-24.6, -51.6), "SC": (-27.3, -50.5), "BA": (-12.9, -41.7), "DF": (-15.8, -47.9),
    "GO": (-15.9, -49.8), "ES": (-19.6, -40.5), "PE": (-8.4, -37.9), "CE": (-5.2, -39.3),
    "PA": (-3.8, -52.5), "MT": (-12.9, -56.1), "MS": (-20.5, -54.5), "MA": (-5.0, -45.3),
    "AM": (-4.2, -64.6), "PB": (-7.1, -36.8), "RN": (-5.8, -36.6), "AL": (-9.6, -36.6),
    "PI": (-7.7, -42.7), "SE": (-10.6, -37.4), "TO": (-10.2, -48.3), "RO": (-10.9, -62.8),
    "AC": (-9.0, -70.0), "AP": (1.4, -51.8), "RR": (2.1, -61.4),
}
CUSTOMER_WEIGHT = {"SP": 42, "RJ": 13, "MG": 12, "RS": 5.5, "PR": 5, "SC": 3.7, "BA": 3.4,
                   "DF": 2.1, "GO": 2.0, "ES": 2.0, "PE": 1.6, "CE": 1.3}
SELLER_WEIGHT = {"SP": 70, "PR": 7, "MG": 6, "SC": 4, "RJ": 4, "RS": 2.5, "DF": 1, "GO": 1}
STATE_DELAY = {"AL": 2.5, "MA": 2.2, "SE": 1.6, "BA": 1.1, "CE": 1.0, "PI": 1.3, "RJ": 0.7, "PA": 0.8}

CATEGORIES = {
    "cama_mesa_banho": "bed_bath_table", "beleza_saude": "health_beauty",
    "esporte_lazer": "sports_leisure", "informatica_acessorios": "computers_accessories",
    "moveis_decoracao": "furniture_decor", "utilidades_domesticas": "housewares",
    "relogios_presentes": "watches_gifts", "telefonia": "telephony", "automotivo": "auto",
    "brinquedos": "toys", "cool_stuff": "cool_stuff", "perfumaria": "perfumery",
    "bebes": "baby", "eletronicos": "electronics", "papelaria": "stationery",
    "ferramentas_jardim": "garden_tools", "pet_shop": "pet_shop",
    "livros_interesse_geral": "books_general_interest", "eletrodomesticos": "home_appliances",
    "moveis_escritorio": "office_furniture",
}


def _weights(table):
    w = np.array([table.get(s, 0.3) for s in STATES], dtype=float)
    return w / w.sum()


def _ids(rng, n):
    return [f"{int(rng.integers(0, 2**60)):016x}{i:016x}" for i in range(n)]


def _fmt(series):
    return series.dt.strftime("%Y-%m-%d %H:%M:%S")


def main(out_dir="data_sample", n_orders=12000, seed=7):
    rng = np.random.default_rng(seed)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    state_list = list(STATES)

    # ---------------------------------------------------------- geolocation
    geo_rows, zips_by_state, zip_xy = [], {}, {}
    zip_id = 1000
    for code, (lat, lng) in STATES.items():
        zips = []
        for _ in range(40 if code == "SP" else 12):
            zip_id += 1
            zlat, zlng = lat + rng.normal(0, 0.9), lng + rng.normal(0, 0.9)
            zips.append(zip_id)
            zip_xy[zip_id] = (zlat, zlng)
            for _ in range(int(rng.integers(2, 6))):
                geo_rows.append((zip_id, zlat + rng.normal(0, 0.02), zlng + rng.normal(0, 0.02), "city", code))
        zips_by_state[code] = zips
    geolocation = pd.DataFrame(
        geo_rows,
        columns=["geolocation_zip_code_prefix", "geolocation_lat", "geolocation_lng",
                 "geolocation_city", "geolocation_state"],
    )
    # a few wrong coordinates, like in the real file
    bad = geolocation.sample(frac=0.004, random_state=1).index
    geolocation.loc[bad, ["geolocation_lat", "geolocation_lng"]] = [40.0, 10.0]

    # ------------------------------------------------------------- sellers
    n_sellers = 200
    seller_state = rng.choice(state_list, n_sellers, p=_weights(SELLER_WEIGHT))
    sellers = pd.DataFrame({
        "seller_id": _ids(rng, n_sellers),
        "seller_zip_code_prefix": [int(rng.choice(zips_by_state[s])) for s in seller_state],
        "seller_city": "city",
        "seller_state": seller_state,
    })

    # ------------------------------------------------------------ products
    n_products = 1500
    pt_names = list(CATEGORIES)
    products = pd.DataFrame({
        "product_id": _ids(rng, n_products),
        "product_category_name": rng.choice(pt_names, n_products),
        "product_name_lenght": rng.integers(20, 70, n_products),
        "product_description_lenght": rng.integers(100, 2000, n_products),
        "product_photos_qty": rng.integers(1, 8, n_products),
        "product_weight_g": np.clip(rng.lognormal(6.5, 1.0, n_products), 50, 30000).round(),
        "product_length_cm": rng.integers(10, 60, n_products),
        "product_height_cm": rng.integers(5, 40, n_products),
        "product_width_cm": rng.integers(10, 50, n_products),
    })
    products.loc[rng.random(n_products) < 0.015, "product_category_name"] = np.nan
    products.loc[rng.random(n_products) < 0.01, "product_weight_g"] = np.nan
    translation = pd.DataFrame({
        "product_category_name": pt_names,
        "product_category_name_english": [CATEGORIES[p] for p in pt_names],
    })

    # ----------------------------------------------------------- customers
    cust_state = rng.choice(state_list, n_orders, p=_weights(CUSTOMER_WEIGHT))
    customers = pd.DataFrame({
        "customer_id": _ids(rng, n_orders),
        "customer_unique_id": rng.choice(_ids(rng, int(n_orders * 0.97)), n_orders),
        "customer_zip_code_prefix": [int(rng.choice(zips_by_state[s])) for s in cust_state],
        "customer_city": "city",
        "customer_state": cust_state,
    })

    # -------------------------------------------------------------- orders
    start = pd.Timestamp("2017-01-01").value // 10**9
    end = pd.Timestamp("2018-08-20").value // 10**9
    secs = rng.integers(start, end, n_orders)
    black_friday = rng.random(n_orders) < 0.06
    secs[black_friday] = rng.integers(pd.Timestamp("2017-11-15").value // 10**9,
                                      pd.Timestamp("2017-11-30").value // 10**9, black_friday.sum())
    purchase = pd.to_datetime(secs, unit="s")
    order_id = _ids(rng, n_orders)

    # ---------------------------------------------------------- order items
    n_items = rng.choice([1, 2, 3], n_orders, p=[0.88, 0.09, 0.03])
    idx = np.repeat(np.arange(n_orders), n_items)
    item_no = np.concatenate([np.arange(1, k + 1) for k in n_items])
    prod_idx = rng.integers(0, n_products, len(idx))
    sell_idx = rng.integers(0, n_sellers, len(idx))
    c_zip = customers["customer_zip_code_prefix"].to_numpy()[idx]
    s_zip = sellers["seller_zip_code_prefix"].to_numpy()[sell_idx]
    c_xy = np.array([zip_xy[z] for z in c_zip])
    s_xy = np.array([zip_xy[z] for z in s_zip])
    dist_item = haversine_km(c_xy[:, 0], c_xy[:, 1], s_xy[:, 0], s_xy[:, 1])
    weight = products["product_weight_g"].fillna(700).to_numpy()[prod_idx]
    price = np.clip(rng.lognormal(4.3, 0.8, len(idx)), 5, 3000).round(2)
    freight = (7 + 0.012 * dist_item + 0.0006 * weight + rng.normal(0, 2, len(idx))).clip(4).round(2)
    items = pd.DataFrame({
        "order_id": np.array(order_id)[idx],
        "order_item_id": item_no,
        "product_id": products["product_id"].to_numpy()[prod_idx],
        "seller_id": sellers["seller_id"].to_numpy()[sell_idx],
        "price": price,
        "freight_value": freight,
    })
    items["shipping_limit_date"] = _fmt(pd.Series(purchase[idx]) + pd.to_timedelta(rng.uniform(2, 7, len(idx)), unit="D"))

    # order-level distance and weight drive the (fake) delivery time
    tmp = pd.DataFrame({"i": idx, "d": dist_item, "w": weight}).groupby("i").agg(d=("d", "max"), w=("w", "sum"))
    dist, wsum = tmp["d"].to_numpy(), tmp["w"].to_numpy()
    month = purchase.month.to_numpy()
    spike = np.asarray((purchase.year == 2018) & np.isin(purchase.month, [2, 3]))
    penalty = np.array([STATE_DELAY.get(s, 0.0) for s in cust_state])
    actual = (2.5 + dist / 170 + rng.gamma(2.0, 1.3, n_orders) + 0.0002 * wsum + penalty
              + np.where(np.isin(month, [11, 12]), 2.5, 0) + np.where(spike, 3.0, 0)
              + rng.normal(0, 1.5, n_orders)).clip(1.5)
    promised = (7.0 + dist / 230 + rng.normal(5, 2.2, n_orders)).clip(4, 60)

    status = rng.choice(["delivered", "shipped", "canceled", "unavailable", "invoiced", "processing"],
                        n_orders, p=[0.97, 0.01, 0.01, 0.003, 0.004, 0.003])
    delivered = status == "delivered"
    p = pd.Series(purchase)
    orders = pd.DataFrame({
        "order_id": order_id,
        "customer_id": customers["customer_id"],
        "order_status": status,
        "order_purchase_timestamp": _fmt(p),
        "order_approved_at": _fmt(p + pd.to_timedelta(rng.uniform(0.01, 1, n_orders), unit="D")),
        "order_delivered_carrier_date": _fmt((p + pd.to_timedelta(rng.uniform(0.5, 3, n_orders), unit="D")).where(delivered)),
        "order_delivered_customer_date": _fmt((p + pd.to_timedelta(actual, unit="D")).where(delivered)),
        "order_estimated_delivery_date": _fmt((p + pd.to_timedelta(promised, unit="D")).dt.normalize()),
    })

    # ------------------------------------------------ reviews and payments
    late = (pd.to_datetime(orders["order_delivered_customer_date"]).dt.normalize()
            > pd.to_datetime(orders["order_estimated_delivery_date"]).dt.normalize()).to_numpy()
    scores_ok = rng.choice([5, 4, 3, 2, 1], n_orders, p=[0.62, 0.20, 0.08, 0.04, 0.06])
    scores_late = rng.choice([5, 4, 3, 2, 1], n_orders, p=[0.18, 0.10, 0.10, 0.17, 0.45])
    reviewed = delivered & (rng.random(n_orders) < 0.98)
    reviews = pd.DataFrame({
        "review_id": _ids(rng, n_orders),
        "order_id": order_id,
        "review_score": np.where(late, scores_late, scores_ok),
    })[reviewed]

    total = pd.Series(price + freight).groupby(idx).sum().to_numpy()
    payments = pd.DataFrame({
        "order_id": order_id, "payment_sequential": 1,
        "payment_type": rng.choice(["credit_card", "boleto", "voucher", "debit_card"], n_orders, p=[0.74, 0.19, 0.05, 0.02]),
        "payment_installments": rng.integers(1, 10, n_orders),
        "payment_value": total.round(2),
    })

    tables = {"orders": orders, "customers": customers, "order_items": items, "products": products,
              "sellers": sellers, "geolocation": geolocation, "order_reviews": reviews,
              "order_payments": payments, "category_translation": translation}
    for name, df in tables.items():
        df.to_csv(out / config.CSV_FILES[name], index=False)
        print(f"  wrote {config.CSV_FILES[name]:<42} {len(df):>7} rows")
    print(f"\nFake late-delivery rate: {late[delivered].mean() * 100:.1f}%  (fake data - not real!)")
    print(f"Files are in: {out.resolve()}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="data_sample")
    ap.add_argument("--orders", type=int, default=12000)
    args = ap.parse_args()
    main(args.out, args.orders)
