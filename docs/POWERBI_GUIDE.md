# Power BI dashboard guide (step by step)

Power BI Desktop **Windows-la mattum** run aagum (free download: Microsoft Store). Mac-la irundha **Tableau Public** (free) use pannunga, steps same maadhiri dhaan.
I could not build the `.pbix` file for you (it needs Power BI Desktop), so this guide gets you there in about 1 hour.

## 1. Data load
1. Power BI Desktop -> **Get data -> Text/CSV**
2. `reports/powerbi/orders_with_predictions.csv` select pannunga -> **Load**.
3. Optional: `reports/sql_outputs/` folder-la irundhu `01_monthly_revenue.csv`, `02_top_categories.csv` kooda load pannunga.

Columns: `order_id, purchase_date, year_month, customer_state, seller_state, product_category, total_price, total_freight, distance_km, estimated_delivery_days, delivery_days, is_late, review_score, split, late_probability, risk_band`

## 2. Measures (DAX)
**Home -> New measure** click panni ovvondraa paste pannunga (table peyar `orders_with_predictions`):
```
Orders = COUNTROWS(orders_with_predictions)
Late Orders = SUM(orders_with_predictions[is_late])
Late % = DIVIDE([Late Orders], [Orders])
Avg Delivery Days = AVERAGE(orders_with_predictions[delivery_days])
Avg Promised Days = AVERAGE(orders_with_predictions[estimated_delivery_days])
Avg Review = AVERAGE(orders_with_predictions[review_score])
Revenue = SUM(orders_with_predictions[total_price])
```
`Late %`-a **Measure tools -> Format -> Percentage** aa maathunga.

## 3. Page 1: "Delivery Performance"
| Visual | Fields |
|---|---|
| 4 **Card** visuals | Orders, Late %, Avg Delivery Days, Avg Review |
| **Line chart** | X: `year_month`, Y: `Late %` |
| **Bar chart** (horizontal) | Y: `customer_state`, X: `Late %` -> Top N filter 10 |
| **Column chart** | X: distance bucket (see below), Y: `Late %` |
| **Slicers** | `year_month`, `customer_state`, `product_category` |

Distance bucket: **Modeling -> New column**
```
Distance Bucket =
SWITCH(TRUE(),
    orders_with_predictions[distance_km] < 300, "1: <300 km",
    orders_with_predictions[distance_km] < 1000, "2: 300-1000 km",
    orders_with_predictions[distance_km] < 1500, "3: 1000-1500 km",
    "4: >1500 km")
```

## 4. Page 2: "Risk Prediction"
| Visual | Fields |
|---|---|
| **Donut** | Legend: `risk_band`, Values: `Orders` |
| **Clustered column** | X: `risk_band`, Y: `Late %` (high-risk band should show the highest real late rate - this proves the model works) |
| **Table** | `order_id`, `customer_state`, `product_category`, `late_probability`, filtered to `risk_band = High` |
| **Slicer** | `split` -> choose **test** to show only unseen data |

## 5. Make it look professional
- One colour for data (blue), one for "late" (orange). Don't use rainbow colours.
- Titles that say the insight, e.g. "Late rate triples beyond 1,500 km" (use YOUR real finding).
- Same fonts, aligned visuals, white or light-grey background.

## 6. Save and share
1. **File -> Save** as `dashboard/olist_delivery_dashboard.pbix`
2. Take a screenshot of each page -> `dashboard/dashboard_overview.png` (README uses this name).
3. Optional: **File -> Export -> PDF** and put it in the repo.
