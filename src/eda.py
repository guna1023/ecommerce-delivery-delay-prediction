"""Step 4: exploratory data analysis - charts that explain WHY orders arrive late.

Saves PNG charts to reports/figures/ and key numbers to reports/eda_summary.json
(use those numbers in your README and resume - they come from YOUR run).

Run:  python src/eda.py
"""
import json

import numpy as np
import pandas as pd

import config
import plotting as pl
from features import load_dataset

T = config.TARGET


def late_rate(df, by, min_orders=1):
    g = df.groupby(by, observed=True)[T].agg(orders="count", late="sum")
    g["late_pct"] = 100 * g["late"] / g["orders"]
    return g[g["orders"] >= min_orders]


def vertical_bars(df_rate, title, subtitle, xlabel, path, avg):
    fig, ax = pl.new_figure(title, subtitle)
    bars = ax.bar(df_rate.index.astype(str), df_rate["late_pct"], color=config.BLUE, width=0.6)
    ax.bar_label(bars, labels=[f"{v:.1f}%" for v in df_rate["late_pct"]], padding=3, fontsize=9, color=config.INK, bbox=dict(facecolor="white", edgecolor="none", pad=0.8))
    ax.axhline(avg, color=config.ORANGE, lw=1.5, ls="--")
    ax.text(len(df_rate) - 0.5, avg, f" overall {avg:.1f}%", color=config.ORANGE, va="bottom", ha="right", fontsize=9)
    ax.set_xlabel(xlabel)
    ax.set_yticks([])
    ax.set_ylim(0, df_rate["late_pct"].max() * 1.2)
    pl.save(fig, path)


def horizontal_bars(df_rate, title, subtitle, path, avg, n=12):
    d = df_rate.sort_values("late_pct", ascending=False).head(n).iloc[::-1]
    fig, ax = pl.new_figure(title, subtitle, figsize=(8, 0.38 * len(d) + 1.9))
    bars = ax.barh(d.index.astype(str), d["late_pct"], color=config.BLUE, height=0.62)
    ax.bar_label(bars, labels=[f"{v:.1f}%" for v in d["late_pct"]], padding=4, fontsize=9, color=config.INK, bbox=dict(facecolor="white", edgecolor="none", pad=0.8))
    ax.axvline(avg, color=config.ORANGE, lw=1.5, ls="--")
    ax.text(avg, len(d) - 0.35, f" overall {avg:.1f}%", color=config.ORANGE, fontsize=9, va="bottom")
    ax.set_xticks([])
    ax.set_xlim(0, d["late_pct"].max() * 1.15)
    pl.save(fig, path)


