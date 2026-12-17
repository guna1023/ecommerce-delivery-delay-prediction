"""Streamlit app: predict the risk that an order will be delivered late.

Run locally (from the project root):
    streamlit run app/streamlit_app.py
"""
import json
import sys
from pathlib import Path

import joblib
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "src"))
from utils import haversine_km  # noqa: E402

st.set_page_config(page_title="Late Delivery Risk Predictor", page_icon="📦", layout="centered")

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


@st.cache_resource
def load_artifacts():
    model_path = ROOT / "models" / "late_delivery_model.joblib"
    meta_path = ROOT / "models" / "app_metadata.json"
    if not model_path.exists() or not meta_path.exists():
        return None, None
    return joblib.load(model_path), json.loads(meta_path.read_text())


bundle, meta = load_artifacts()
if bundle is None:
    st.error("Model files not found. Run `python src/train.py` first, then restart the app.")
    st.stop()

pipe, threshold = bundle["pipeline"], bundle["threshold"]
d = meta["defaults"]

st.title("📦 Late Delivery Risk Predictor")
st.caption("Trained on the public Olist Brazilian e-commerce dataset (2016-2018). "
           "Enter order details known at checkout; the model estimates the chance the order arrives after the promised date.")

tab_predict, tab_insights, tab_model = st.tabs(["Predict", "Insights", "About the model"])

# --------------------------------------------------------------------- predict
with tab_predict:
    c1, c2 = st.columns(2)
    customer_state = c1.selectbox("Customer state", meta["customer_states"],
                                  index=meta["customer_states"].index("SP") if "SP" in meta["customer_states"] else 0)
    seller_state = c2.selectbox("Seller state", meta["seller_states"],
                                index=meta["seller_states"].index("SP") if "SP" in meta["seller_states"] else 0)
    category = st.selectbox("Product category", meta["categories"])

    c3, c4, c5 = st.columns(3)
    price = c3.number_input("Order price (R$)", min_value=1.0, value=float(d["total_price"]), step=10.0)
    freight = c4.number_input("Freight (R$)", min_value=0.0, value=float(d["total_freight"]), step=1.0)
    weight = c5.number_input("Weight (g)", min_value=1, value=int(d["total_weight_g"]), step=100)

    c6, c7 = st.columns(2)
    n_items = c6.number_input("Number of items", min_value=1, max_value=10, value=1)
    promised = c7.slider("Promised delivery time (days)", 3, 60, int(d["estimated_delivery_days"]))

    c8, c9 = st.columns(2)
    month = c8.selectbox("Purchase month", range(1, 13), index=10, format_func=lambda m: MONTHS[m - 1])
    weekday = c9.selectbox("Purchase weekday", range(7), index=0, format_func=lambda i: WEEKDAYS[i])

    # distance between seller and customer: state centres (approximate)
    centres = meta["state_centres"]
    if customer_state == seller_state:
        auto_distance = d["same_state_distance_km"]
    else:
        (la1, lo1), (la2, lo2) = centres[customer_state], centres[seller_state]
        auto_distance = float(haversine_km(la1, lo1, la2, lo2))
    with st.expander("Advanced: set the exact seller-to-customer distance"):
        use_custom = st.checkbox("Use my own distance")
        custom_distance = st.number_input("Distance (km)", min_value=0.0, value=float(round(auto_distance)), step=10.0)
    distance = custom_distance if use_custom else auto_distance
    st.caption(f"Distance used: about **{distance:,.0f} km** "
               f"({'your value' if use_custom else 'estimated from the centres of the two states'}).")

    if st.button("Predict late-delivery risk", type="primary"):
        row = pd.DataFrame([{
            "n_items": n_items, "n_sellers": 1, "total_price": price, "total_freight": freight,
            "freight_ratio": freight / max(price, 1), "total_weight_g": weight,
            "total_volume_cm3": d["total_volume_cm3"], "distance_km": distance,
            "handling_days": d["handling_days"], "estimated_delivery_days": promised,
            "purchase_month": month, "purchase_dow": weekday, "purchase_hour": d["purchase_hour"],
            "same_state": int(customer_state == seller_state),
            "customer_state": customer_state, "seller_state": seller_state, "product_category": category,
        }])[bundle["numeric_features"] + bundle["categorical_features"]]
        prob = float(pipe.predict_proba(row)[0, 1])

        st.metric("Estimated risk of late delivery", f"{prob * 100:.0f}%",
                  delta=f"{prob * 100 - meta['base_rate_pct']:+.0f} pts vs average order ({meta['base_rate_pct']:.1f}%)",
                  delta_color="inverse")
        st.progress(min(prob, 1.0))
        if prob >= threshold:
            st.error("HIGH risk - consider a longer promised date, a closer seller, or proactive tracking updates.")
        elif prob >= threshold / 2:
            st.warning("MEDIUM risk - keep an eye on this order.")
        else:
            st.success("LOW risk - this order is likely to arrive on time.")
        st.caption("Risk bands: high = above the model's alert threshold; medium = above half of it.")

# -------------------------------------------------------------------- insights
with tab_insights:
    st.subheader("Where do late deliveries happen?")
    st.metric("Overall late-delivery rate", f"{meta['base_rate_pct']:.1f}%")
    states = pd.DataFrame(meta["state_late_rates"]).sort_values("late_pct", ascending=False).set_index("state")
    st.markdown("**Late rate by customer state (%)** - states with 50+ orders")
    st.bar_chart(states["late_pct"])
    months = pd.DataFrame(meta["monthly_late_rates"]).set_index("month")
    st.markdown("**Late rate by purchase month (%)**")
    st.line_chart(months["late_pct"])

# ----------------------------------------------------------------- model info
with tab_model:
    m, b, sp = meta["metrics_test"], meta["baseline_test"], meta["split"]
    st.subheader(f"Model: {meta['model_name']}")
    st.markdown(
        f"Trained on orders up to **{sp['train_until']}**, tested on orders from **{sp['test_from']}** to **{sp['test_until']}** "
        f"({sp['test_rows']:,} orders) - a time-based split, so the model is tested on the future, not on shuffled data."
    )
    a1, a2, a3 = st.columns(3)
    a1.metric("ROC-AUC", f"{m['roc_auc']:.2f}")
    a2.metric("PR-AUC", f"{m['pr_auc']:.2f}", help="Average precision. A random model scores about the late-order base rate.")
    a3.metric("Riskiest 10% of orders", f"{m['top10pct_capture'] * 100:.0f}%", help="Share of all late orders found in the 10% of orders the model rates riskiest.")
    st.markdown(
        f"At the alert threshold ({threshold:.2f}) the model catches **{m['recall'] * 100:.0f}%** of late orders, "
        f"and **{m['precision'] * 100:.0f}%** of its alerts are truly late. "
        f"A simple 'average late rate of the customer state' rule reaches PR-AUC {b['pr_auc']:.2f}."
    )
    st.markdown(
        "**Only information known at checkout is used** (distance, promised delivery time, price, freight, weight, "
        "month, state, category). Real delivery dates and review scores are excluded to avoid data leakage."
    )
    st.caption("Limits: data is from 2016-2018 in Brazil; distances are estimated from state centres in this demo.")
