# Can I Afford to Buy?

This project forecasts U.S. housing affordability under alternative mortgage-rate and home-price scenarios. It integrates transparent benchmarks, statistical forecasts, regression, machine learning, forecast combinations, and an interactive decision dashboard.

## Research question

How will mortgage rates, home prices, household income, credit conditions, housing supply, rents, labor conditions, and market sentiment affect housing affordability over the next 3, 6, and 12 months?

## Reproducible workflow

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python scripts/download_data.py
MPLCONFIGDIR=.mplcache .venv/bin/python scripts/build_analysis.py
MPLCONFIGDIR=.mplcache .venv/bin/python scripts/build_notebook.py
.venv/bin/python scripts/build_report.py
.venv/bin/streamlit run dashboard/app.py
```

The final presentation is included in `Submission/`.

The download script records the retrieval date and source URL for every external series. Processed datasets and frozen model results are included so the notebook, report, and dashboard can be reviewed without downloading data again.

## Affordability measure

The core measure is the monthly principal-and-interest payment on a representative home, assuming a 20% down payment and a 30-year fixed-rate mortgage, divided by monthly median household income. It is a transparent comparison measure, not a lending-approval calculation. Taxes, insurance, maintenance, closing costs, and household-specific debts are excluded and are stated as limitations.

## Geographic scope

The analysis includes the United States and ten large metropolitan housing markets selected before modeling. This fixed scope prevents choosing locations after seeing model results.

## Validation

All splits are chronological. Forecasts are generated from rolling origins at 3-, 6-, and 12-month horizons. No random train/test split is used. Thirteen forecasts span persistence, seasonal-naive, drift, ETS, ARIMA, Theta, structural state space, Elastic Net, Ridge, random forest, extra trees, gradient boosting, and a prespecified statistical ensemble. I compare RMSE, MAE, MAPE, bias, and directional accuracy.

## Interactive dashboard

The Streamlit application contains five connected workspaces: market overview, forecast laboratory, scenario laboratory, metro explorer, and drivers/data. Location, horizon, model, history, rate, price, income, and down-payment controls update the Plotly charts and calculations in real time.

## Submission files

- `Submission/Housing_Affordability_Final.ipynb`: executed notebook with retained outputs
- `Submission/Housing_Affordability_Report.pdf`: eleven-page report with recording and dashboard links
- `Submission/Housing_Affordability_Presentation.pptx`: ten-slide presentation
- `Submission/Housing_Affordability_Code_and_Data.zip`: reproducible source, frozen data, and results
- `Submission/Project_Links.txt`: labeled YouTube and Streamlit links

## Folder guide

- `data/raw/`: downloaded source files and retrieval manifest
- `data/processed/`: modeling panel and audited metro-income matches
- `results/`: rolling forecasts, metrics, current forecasts, and scenarios
- `figures/`: report-ready visualizations
- `scripts/`: download, modeling, notebook, report, and figure builders
- `dashboard/app.py`: interactive Streamlit application
- `Submission/`: files intended for submission
- `archive/`: previous presentation drafts

## Important limitations

The burden measure excludes property taxes, insurance, maintenance, mortgage insurance, closing costs, homeowners-association fees, and household-specific debt. ZHVI represents a typical home. Metro income histories use a fixed 2024 ACS relative-income anchor extended with national income growth. Results support market comparison and scenario planning, not mortgage approval or personal financial advice.


