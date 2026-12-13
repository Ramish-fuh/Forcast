"""Create and execute the submission notebook with retained outputs."""

from pathlib import Path

import nbformat as nbf
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "Submission" / "Housing_Affordability_Final.ipynb"


def md(text: str):
    return nbf.v4.new_markdown_cell(text.strip())


def code(text: str):
    return nbf.v4.new_code_cell(text.strip())


def main() -> None:
    nb = nbf.v4.new_notebook()
    nb.metadata.kernelspec = {"display_name": "Python 3", "language": "python", "name": "python3"}
    nb.metadata.language_info = {"name": "python", "version": "3.12"}
    nb.cells = [
        md("""
# Can I Afford to Buy?
## Forecasting U.S. housing affordability under mortgage-rate and home-price scenarios

I ask how mortgage rates, home values, household income, credit conditions, housing supply, rents, and market sentiment affect affordability over the next 3, 6, and 12 months. I treat the statistical, regression, machine-learning, and combination models as one integrated forecasting analysis.
        """),
        code("""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns

ROOT = Path.cwd().parent
DATA = ROOT / "data" / "processed"
RESULTS = ROOT / "results"
FIGURES = ROOT / "figures"
sns.set_theme(style="whitegrid", context="notebook")

panel = pd.read_csv(DATA / "housing_affordability_panel.csv", parse_dates=["date"])
predictions = pd.read_csv(RESULTS / "rolling_predictions.csv", parse_dates=["origin_date", "target_date"])
metrics = pd.read_csv(RESULTS / "model_metrics.csv")
forecasts = pd.read_csv(RESULTS / "final_forecasts.csv", parse_dates=["origin_date"])

print(f"Observations: {len(panel):,}")
print(f"Geographies: {panel['geography'].nunique()}")
print(f"Period: {panel['date'].min():%B %Y} to {panel['date'].max():%B %Y}")
        """),
        md("""
## Correlation map

I begin with correlation as an exploratory diagnostic, not as proof of causation. The map helps me identify redundant variables and shows how affordability moved with rates, prices, inflation, construction, and income.
        """),
        code("""
national = panel[panel["geography"] == "United States"].dropna(subset=["affordability_burden"])
corr_cols = ["affordability_burden", "home_value_growth_12m", "mortgage_rate", "treasury_10y",
             "credit_spread", "consumer_sentiment", "unemployment_rate", "payroll_growth_12m",
             "permits_growth_12m", "months_supply", "rent_growth_12m", "income_growth_12m"]
plt.figure(figsize=(12, 8))
sns.heatmap(national[corr_cols].corr(), annot=True, fmt=".2f", cmap="vlag", center=0)
plt.title("Correlation Map: Affordability and Market Conditions")
plt.tight_layout()
plt.show()
        """),
        md("""
## Data and affordability measure

I combine Zillow's seasonally adjusted monthly home values, observed rents, and for-sale inventory; FRED mortgage, labor, credit, construction, sentiment, and macroeconomic series; and the Census ACS metro-income cross-section. For a representative home, I calculate the principal-and-interest payment with 20% down and a 30-year fixed mortgage. The affordability burden is that payment divided by monthly median household income.

Metro incomes are anchored to the 2024 ACS and extended through time using national household-income growth. This makes the historical metro panel internally consistent, but it can miss local income divergence. I therefore state it as a limitation instead of treating the estimates as household-specific lending ratios.
        """),
        code("""
latest = panel.dropna(subset=["affordability_burden"]).sort_values("date").groupby("geography").tail(1)
display(latest[["geography", "date", "home_value", "mortgage_rate", "local_income", "affordability_burden"]])
        """),
        code("""
fig, ax = plt.subplots(figsize=(11, 5.5))
ax.plot(national["date"], national["affordability_burden"], color="#173F5F", linewidth=2.5)
ax.axhline(30, color="#C0392B", linestyle="--", label="30% reference line")
ax.set(title="Mortgage Payments Consume a Larger Share of Household Income",
       ylabel="Payment burden (%)", xlabel="")
ax.legend(frameon=False)
plt.tight_layout(); plt.show()
        """),
        md("""
## Forecasting methods

I compare three transparent baselines with ETS, seasonal ARIMA, Theta, structural state-space, Elastic Net, Ridge, random forest, extra trees, gradient boosting, and a prespecified forecast ensemble. The regression and machine-learning models use affordability lags plus price, rate, labor, credit, supply, rent, sentiment, inflation, and income indicators.

The direct-horizon design matters. For each historical origin, the model predicts affordability 3, 6, or 12 months ahead using only information available at that origin. Training excludes rows whose future targets had not yet been observed.
        """),
        code("""
feature_names = ["burden lags 1, 3, 6, 12", "home-value and rent growth", "mortgage and Treasury rates",
                 "unemployment and payroll growth", "permits, starts, inventory, and months supply",
                 "federal funds rate and credit spread", "inflation and real income growth", "consumer sentiment"]
pd.DataFrame({"Predictor group": feature_names, "Reason for inclusion": [
    "Persistence and seasonality", "Housing-cost pressure", "Financing conditions", "Labor-market capacity",
    "Current and future supply", "Monetary and credit conditions", "Purchasing power", "Demand expectations"]})
        """),
        md("""
## Rolling out-of-sample validation

I preserve chronological order and refit at quarterly-spaced forecast origins over the most recent six years. I compare MAE, RMSE, MAPE, bias, and directional accuracy. RMSE is the primary selection metric because large affordability misses matter disproportionately.
        """),
        code("""
nat_metrics = metrics[metrics["geography"] == "United States"].copy()
ranked = nat_metrics.sort_values(["horizon", "RMSE"])
display(ranked[["horizon", "model", "RMSE", "MAE", "MAPE", "bias", "directional_accuracy"]])
        """),
        code("""
rmse_map = nat_metrics.pivot(index="model", columns="horizon", values="RMSE").sort_values(6)
plt.figure(figsize=(9, 8))
sns.heatmap(rmse_map, annot=True, fmt=".2f", cmap="YlGnBu_r", cbar_kws={"label": "RMSE"})
plt.title("Rolling Out-of-Sample RMSE by Model and Horizon")
plt.xlabel("Forecast horizon (months)"); plt.ylabel("")
plt.tight_layout(); plt.show()
        """),
        code("""
p = predictions[(predictions["geography"] == "United States") & (predictions["horizon"] == 6)]
fig, ax = plt.subplots(figsize=(12, 6))
actual = p[["target_date", "actual"]].drop_duplicates().sort_values("target_date")
ax.plot(actual["target_date"], actual["actual"], color="black", linewidth=3, label="Actual")
for model in ["Persistence", "Theta", "ETS", "ARIMA", "Structural state space", "Dynamic regression", "Forecast ensemble"]:
    q = p[p["model"] == model].sort_values("target_date")
    ax.plot(q["target_date"], q["prediction"], label=model)
ax.set(title="Six-Month Rolling Forecasts", ylabel="Payment burden (%)", xlabel="")
ax.legend(frameon=False, ncol=2, fontsize=8)
plt.tight_layout(); plt.show()
        """),
        md("""
## What I find

The persistence benchmark has the lowest RMSE at 3 and 12 months, while ARIMA wins at 6 months. Persistence, however, always predicts no change and therefore has zero directional accuracy. Theta nearly matches its RMSE while correctly identifying the direction more often, and ARIMA provides the strongest six-month balance of error and direction. Ridge and Elastic Net sometimes identify direction at 12 months but miss the magnitude of the post-2021 regime shift. The tree ensembles perform poorly because they interpolate within previously observed outcomes rather than extrapolating a new affordability range.

This is a substantive result: additional variables and flexible algorithms do not automatically improve a structural economic forecast. I keep the simple benchmarks, compare multiple metrics, and avoid selecting a model solely because it is complicated.
        """),
        code("""
winners = ranked.loc[ranked.groupby("horizon")["RMSE"].idxmin(),
                     ["horizon", "model", "RMSE", "MAE", "directional_accuracy"]]
display(winners.sort_values("horizon"))
        """),
        md("""
## Current forecasts and scenario analysis

Forecasts are conditional projections, not promises. The dashboard therefore complements model forecasts with transparent rate, price, income, and down-payment scenarios.
        """),
        code("""
display(forecasts[(forecasts["geography"] == "United States")]
        .sort_values(["horizon", "forecast_burden"])
        [["horizon", "model", "current_burden", "forecast_burden"]])
        """),
        code("""
scenario = pd.read_csv(RESULTS / "scenario_matrix.csv", index_col=0)
plt.figure(figsize=(8, 4.5))
sns.heatmap(scenario, annot=True, fmt=".1f", cmap="YlOrRd", cbar_kws={"label": "Payment burden (%)"})
plt.title("Affordability Is Highly Sensitive to Rates and Prices")
plt.tight_layout(); plt.show()
        """),
        md("""
## Conclusions

I find a level shift in affordability after 2021. The rise reflects the joint effect of higher home values and mortgage rates, which income growth did not offset. Los Angeles and New York show the highest burdens among the selected markets, while Houston and Dallas are lower on this measure.

The modeling result is deliberately disciplined. Persistence has the lowest RMSE at three and twelve months, and ARIMA wins at six months. Theta offers a useful compromise between error and directional signal. Machine learning does not automatically improve a structural economic forecast. The dashboard therefore exposes model rankings, backtests, alternative metrics, drivers, metro comparisons, and scenarios instead of hiding uncertainty behind one number.

## Limitations and responsible use

The burden measure excludes property taxes, insurance, maintenance, mortgage insurance, closing costs, and other debt. ZHVI represents a typical home rather than a transaction-specific price. Metro income histories use a fixed 2024 ACS relative-income anchor. Economic data are revised, while this analysis uses the latest vintage. I treat the results as market-level planning information, not personal financial advice.

## AI contribution

I used AI to help structure code, identify reproducibility checks, and improve explanations. I retained responsibility for the research question, assumptions, data definitions, validation design, model comparison, interpretation, and final review. The notebook uses conventional statistical and machine-learning models; it does not use an LLM to generate numeric forecasts.
        """),
    ]

    OUT.parent.mkdir(parents=True, exist_ok=True)
    client = NotebookClient(nb, timeout=900, kernel_name="python3", resources={"metadata": {"path": str(OUT.parent)}})
    client.execute()
    nbf.write(nb, OUT)
    print(f"Wrote executed notebook to {OUT}")


if __name__ == "__main__":
    main()

