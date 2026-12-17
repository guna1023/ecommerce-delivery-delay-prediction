# # E-Commerce Delivery Delay Prediction & Sales Analytics

> An end-to-end data project: **SQL analysis -> Python EDA -> machine learning -> Streamlit app -> Power BI dashboard**,
> built on the public [Olist Brazilian E-Commerce dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (~100k orders, 2016-2018).

**Live demo:** [ADD YOUR STREAMLIT LINK HERE]

![Late deliveries by seller-to-customer distance](reports/figures/03_late_rate_by_distance.png)

---

## 1. Business problem
Late deliveries lead to bad reviews, support tickets and lost repeat customers. This project answers three questions:

1. **Where and when** do late deliveries happen?
2. **Why** do they happen (distance, promised delivery time, season, region, category)?
3. **Can we predict at checkout** which orders are at risk, so the business can act early (longer promise, closer seller, proactive updates)?

An order is **late** when it is delivered on a calendar day after the promised delivery date.

## 2. Key findings
> Replace the brackets with YOUR numbers from `reports/eda_summary.json` and `reports/sql_outputs/`.

- **[X]%** of **[N]** delivered orders arrived late.
- Late rate rises from **[X]%** (seller < 300 km away) to **[Y]%** (seller > 1,500 km away).
- Highest late rate by state: **[STATE] ([X]%)**; lowest: **[STATE] ([X]%)**.
- Peak month: **[YYYY-MM] ([X]%)**.
- Late orders get an average review of **[X]** vs **[Y]** for on-time orders - late delivery directly hurts customer satisfaction.

| | |
|---|---|
| ![state](reports/figures/02_late_rate_by_state.png) | ![month](reports/figures/01_late_rate_by_month.png) |
| ![reviews](reports/figures/06_review_score_late_vs_on_time.png) | ![promise](reports/figures/04_late_rate_by_promised_days.png) |

## 3. Model
Predict `is_late` using **only information known when the order is placed**.

- **Features:** seller-customer distance (haversine from zip-code coordinates), promised delivery days, price, freight, weight, volume, number of items/sellers, purchase month/weekday/hour, customer & seller state, product category.
- **Split:** time-based - train on the oldest 70% of orders, validate on the next 15%, test on the newest 15%.
- **Imbalance:** late orders are a minority, so class weights / `scale_pos_weight` are used and models are judged with **PR-AUC, precision and recall** (not accuracy).
- **Threshold:** chosen on the validation set (best F1), then evaluated once on the test set.

> Paste the table from `reports/results_table.md` here:

| Model | ROC-AUC | PR-AUC | Precision | Recall | F1 | Late orders caught in riskiest 10% |
|---|---|---|---|---|---|---|
| State average (baseline) | | | | | | |
| Logistic Regression | | | | | | |
| XGBoost | | | | | | |

![Precision-recall curve](reports/figures/07_precision_recall_curve.png)
![Feature importance](reports/figures/08_feature_importance.png)

**Business reading:** the riskiest 10% of orders contain **[X]%** of all late orders, so a support team that proactively contacts only those customers covers most problem cases.

## 4. Streamlit app
Enter order details (states, category, price, freight, weight, promised days, month) and get a late-delivery risk score with a Low / Medium / High band.

```
streamlit run app/streamlit_app.py
```

## 5. Power BI dashboard
![Dashboard](dashboard/dashboard_overview.png)

Built from `reports/powerbi/orders_with_predictions.csv` (see [docs/POWERBI_GUIDE.md](docs/POWERBI_GUIDE.md)).

## 6. Tech stack
Python (pandas, NumPy, scikit-learn, XGBoost, matplotlib) - SQLite / SQL - Streamlit - Power BI - Git/GitHub

## 7. Project structure
```
olist-delivery-analytics/
├── data/                  # Kaggle CSVs (not in Git)
├── sql/                   # 8 analysis queries (revenue, categories, late rate, sellers, reviews...)
├── src/
│   ├── build_db.py        # CSV -> SQLite
│   ├── run_sql.py         # run all queries -> reports/sql_outputs/*.csv
│   ├── features.py        # one row per order + target + features
│   ├── eda.py             # charts + key numbers
│   ├── train.py           # model comparison, threshold, saved model, Power BI export
│   └── run_all.py         # run everything in order
├── notebooks/01_walkthrough.ipynb
├── app/streamlit_app.py
├── models/                # trained model + app metadata
├── reports/               # figures, metrics, SQL outputs, Power BI export
└── docs/
```

## 8. Run it yourself
```bash
python -m venv venv
venv\Scripts\activate            # Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
# download the Olist CSVs from Kaggle into data/
python src/run_all.py
streamlit run app/streamlit_app.py
```

## 9. Design decisions
- **No data leakage:** real delivery dates and review scores are never used as features (a check in `features.py` enforces it).
- **Time-based split** instead of a random split, to test on "the future".
- **Calendar-day definition of late:** delivery on the promised day counts as on time.
- **Simple baseline** (state average) to prove the model adds value.

## 10. Limitations and next steps
- Data covers 2016-2018 in Brazil; patterns may have changed.
- Distances come from zip-code prefix centres, not street addresses; the app approximates them with state centres.
- Ideas: carrier and weather data, hyper-parameter tuning, SHAP explanations, a monitoring dashboard.
