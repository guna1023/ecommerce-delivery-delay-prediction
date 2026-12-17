# Interview questions about this project (with simple answers)

Practise saying these in your own words, in simple English. Use YOUR numbers from `reports/`.

**1. Walk me through the project in 1 minute.**
I used the Olist e-commerce dataset to understand and predict late deliveries. I loaded the data into SQLite and analysed revenue, categories, states and sellers with SQL. In Python I built one row per order, created features known at checkout such as distance, promised delivery time, price and freight, and trained Logistic Regression and XGBoost to predict if an order will be late. I deployed a Streamlit app and built a Power BI dashboard.

**2. How did you define a late delivery?**
Delivered on a calendar day after the promised date. An order delivered on the promised day counts as on time.

**3. What is data leakage? How did you avoid it?**
Leakage means using information the model would not have at prediction time. Real delivery time and review score are only known after delivery, so I excluded them. A check in the code fails if a forbidden column enters the feature list.

**4. Why not use accuracy?**
Late orders are a small minority. A model that always says "on time" would have high accuracy and be useless. I used precision, recall and PR-AUC.

**5. How did you handle class imbalance?**
Class weights in Logistic Regression and `scale_pos_weight` in XGBoost, plus metrics that suit imbalanced data and a tuned decision threshold.

**6. Why a time-based split?**
In real life we predict future orders from past orders. A random split can leak time patterns (for example seasonal peaks) into training and give over-optimistic results.

**7. How did you choose the threshold?**
On the validation set, using the best F1 score, then I evaluated once on the untouched test set. In a real business the threshold would depend on the cost of a missed late order versus a false alert.

**8. Why XGBoost and Logistic Regression?**
Logistic Regression is a simple, explainable baseline. XGBoost can learn non-linear patterns and interactions. I compared them on validation data and also against a very simple "state average" rule to show the model adds value.

**9. What was the most important feature and what does it mean for the business?**
Check `reports/figures/08_feature_importance.png`. Explain your top 2-3 features in business words (for example: long distance and tight promised time raise late risk, so the business could add buffer days for far-away sellers).

**10. How would the business use the model?**
Score each order at checkout. For high-risk orders: extend the promised date, choose a closer seller or carrier, or proactively message the customer. My results show the riskiest 10% of orders hold **[X]%** of late orders.

**11. What are the limitations?**
Old data (2016-2018, Brazil), distances based on zip-code centres, no carrier or weather data, and I did not do heavy hyper-parameter tuning.

**12. What would you improve next?**
Add carrier and weather features, tune the model, add SHAP explanations, monitor the model over time, and run an A/B test on the proactive-contact policy.
