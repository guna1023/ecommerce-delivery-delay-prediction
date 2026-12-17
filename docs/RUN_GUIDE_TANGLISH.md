# Project-a run panra guide (Tanglish, beginner-friendly)

Ellame **VS Code**-la dhaan. Oru oru step-aa mudichittu next step poonga.

## Step 0: Folder open pannunga
1. Zip file-a extract pannunga -> `olist-delivery-analytics` folder varum.
2. VS Code -> **File -> Open Folder** -> andha folder select pannunga.
3. Terminal open pannunga: `Ctrl + ~`

## Step 1: Virtual environment + libraries
```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```
Mac/Linux: `source venv/bin/activate`
Terminal-la `(venv)` theriyanum.

> PowerShell-la "running scripts is disabled" nu error vandha: terminal-la **Command Prompt** select pannunga (terminal-oda dropdown arrow), illa
> `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` run pannunga.

## Step 2 (optional, 2 nimisham): Fake data-la test pannunga
Kaggle dataset download panra munnaadi, setup sariya irukka nu check panna:
```
python src/make_sample_data.py
set OLIST_DATA_DIR=data_sample
python src/run_all.py
```
PowerShell-la `set` badhila: `$env:OLIST_DATA_DIR="data_sample"`

Error illama mudinja, setup perfect.
**Mukkiyam:** idhula vara numbers **fake**. README / resume-la use pannaadheenga.
Test mudinjadhum **terminal-a close panni puthusa open pannunga** (appo dhaan `OLIST_DATA_DIR` reset aagum). Illana `reports/` and `models/` folders-a delete pannunga.

## Step 3: Real data download
1. kaggle.com -> free account -> "Brazilian E-Commerce Public Dataset by Olist" search pannunga.
2. **Download** -> zip extract pannunga.
3. Ella `.csv` files-um (9 files) `data/` folder-kulla podunga.

## Step 4: Pipeline run
```
python src/run_all.py
```
Idhu 5 steps seyyum: database -> SQL -> features -> charts -> model. Konjam nimisham aagalaam (geolocation file periyadhu).

Mudinjadhum check pannunga:
| Enga | Enna irukkum |
|---|---|
| `reports/figures/` | 8 charts (PNG) |
| `reports/eda_summary.json` | README-ku venum key numbers |
| `reports/results_table.md` | Model comparison table |
| `reports/sql_outputs/` | SQL results CSV (Power BI-ku) |
| `reports/powerbi/orders_with_predictions.csv` | Power BI main data |
| `models/` | Trained model |

## Step 5: App run pannunga
```
streamlit run app/streamlit_app.py
```
Browser-la app open aagum. Rendu state, category select panni **Predict** click pannunga.

## Step 6: README-a fill pannunga
`README.md`-la `[X]`, `[STATE]`, `[N]` maadhiri brackets irukkum. `eda_summary.json` and `results_table.md`-la irukkura **unga real numbers** podunga. Idhu romba mukkiyam: recruiter README-dhaan mudhalla paapaanga.

## Step 7: GitHub-ku push
GitHub-la `olist-delivery-analytics` nu empty repo create pannunga (README tick pannaadheenga). Apparam:
```
git init
git add .
git commit -m "Olist late delivery analytics project"
git branch -M main
git remote add origin https://github.com/guna1023/olist-delivery-analytics.git
git push -u origin main
```
`data/` folder `.gitignore`-la irukkura-naala push aagaadhu (correct). `models/` and `reports/` push aagum (app-ku venum).

## Step 8: Streamlit Cloud-la deploy
1. `models/requirements_pinned.txt` content-a copy panni, root-la irukkura `requirements.txt`-la paste pannunga (exact versions irundha model load aagum). Commit + push.
2. share.streamlit.io -> GitHub-la login -> **New app**
3. Repo: `olist-delivery-analytics`, Branch: `main`, Main file: `app/streamlit_app.py` -> Deploy.
4. Vara link-a README-la "Live demo"-la podunga.

## Step 9: Power BI dashboard
`docs/POWERBI_GUIDE.md` paarunga. Dashboard screenshot-a `dashboard/dashboard_overview.png` nu save pannunga (README-la andha image link irukku).

## Step 10: Resume + LinkedIn
Resume bullets (numbers-a maathunga):
- Analysed **[N]** Olist e-commerce orders with SQL and Python to find drivers of late delivery (distance, promised time, region, season); found late rate rises from **[X]%** to **[Y]%** for sellers over 1,500 km away.
- Built an XGBoost / Logistic Regression model to predict late deliveries at checkout (PR-AUC **[X]**); riskiest 10% of orders contain **[Y]%** of all late orders.
- Deployed a Streamlit risk-prediction app and a Power BI dashboard; code and README on GitHub.

## Common errors
| Error | Fix |
|---|---|
| `ModuleNotFoundError` | `(venv)` active-aa irukka paarunga; `pip install -r requirements.txt` marubadi run pannunga |
| `CSV files not found` | CSVs `data/` folder-kulla irukka, peyar maaralaya nu check pannunga |
| Notebook-la ModuleNotFoundError | Kernel-a `venv` select pannunga |
| `Model files not found` (app) | Mudhalla `python src/run_all.py` run pannunga |
| App deploy-la model load error | Step 8.1 (pinned requirements) pannunga |