def main():
    df = load_dataset()
    avg = 100 * df[T].mean()
    summary = {
        "delivered_orders": int(len(df)),
        "late_orders": int(df[T].sum()),
        "late_pct": round(avg, 2),
        "avg_delivery_days": round(df["delivery_days"].mean(), 1),
        "avg_promised_days": round(df["estimated_delivery_days"].mean(), 1),
    }
    print(f"  overall late rate: {avg:.2f}% of {len(df):,} delivered orders")

    # 1 - late rate by month
    m = late_rate(df, "year_month", min_orders=200)
    fig, ax = pl.new_figure("Late deliveries by purchase month", "Share of delivered orders that arrived after the promised date (months with 200+ orders)")
    ax.plot(m.index, m["late_pct"], color=config.BLUE, lw=2.2, marker="o", ms=4)
    pl.grid(ax, "y")
    ax.set_xticks(range(0, len(m), 2))
    ax.set_xticklabels(m.index[::2], rotation=45, ha="right", fontsize=8)
    ax.yaxis.set_major_formatter(lambda v, _: f"{v:.0f}%")
    peak = m["late_pct"].idxmax()
    ax.annotate(f"peak {m.loc[peak, 'late_pct']:.1f}% ({peak})", (list(m.index).index(peak), m.loc[peak, "late_pct"]),
                xytext=(0, 10), textcoords="offset points", ha="center", fontsize=9, color=config.INK)
    ax.set_ylim(0, m["late_pct"].max() * 1.25)
    pl.save(fig, config.FIG_DIR / "01_late_rate_by_month.png")
    summary["peak_month"] = {"month": peak, "late_pct": round(float(m.loc[peak, "late_pct"]), 2)}

    # 2 - late rate by customer state
    s = late_rate(df, "customer_state", min_orders=100)
    horizontal_bars(s, "Late deliveries by customer state", "Top 12 states by late rate (states with 100+ orders)",
                    config.FIG_DIR / "02_late_rate_by_state.png", avg)
    worst = s["late_pct"].idxmax()
    best = s["late_pct"].idxmin()
    summary["worst_state"] = {"state": worst, "late_pct": round(float(s.loc[worst, "late_pct"]), 2), "orders": int(s.loc[worst, "orders"])}
    summary["best_state"] = {"state": best, "late_pct": round(float(s.loc[best, "late_pct"]), 2), "orders": int(s.loc[best, "orders"])}

    # 3 - late rate by distance
    bins = [0, 100, 300, 600, 1000, 1500, 2500, 6000]
    labels = ["<100", "100-300", "300-600", "600-1000", "1000-1500", "1500-2500", ">2500"]
    d = df.assign(dist_bucket=pd.cut(df["distance_km"], bins, labels=labels, include_lowest=True))
    dr = late_rate(d, "dist_bucket", min_orders=50)
    vertical_bars(dr, "Late deliveries by seller-to-customer distance", "The farther the seller, the more likely the order is late",
                  "distance (km)", config.FIG_DIR / "03_late_rate_by_distance.png", avg)
    near = df[df["distance_km"] < 300][T].mean() * 100
    far = df[df["distance_km"] > 1500][T].mean() * 100
    summary["late_pct_distance_lt_300km"] = round(float(near), 2)
    summary["late_pct_distance_gt_1500km"] = round(float(far), 2) if not np.isnan(far) else None

    # 4 - late rate by promised delivery time
    eb = [0, 10, 15, 20, 25, 30, 60, 400]
    el = ["<10", "10-15", "15-20", "20-25", "25-30", "30-60", ">60"]
    e = df.assign(est_bucket=pd.cut(df["estimated_delivery_days"], eb, labels=el, include_lowest=True))
    er = late_rate(e, "est_bucket", min_orders=50)
    vertical_bars(er, "Late deliveries by promised delivery time", "Tighter promises leave less room for delays",
                  "promised delivery time (days)", config.FIG_DIR / "04_late_rate_by_promised_days.png", avg)

    # 5 - late rate by category
    c = late_rate(df, "product_category", min_orders=300)
    if len(c):
        horizontal_bars(c, "Late deliveries by product category", "Top 12 categories by late rate (300+ orders)",
                        config.FIG_DIR / "05_late_rate_by_category.png", avg)

    # 6 - business impact: review score
    if df["review_score"].notna().any():
        r = df.groupby(T)["review_score"].mean()
        fig, ax = pl.new_figure("Late deliveries hurt customer reviews", "Average review score (1-5)", figsize=(6, 4.2))
        bars = ax.bar(["On time", "Late"], [r.get(0, np.nan), r.get(1, np.nan)], color=[config.BLUE, config.ORANGE], width=0.5)
        ax.bar_label(bars, labels=[f"{v:.2f}" for v in (r.get(0, np.nan), r.get(1, np.nan))], padding=3, fontsize=11, color=config.INK)
        ax.set_yticks([])
        ax.set_ylim(0, 5.4)
        pl.save(fig, config.FIG_DIR / "06_review_score_late_vs_on_time.png")
        summary["avg_review_on_time"] = round(float(r.get(0, np.nan)), 2)
        summary["avg_review_late"] = round(float(r.get(1, np.nan)), 2)

    (config.REPORT_DIR / "eda_summary.json").write_text(json.dumps(summary, indent=2))
    print("\nKey numbers for your README (reports/eda_summary.json):")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
