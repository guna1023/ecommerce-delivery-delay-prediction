"""Step 5: train and compare models that predict whether an order will arrive late.

What this script does
1. Time-based split: train on the oldest 70% of orders, validate on the next 15%,
   test on the newest 15% (like real life - we predict the future from the past).
2. Compares: state-average rule (baseline), Logistic Regression, XGBoost.
3. Picks the decision threshold on the validation set (best F1), reports on the test set.
4. Saves the model, charts, metrics, a Power BI export and metadata for the Streamlit app.

Run:  python src/train.py
"""
import json
from importlib.metadata import version

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, confusion_matrix, f1_score, precision_recall_curve,
                             precision_score, recall_score, roc_auc_score)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from xgboost import XGBClassifier

import config
import plotting as pl
from features import load_dataset

T = config.TARGET


def make_preprocessor():
    numeric = Pipeline([("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler())])
    categorical = OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=30, sparse_output=False)
    return ColumnTransformer([("num", numeric, config.NUMERIC_FEATURES), ("cat", categorical, config.CATEGORICAL_FEATURES)])


def time_split(df):
    df = df.sort_values("purchase_ts").reset_index(drop=True)
    a, b = int(len(df) * 0.70), int(len(df) * 0.85)
    return df.iloc[:a].copy(), df.iloc[a:b].copy(), df.iloc[b:].copy()


def best_f1_threshold(y, p):
    prec, rec, thr = precision_recall_curve(y, p)
    f1 = 2 * prec[:-1] * rec[:-1] / np.clip(prec[:-1] + rec[:-1], 1e-9, None)
    return float(thr[int(np.nanargmax(f1))])


def top_decile_capture(y, p, frac=0.10):
    """Share of all late orders found in the riskiest 10% of orders."""
    y, p = np.asarray(y), np.asarray(p)
    k = max(1, int(len(y) * frac))
    return float(y[np.argsort(-p)[:k]].sum() / max(1, y.sum()))


def evaluate(y, p, threshold):
    pred = (p >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {
        "roc_auc": round(float(roc_auc_score(y, p)), 4),
        "pr_auc": round(float(average_precision_score(y, p)), 4),
        "threshold": round(float(threshold), 4),
        "precision": round(float(precision_score(y, pred, zero_division=0)), 4),
        "recall": round(float(recall_score(y, pred, zero_division=0)), 4),
        "f1": round(float(f1_score(y, pred, zero_division=0)), 4),
        "top10pct_capture": round(top_decile_capture(y, p), 4),
        "confusion": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


def grouped_importance(pipe):
    """Feature importance, with one-hot columns added back together per original feature."""
    names = pipe.named_steps["prep"].get_feature_names_out()
    model = pipe.named_steps["model"]
    raw = model.feature_importances_ if hasattr(model, "feature_importances_") else np.abs(model.coef_[0])
    out = {}
    for name, value in zip(names, raw):
        base = name.split("__", 1)[1]
        for col in config.CATEGORICAL_FEATURES:
            if name.startswith(f"cat__{col}_"):
                base = col
        out[base] = out.get(base, 0.0) + float(value)
    s = pd.Series(out)
    return 100 * s / s.sum()


def main():
    df = load_dataset()
    train, val, test = time_split(df)
    print(f"  train {len(train):,} | validation {len(val):,} | test {len(test):,}")
    print(f"  late rate: train {100 * train[T].mean():.1f}% | val {100 * val[T].mean():.1f}% | test {100 * test[T].mean():.1f}%")

    X_tr, y_tr = train[config.FEATURES], train[T]
    X_va, y_va = val[config.FEATURES], val[T]
    X_te, y_te = test[config.FEATURES], test[T]
    scale_pos = float((y_tr == 0).sum() / max(1, (y_tr == 1).sum()))

    models = {
        "Logistic Regression": Pipeline([
            ("prep", make_preprocessor()),
            ("model", LogisticRegression(max_iter=2000, class_weight="balanced")),
        ]),
        "XGBoost": Pipeline([
            ("prep", make_preprocessor()),
            ("model", XGBClassifier(n_estimators=300, max_depth=5, learning_rate=0.05, subsample=0.8,
                                    colsample_bytree=0.8, scale_pos_weight=scale_pos, eval_metric="aucpr",
                                    tree_method="hist", n_jobs=-1, random_state=config.RANDOM_STATE)),
        ]),
    }

    results, test_scores, val_scores = {}, {}, {}

    # baseline: "just use the average late rate of the customer's state"
    rates = train.groupby("customer_state")[T].mean()
    fallback = y_tr.mean()
    b_val = val["customer_state"].map(rates).fillna(fallback).to_numpy()
    b_test = test["customer_state"].map(rates).fillna(fallback).to_numpy()
    results["State average (baseline)"] = evaluate(y_te, b_test, best_f1_threshold(y_va, b_val))
    test_scores["State average (baseline)"], val_scores["State average (baseline)"] = b_test, b_val

    for name, pipe in models.items():
        pipe.fit(X_tr, y_tr)
        val_scores[name] = pipe.predict_proba(X_va)[:, 1]
        test_scores[name] = pipe.predict_proba(X_te)[:, 1]
        thr = best_f1_threshold(y_va, val_scores[name])
        results[name] = evaluate(y_te, test_scores[name], thr)

    best_name = max(models, key=lambda n: average_precision_score(y_va, val_scores[n]))
    best_pipe = models[best_name]
    best_thr = results[best_name]["threshold"]

    print("\n  TEST SET RESULTS (decision threshold chosen on validation set)")
    table = pd.DataFrame(results).T[["roc_auc", "pr_auc", "precision", "recall", "f1", "top10pct_capture"]]
    print(table.to_string())
    print(f"\n  best model (by validation PR-AUC): {best_name}  | threshold {best_thr}")

    # ------------------------------------------------------------ charts
    from sklearn.metrics import precision_recall_curve as prc
    fig, ax = pl.new_figure("Precision-recall curve (test set)", "Higher and further right is better; dotted line = late-order base rate")
    for (name, color) in [("State average (baseline)", config.BASELINE), ("Logistic Regression", config.ORANGE), ("XGBoost", config.BLUE)]:
        p_, r_, _ = prc(y_te, test_scores[name])
        ax.plot(r_, p_, color=color, lw=2.2, label=f"{name} (PR-AUC {results[name]['pr_auc']:.2f})")
    ax.axhline(y_te.mean(), color=config.INK_2, lw=1, ls=":")
    ax.set_xlabel("recall (share of late orders caught)")
    ax.set_ylabel("precision (share of alerts that are truly late)")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.02)
    pl.grid(ax, "y")
    ax.legend(frameon=False, fontsize=9, loc="upper right")
    pl.save(fig, config.FIG_DIR / "07_precision_recall_curve.png")

    imp = grouped_importance(best_pipe).sort_values(ascending=False).head(12).iloc[::-1]
    fig, ax = pl.new_figure(f"What drives late deliveries? ({best_name})", "Share of total feature importance (%)", figsize=(8, 5))
    bars = ax.barh(imp.index, imp.values, color=config.BLUE, height=0.62)
    ax.bar_label(bars, labels=[f"{v:.1f}%" for v in imp.values], padding=4, fontsize=9, color=config.INK)
    ax.set_xticks([])
    ax.set_xlim(0, imp.max() * 1.15)
    pl.save(fig, config.FIG_DIR / "08_feature_importance.png")

    # ----------------------------------------------------- save the model
    config.MODEL_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {"pipeline": best_pipe, "threshold": best_thr, "model_name": best_name,
         "numeric_features": config.NUMERIC_FEATURES, "categorical_features": config.CATEGORICAL_FEATURES},
        config.MODEL_DIR / "late_delivery_model.joblib",
    )

    meta = {
        "model_name": best_name,
        "threshold": best_thr,
        "base_rate_pct": round(100 * float(df[T].mean()), 2),
        "metrics_test": results[best_name],
        "baseline_test": results["State average (baseline)"],
        "split": {
            "train_rows": len(train), "val_rows": len(val), "test_rows": len(test),
            "train_until": str(train["purchase_ts"].max().date()),
            "test_from": str(test["purchase_ts"].min().date()), "test_until": str(test["purchase_ts"].max().date()),
        },
        "customer_states": sorted(df["customer_state"].unique().tolist()),
        "seller_states": sorted(df["seller_state"].unique().tolist()),
        "categories": df["product_category"].value_counts().index.tolist(),
        "defaults": {
            "total_price": round(float(df["total_price"].median()), 2),
            "total_freight": round(float(df["total_freight"].median()), 2),
            "total_weight_g": round(float(df["total_weight_g"].median())),
            "total_volume_cm3": round(float(df["total_volume_cm3"].median())),
            "estimated_delivery_days": round(float(df["estimated_delivery_days"].median())),
            "handling_days": round(float(df["handling_days"].median()), 1),
            "purchase_hour": int(df["purchase_hour"].median()),
            "same_state_distance_km": round(float(df.loc[df["same_state"] == 1, "distance_km"].median()), 1),
        },
        "state_centres": json.loads((config.MODEL_DIR / "state_centres.json").read_text()),
        "state_late_rates": [
            {"state": s, "orders": int(r["orders"]), "late_pct": round(float(r["late_pct"]), 2)}
            for s, r in df.groupby("customer_state")[T].agg(orders="count", late="sum").assign(
                late_pct=lambda g: 100 * g["late"] / g["orders"]).query("orders >= 50").iterrows()
        ],
        "monthly_late_rates": [
            {"month": m, "orders": int(r["orders"]), "late_pct": round(float(r["late_pct"]), 2)}
            for m, r in df.groupby("year_month")[T].agg(orders="count", late="sum").assign(
                late_pct=lambda g: 100 * g["late"] / g["orders"]).query("orders >= 200").iterrows()
        ],
    }
    (config.MODEL_DIR / "app_metadata.json").write_text(json.dumps(meta, indent=1))

    pins = [f"{p}=={version(p)}" for p in ["pandas", "numpy", "scikit-learn", "xgboost", "joblib", "streamlit", "matplotlib"]]
    (config.MODEL_DIR / "requirements_pinned.txt").write_text("\n".join(pins) + "\n")

    # ------------------------------------------- reports and Power BI export
    config.REPORT_DIR.mkdir(parents=True, exist_ok=True)
    (config.REPORT_DIR / "metrics.json").write_text(json.dumps(
        {"split": meta["split"], "best_model": best_name, "models": results}, indent=2))
    md = ["| Model | ROC-AUC | PR-AUC | Precision | Recall | F1 | Late orders caught in riskiest 10% |", "|---|---|---|---|---|---|---|"]
    for n, r in results.items():
        md.append(f"| {n} | {r['roc_auc']:.3f} | {r['pr_auc']:.3f} | {r['precision']:.3f} | {r['recall']:.3f} | {r['f1']:.3f} | {100 * r['top10pct_capture']:.0f}% |")
    md.append(f"\nLate-order base rate in the test period: {100 * y_te.mean():.1f}%. Threshold {best_thr} chosen on validation data.")
    (config.REPORT_DIR / "results_table.md").write_text("\n".join(md) + "\n")

    config.POWERBI_DIR.mkdir(parents=True, exist_ok=True)
    out = df[["order_id", "purchase_date", "year_month", "customer_state", "seller_state", "product_category",
              "total_price", "total_freight", "distance_km", "estimated_delivery_days", "delivery_days", T,
              "review_score"]].copy()
    out["split"] = "train"
    ts = df["purchase_ts"]
    out.loc[ts >= val["purchase_ts"].min(), "split"] = "validation"
    out.loc[ts >= test["purchase_ts"].min(), "split"] = "test"
    out["late_probability"] = best_pipe.predict_proba(df[config.FEATURES])[:, 1].round(4)
    out["risk_band"] = np.where(out["late_probability"] >= best_thr, "High",
                                np.where(out["late_probability"] >= best_thr / 2, "Medium", "Low"))
    out.to_csv(config.POWERBI_DIR / "orders_with_predictions.csv", index=False)
    print(f"\n  saved model, metrics, charts and Power BI export in models/ and reports/")


if __name__ == "__main__":
    main()
