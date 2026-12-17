| Model | ROC-AUC | PR-AUC | Precision | Recall | F1 | Late orders caught in riskiest 10% |
|---|---|---|---|---|---|---|
| State average (baseline) | 0.439 | 0.043 | 0.040 | 0.213 | 0.068 | 10% |
| Logistic Regression | 0.660 | 0.081 | 0.074 | 0.240 | 0.113 | 20% |
| XGBoost | 0.692 | 0.086 | 0.090 | 0.411 | 0.148 | 23% |

Late-order base rate in the test period: 4.3%. Threshold 0.713 chosen on validation data.
