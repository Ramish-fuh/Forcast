from pathlib import Path
import nbformat as nbf


ROOT = Path(__file__).resolve().parent
SUB = ROOT / "Sub"
SUB.mkdir(exist_ok=True)
OUT = SUB / "Assignment04.ipynb"


def md(text):
    return nbf.v4.new_markdown_cell(text.strip())


def code(text):
    return nbf.v4.new_code_cell(text.strip())


nb = nbf.v4.new_notebook()
nb["metadata"] = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python", "version": "3.12"},
}

nb["cells"] = [
    md(r"""
# Assignment 4: Predicting U.S. Vehicle Sales

This notebook completes Parts A, B, and C of Assignment 4. It is written so that a reader new to time-series forecasting can follow every decision.

**Forecast target:** `TOTALSA`, total U.S. vehicle sales in millions of units at a seasonally adjusted annual rate (SAAR).

**Training window:** 1976Q2 through 2024Q2.  
**Test window:** 2024Q3 through 2025Q2.

The valid forecasts use only information that would have been available at the end of 2024Q2. Although test-period predictor values are known today, they are not used by the real-time structural or ARDL forecasts. A separate **known-input benchmark** is included only to show how much forecast error comes from forecasting the explanatory variables.
"""),
    code(r"""
from pathlib import Path
import os, sys, json, warnings

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import seaborn as sns
from scipy import stats
import statsmodels.api as sm
from statsmodels.tsa.stattools import adfuller, kpss
from statsmodels.tsa.arima.model import ARIMA
from sklearn.metrics import mean_squared_error, mean_absolute_error

warnings.filterwarnings("ignore")
sns.set_theme(style="whitegrid", context="notebook")
plt.rcParams.update({"figure.figsize": (11, 6), "axes.titlesize": 13, "axes.labelsize": 10})

# fredapi is installed locally for this assignment; the API key is supplied through
# the FRED_API_KEY environment variable and is never printed or stored in this file.
assignment_dir = Path.cwd().parent if Path.cwd().name == "Sub" else Path.cwd()
local_packages = assignment_dir / ".python_packages"
if local_packages.exists():
    sys.path.insert(0, str(local_packages))
from fredapi import Fred

api_key = os.getenv("FRED_API_KEY")
if not api_key:
    raise RuntimeError("Set FRED_API_KEY before running this notebook.")
fred = Fred(api_key=api_key)

TRAIN_START = pd.Period("1976Q2", freq="Q")
TRAIN_END = pd.Period("2024Q2", freq="Q")
TEST_START = pd.Period("2024Q3", freq="Q")
TEST_END = pd.Period("2025Q2", freq="Q")

SERIES = {
    "Vehicle sales": "TOTALSA",
    "Payroll employment": "PAYEMS",
    "Federal funds rate": "DFF",
    "Unemployment rate": "UNRATE",
    "NASDAQ Composite": "NASDAQCOM",
    "House price index": "USSTHPI",
    "Gasoline CPI": "CUSR0000SETB01",
}
SERIES
"""),
    md(r"""
## 1. Download and align the FRED data

The source series have different frequencies. Daily and monthly observations are averaged within each calendar quarter. `USSTHPI` is already quarterly, but the same grouping rule leaves its quarterly value unchanged. `TOTALSA` is an annualized monthly selling rate, so its quarterly mean remains in **millions of vehicles, SAAR**.
"""),
    code(r"""
raw = {}
for label, series_id in SERIES.items():
    s = fred.get_series(series_id, observation_start="1976-01-01", observation_end="2025-06-30")
    s.index = pd.to_datetime(s.index)
    raw[label] = s.astype(float)

quarterly = pd.concat(
    {name: s.groupby(s.index.to_period("Q")).mean() for name, s in raw.items()}, axis=1
).sort_index()
quarterly.index.name = "Quarter"
quarterly = quarterly.loc[TRAIN_START:TEST_END].dropna()

print(f"Complete quarterly observations: {len(quarterly)}")
print(f"First quarter: {quarterly.index.min()} | Last quarter: {quarterly.index.max()}")
display(quarterly.head())
display(quarterly.tail(6))
"""),
    md(r"""
## 2. Visualize every variable

The shaded region is the four-quarter test period. These plots reveal strong trends in employment, stock prices, house prices, and the gasoline CPI. Regressing trending levels on one another can produce misleading significance, so the next section formally tests stationarity.
"""),
    code(r"""
fig, axes = plt.subplots(4, 2, figsize=(14, 13), sharex=True)
axes = axes.ravel()
dates = quarterly.index.to_timestamp(how="end")
for ax, col in zip(axes, quarterly.columns):
    ax.plot(dates, quarterly[col], color="#1f4e79", linewidth=1.5)
    ax.axvspan(TEST_START.start_time, TEST_END.end_time, color="#f4b183", alpha=0.28, label="Test period")
    ax.set_title(col)
    ax.set_ylabel("Level")
for ax in axes[len(quarterly.columns):]:
    ax.axis("off")
axes[0].legend(loc="upper left")
fig.suptitle("Quarterly FRED series used in Assignment 4", fontsize=16, y=1.01)
fig.tight_layout()
plt.show()
"""),
    md(r"""
## 3. Test stationarity and transform the variables

Two tests are shown because they use opposite null hypotheses:

- **ADF:** the null is that the series has a unit root (nonstationary). A p-value below 0.05 supports stationarity.
- **KPSS:** the null is that the series is stationary. A p-value above 0.05 is consistent with stationarity.

Positive economic levels are converted to log differences, approximately quarterly percentage changes. Interest and unemployment rates are converted to first differences because they are already percentages. These transformations reduce spurious trend relationships and make the forecasts internally consistent.
"""),
    code(r"""
def stationarity_tests(series):
    x = pd.Series(series).dropna()
    adf_p = adfuller(x, autolag="AIC")[1]
    kpss_p = kpss(x, regression="c", nlags="auto")[1]
    return adf_p, kpss_p

train_levels = quarterly.loc[TRAIN_START:TRAIN_END]

transformed = pd.DataFrame(index=quarterly.index)
log_diff_cols = ["Vehicle sales", "Payroll employment", "NASDAQ Composite", "House price index", "Gasoline CPI"]
rate_diff_cols = ["Federal funds rate", "Unemployment rate"]
for col in log_diff_cols:
    transformed[col] = np.log(quarterly[col]).diff()
for col in rate_diff_cols:
    transformed[col] = quarterly[col].diff()

rows = []
for col in quarterly.columns:
    level_adf, level_kpss = stationarity_tests(train_levels[col])
    tx = transformed.loc[TRAIN_START:TRAIN_END, col].dropna()
    trans_adf, trans_kpss = stationarity_tests(tx)
    rows.append({
        "Variable": col,
        "Transformation": "log difference" if col in log_diff_cols else "first difference",
        "Level ADF p": level_adf,
        "Level KPSS p": level_kpss,
        "Transformed ADF p": trans_adf,
        "Transformed KPSS p": trans_kpss,
        "Use transformed?": "Yes",
    })
stationarity_table = pd.DataFrame(rows)
display(stationarity_table.style.format({c: "{:.3f}" for c in stationarity_table.columns if " p" in c}))
"""),
    md(r"""
## 4. Correlation map of stationary variables

Correlation is a screening tool, not an automatic selection rule. A low pairwise correlation does not prove that a variable is useless, and a high correlation between predictors may create multicollinearity. The formal selection below begins with every candidate predictor and removes variables one at a time using HAC-adjusted p-values.
"""),
    code(r"""
train_tx = transformed.loc[TRAIN_START:TRAIN_END].dropna()
plt.figure(figsize=(10, 7))
sns.heatmap(train_tx.corr(), annot=True, fmt=".2f", cmap="RdBu_r", center=0,
            linewidths=.5, square=True, cbar_kws={"shrink": .8})
plt.title("Correlation of stationary quarterly transformations")
plt.tight_layout()
plt.show()
"""),
    md(r"""
# Part A. Structural OLS model

The dependent variable is quarterly log growth in vehicle sales. The initial model includes all six candidate predictors. To make variable selection visible and reproducible, the notebook uses backward elimination:

1. Fit the model with all remaining predictors.
2. Estimate Newey-West/HAC standard errors to account for residual autocorrelation and heteroskedasticity.
3. Remove the predictor with the largest p-value above 0.10.
4. Repeat until all remaining predictors meet the 10% threshold.

This threshold is deliberately a little wider than 5% because forecast models can lose useful signal if selection is too aggressive. The complete elimination path is printed below.
"""),
    code(r"""
Y = "Vehicle sales"
candidate_x = [c for c in transformed.columns if c != Y]
train_model = transformed.loc[TRAIN_START:TRAIN_END, [Y] + candidate_x].dropna()

def fit_hac(data, predictors):
    X = sm.add_constant(data[predictors], has_constant="add")
    return sm.OLS(data[Y], X).fit(cov_type="HAC", cov_kwds={"maxlags": 4})

selection_rows = []
remaining = candidate_x.copy()
step = 1
while True:
    fit = fit_hac(train_model, remaining)
    pvals = fit.pvalues.drop("const")
    worst = pvals.idxmax()
    worst_p = float(pvals.max())
    selection_rows.append({
        "Step": step,
        "Predictors before decision": ", ".join(remaining),
        "Largest p-value": worst_p,
        "Decision": f"Remove {worst}" if worst_p > 0.10 and len(remaining) > 1 else "Stop",
        "AIC": fit.aic,
        "Adjusted R-squared": fit.rsquared_adj,
    })
    if worst_p <= 0.10 or len(remaining) == 1:
        break
    remaining.remove(worst)
    step += 1

selection_trace = pd.DataFrame(selection_rows)
selected_x = remaining
full_model = fit_hac(train_model, candidate_x)
selected_model = fit_hac(train_model, selected_x)

print("Selected predictors:", ", ".join(selected_x))
display(selection_trace.style.format({"Largest p-value": "{:.4f}", "AIC": "{:.2f}", "Adjusted R-squared": "{:.3f}"}))
"""),
    code(r"""
def stars(p):
    return "***" if p < .01 else "**" if p < .05 else "*" if p < .10 else ""

def coefficient_table(model, label):
    ci = model.conf_int()
    return pd.DataFrame({
        "Model": label,
        "Variable": model.params.index,
        "Coefficient": model.params.values,
        "HAC standard error": model.bse.values,
        "p-value": model.pvalues.values,
        "Significance": [stars(p) for p in model.pvalues.values],
        "95% CI lower": ci.iloc[:, 0].values,
        "95% CI upper": ci.iloc[:, 1].values,
    })

ols_coefficients = pd.concat([
    coefficient_table(full_model, "Full structural model"),
    coefficient_table(selected_model, "Selected structural model"),
], ignore_index=True)
display(ols_coefficients.style.format({
    "Coefficient": "{:.4f}", "HAC standard error": "{:.4f}", "p-value": "{:.4f}",
    "95% CI lower": "{:.4f}", "95% CI upper": "{:.4f}",
}))
"""),
    md(r"""
## Forecast the selected explanatory variables first

For a true 2024Q2 forecast, future explanatory-variable values are unavailable. Each selected stationary predictor is therefore forecast independently. For each series, every ARMA(p,q) combination with p and q from 0 through 3 is estimated. The lowest-AIC converged model is selected. Because the inputs were already differenced, these are ARMA models, written by software as ARIMA(p,0,q).
"""),
    code(r"""
def select_arima(series, d_values=(0,), max_p=3, max_q=3):
    x = pd.Series(series).dropna().astype(float)
    candidates, best = [], None
    for d in d_values:
        for p in range(max_p + 1):
            for q in range(max_q + 1):
                try:
                    model = ARIMA(x, order=(p, d, q), trend="n" if d > 0 else "c").fit()
                    row = {"p": p, "d": d, "q": q, "AIC": model.aic, "BIC": model.bic}
                    candidates.append(row)
                    if best is None or model.aic < best[0]:
                        best = (model.aic, (p, d, q), model)
                except Exception:
                    continue
    if best is None:
        raise RuntimeError("No ARIMA candidate converged.")
    return best[1], best[2], pd.DataFrame(candidates).sort_values("AIC")

h = len(quarterly.loc[TEST_START:TEST_END])
test_index = quarterly.loc[TEST_START:TEST_END].index
predictor_forecasts = pd.DataFrame(index=test_index)
predictor_order_rows = []
predictor_candidate_tables = {}
for col in selected_x:
    series = transformed.loc[TRAIN_START:TRAIN_END, col].dropna()
    order, model, candidates = select_arima(series, d_values=(0,))
    predictor_forecasts[col] = np.asarray(model.forecast(h))
    predictor_order_rows.append({"Predictor": col, "Selected order": f"ARMA({order[0]},{order[2]})", "AIC": model.aic, "Candidates tried": len(candidates)})
    predictor_candidate_tables[col] = candidates

predictor_orders = pd.DataFrame(predictor_order_rows)
display(predictor_orders.style.format({"AIC": "{:.2f}"}))
"""),
    code(r"""
# Valid real-time structural forecast: uses forecasted predictor transformations.
X_future = sm.add_constant(predictor_forecasts[selected_x], has_constant="add")
struct_growth_forecast = pd.Series(selected_model.predict(X_future), index=test_index)

def growth_to_level(growth_forecast, last_level):
    return pd.Series(last_level * np.exp(np.cumsum(np.asarray(growth_forecast))), index=growth_forecast.index)

last_sales_level = quarterly.loc[TRAIN_END, Y]
structural_forecast = growth_to_level(struct_growth_forecast, last_sales_level)

# Known-input benchmark: uses actual test-period predictor transformations.
actual_future_x = transformed.loc[TEST_START:TEST_END, selected_x]
oracle_growth = pd.Series(
    selected_model.predict(sm.add_constant(actual_future_x, has_constant="add")), index=test_index
)
oracle_structural = growth_to_level(oracle_growth, last_sales_level)
"""),
    md(r"""
# Part B. Reduced-form ARIMA model

The reduced-form model forecasts vehicle sales from its own history. A grid searches p and q from 0 through 3 and differencing orders d = 0 or 1 for log vehicle sales. AIC selects the winning specification. This model does not need forecasts of the explanatory variables.
"""),
    code(r"""
log_sales_train = np.log(quarterly.loc[TRAIN_START:TRAIN_END, Y])
sales_order, sales_arima, sales_candidates = select_arima(log_sales_train, d_values=(0, 1))
arima_log_forecast = pd.Series(np.asarray(sales_arima.forecast(h)), index=test_index)
reduced_forecast = np.exp(arima_log_forecast)

print(f"Selected reduced-form model: ARIMA{sales_order}")
display(sales_candidates.head(12).style.format({"AIC": "{:.2f}", "BIC": "{:.2f}"}))
"""),
    md(r"""
# Part C. Dynamic regression / ARDL model

An ARDL model combines the two ideas above: sales growth depends on its own lags and current or lagged explanatory variables. The search evaluates vehicle-sales lag lengths 1 through 4 and a common predictor lag length 0 through 2. BIC is used because it penalizes unnecessary lags more strongly than AIC.

The chosen model is then forecast recursively. Forecasted predictor values are used in the valid real-time forecast; no actual test-period predictors enter this calculation.
"""),
    code(r"""
def make_ardl_frame(data, y_col, x_cols, p, q):
    frame = pd.DataFrame(index=data.index)
    frame[y_col] = data[y_col]
    for lag in range(1, p + 1):
        frame[f"{y_col}_lag{lag}"] = data[y_col].shift(lag)
    for col in x_cols:
        for lag in range(0, q + 1):
            frame[f"{col}_lag{lag}"] = data[col].shift(lag)
    return frame.dropna()

ardl_search_rows = []
best_ardl = None
for p in range(1, 5):
    for q in range(0, 3):
        frame = make_ardl_frame(transformed.loc[TRAIN_START:TRAIN_END, [Y] + selected_x], Y, selected_x, p, q)
        y_fit = frame[Y]
        x_fit = sm.add_constant(frame.drop(columns=Y), has_constant="add")
        model = sm.OLS(y_fit, x_fit).fit()
        ardl_search_rows.append({"Sales lags (p)": p, "Predictor lags (q)": q, "AIC": model.aic, "BIC": model.bic, "Adjusted R-squared": model.rsquared_adj})
        if best_ardl is None or model.bic < best_ardl[0]:
            best_ardl = (model.bic, p, q, model)

ardl_search = pd.DataFrame(ardl_search_rows).sort_values("BIC")
_, ardl_p, ardl_q, ardl_model = best_ardl
print(f"Selected dynamic model: ARDL({ardl_p}, {ardl_q})")
display(ardl_search.style.format({"AIC": "{:.2f}", "BIC": "{:.2f}", "Adjusted R-squared": "{:.3f}"}))
"""),
    code(r"""
def recursive_ardl_forecast(model, history, future_x, y_col, x_cols, p, q):
    work = pd.concat([history[[y_col] + x_cols].copy(), future_x[x_cols].copy()], axis=0)
    forecasts = []
    for period in future_x.index:
        row = {}
        for lag in range(1, p + 1):
            row[f"{y_col}_lag{lag}"] = work.loc[period - lag, y_col]
        for col in x_cols:
            for lag in range(0, q + 1):
                row[f"{col}_lag{lag}"] = work.loc[period - lag, col]
        Xrow = pd.DataFrame([row], index=[period])
        Xrow = sm.add_constant(Xrow, has_constant="add").reindex(columns=model.params.index)
        pred = float(model.predict(Xrow).iloc[0])
        work.loc[period, y_col] = pred
        forecasts.append(pred)
    return pd.Series(forecasts, index=future_x.index)

history_tx = transformed.loc[TRAIN_START:TRAIN_END, [Y] + selected_x].dropna()
ardl_growth_forecast = recursive_ardl_forecast(
    ardl_model, history_tx, predictor_forecasts, Y, selected_x, ardl_p, ardl_q
)
ardl_forecast = growth_to_level(ardl_growth_forecast, last_sales_level)

ardl_hac = ardl_model.get_robustcov_results(cov_type="HAC", maxlags=4)
ardl_coefficients = pd.DataFrame({
    "Variable": ardl_model.params.index,
    "Coefficient": ardl_model.params.values,
    "HAC standard error": ardl_hac.bse,
    "p-value": ardl_hac.pvalues,
    "Significance": [stars(p) for p in ardl_hac.pvalues],
})
display(ardl_coefficients.style.format({"Coefficient": "{:.4f}", "HAC standard error": "{:.4f}", "p-value": "{:.4f}"}))
"""),
    md(r"""
# Forecast evaluation

The seasonal-naïve benchmark predicts each quarter with the value from the same quarter one year earlier. It is included because a complex model should be compared with a simple, credible alternative.

`TOTALSA` is measured in millions of units at an annualized rate. Therefore, a one-quarter error in the approximate number of vehicles sold is:

\[
\text{quarterly vehicle error}=\frac{\text{forecast}-\text{actual}}{4}\times 1{,}000{,}000.
\]
"""),
    code(r"""
actual = quarterly.loc[TEST_START:TEST_END, Y]
seasonal_naive = pd.Series(
    [quarterly.loc[p - 4, Y] for p in test_index], index=test_index
)

forecast_table = pd.DataFrame({
    "Actual": actual,
    "Structural (forecasted inputs)": structural_forecast,
    "Reduced-form ARIMA": reduced_forecast,
    "Dynamic ARDL": ardl_forecast,
    "Structural (known inputs, benchmark only)": oracle_structural,
    "Seasonal naive": seasonal_naive,
})

metric_rows = []
error_rows = []
for model_name in forecast_table.columns[1:]:
    pred = forecast_table[model_name]
    err = pred - actual
    metric_rows.append({
        "Model": model_name,
        "RMSE (million vehicles, SAAR)": np.sqrt(mean_squared_error(actual, pred)),
        "MAE (million vehicles, SAAR)": mean_absolute_error(actual, pred),
        "Mean absolute quarterly error (vehicles)": np.mean(np.abs(err)) * 1_000_000 / 4,
        "Bias (vehicles per quarter)": np.mean(err) * 1_000_000 / 4,
    })
    for period in test_index:
        error_rows.append({
            "Quarter": str(period),
            "Model": model_name,
            "Forecast error (vehicles sold in quarter)": (pred.loc[period] - actual.loc[period]) * 1_000_000 / 4,
            "Absolute error (vehicles sold in quarter)": abs(pred.loc[period] - actual.loc[period]) * 1_000_000 / 4,
        })

metrics = pd.DataFrame(metric_rows).sort_values("RMSE (million vehicles, SAAR)")
vehicle_errors = pd.DataFrame(error_rows)

display(forecast_table.style.format("{:.3f}"))
display(metrics.style.format({
    "RMSE (million vehicles, SAAR)": "{:.3f}",
    "MAE (million vehicles, SAAR)": "{:.3f}",
    "Mean absolute quarterly error (vehicles)": "{:,.0f}",
    "Bias (vehicles per quarter)": "{:,.0f}",
}))
display(vehicle_errors.pivot(index="Quarter", columns="Model", values="Forecast error (vehicles sold in quarter)").style.format("{:,.0f}"))
"""),
    code(r"""
plot_dates = forecast_table.index.to_timestamp(how="end")
fig, ax = plt.subplots(figsize=(13, 7))
history = quarterly.loc[pd.Period("2019Q1", freq="Q"):TRAIN_END, Y]
ax.plot(history.index.to_timestamp(how="end"), history, color="#595959", linewidth=2.2, label="Historical actual")
ax.plot(plot_dates, actual, color="#000000", marker="o", linewidth=2.8, label="Test actual")
colors = {
    "Structural (forecasted inputs)": "#1f77b4",
    "Reduced-form ARIMA": "#2ca02c",
    "Dynamic ARDL": "#d62728",
    "Structural (known inputs, benchmark only)": "#9467bd",
    "Seasonal naive": "#7f7f7f",
}
for col, color in colors.items():
    style = "--" if "known inputs" in col or "naive" in col else "-"
    ax.plot(plot_dates, forecast_table[col], marker="o", linewidth=2, linestyle=style, color=color, label=col)
ax.axvline(TRAIN_END.end_time, color="#333333", linestyle=":", linewidth=1.4)
ax.axvspan(TEST_START.start_time, TEST_END.end_time, color="#f4b183", alpha=.18)
ax.set_title("Vehicle sales forecasts: 2024Q3-2025Q2")
ax.set_ylabel("Millions of vehicles, SAAR")
ax.set_xlabel("Quarter")
ax.legend(ncol=2, fontsize=9)
fig.tight_layout()
plt.show()
"""),
    code(r"""
# A second chart focuses on the real-time models and their quarterly vehicle-count errors.
valid_models = ["Structural (forecasted inputs)", "Reduced-form ARIMA", "Dynamic ARDL", "Seasonal naive"]
error_plot = vehicle_errors[vehicle_errors["Model"].isin(valid_models)].copy()
plt.figure(figsize=(12, 6))
sns.barplot(data=error_plot, x="Quarter", y="Forecast error (vehicles sold in quarter)", hue="Model")
plt.axhline(0, color="black", linewidth=1)
plt.title("Signed forecast error by quarter")
plt.ylabel("Forecast minus actual vehicles")
plt.xlabel("Quarter")
plt.legend(ncol=2, fontsize=9)
plt.tight_layout()
plt.show()
"""),
    md(r"""
## Interpretation and conclusions

The next cell generates an evidence-based summary directly from the fitted models. The key distinction is between the three valid real-time forecasts and the known-input benchmark. If the known-input structural model is much more accurate than the real-time structural model, forecasting the explanatory variables is an important source of error. If the gap is small, the structural equation itself is the larger limitation.
"""),
    code(r"""
best_valid = metrics[metrics["Model"].isin(valid_models)].iloc[0]
struct_metric = metrics.loc[metrics["Model"] == "Structural (forecasted inputs)"].iloc[0]
oracle_metric = metrics.loc[metrics["Model"] == "Structural (known inputs, benchmark only)"].iloc[0]
oracle_change = 100 * (struct_metric["RMSE (million vehicles, SAAR)"] - oracle_metric["RMSE (million vehicles, SAAR)"]) / struct_metric["RMSE (million vehicles, SAAR)"]

print(f"Best valid real-time model: {best_valid['Model']}")
print(f"Its RMSE: {best_valid['RMSE (million vehicles, SAAR)']:.3f} million vehicles SAAR")
print(f"Its mean absolute quarterly error: {best_valid['Mean absolute quarterly error (vehicles)']:,.0f} vehicles")
print(f"Selected structural predictors: {', '.join(selected_x)}")
print(f"Selected reduced-form order: ARIMA{sales_order}")
print(f"Selected dynamic order: ARDL({ardl_p}, {ardl_q})")
oracle_direction = "improves" if oracle_change > 0 else "worsens"
print(f"Using known predictor values {oracle_direction} structural RMSE by {abs(oracle_change):.1f}% relative to the real-time structural forecast.")

print("\nModel comparison:")
for _, row in metrics.iterrows():
    print(f"- {row['Model']}: RMSE {row['RMSE (million vehicles, SAAR)']:.3f}; "
          f"mean absolute quarterly error {row['Mean absolute quarterly error (vehicles)']:,.0f} vehicles; "
          f"bias {row['Bias (vehicles per quarter)']:,.0f} vehicles.")
"""),
    md(r"""
## Save compact reproducibility outputs

The notebook outputs are retained in this file. The following machine-readable files are written to the Assignment 4 working directory only so the one-page executive summary and quality checks can use the exact same results.
"""),
    code(r"""
work_dir = assignment_dir / "work"
work_dir.mkdir(exist_ok=True)
quarterly.to_csv(work_dir / "fred_quarterly.csv")
forecast_table.to_csv(work_dir / "forecast_results.csv")
metrics.to_csv(work_dir / "forecast_metrics.csv", index=False)
vehicle_errors.to_csv(work_dir / "vehicle_errors.csv", index=False)
selection_trace.to_csv(work_dir / "selection_trace.csv", index=False)
stationarity_table.to_csv(work_dir / "stationarity_tests.csv", index=False)
ols_coefficients.to_csv(work_dir / "ols_coefficients.csv", index=False)
ardl_coefficients.to_csv(work_dir / "ardl_coefficients.csv", index=False)

summary_payload = {
    "selected_predictors": selected_x,
    "reduced_order": list(sales_order),
    "ardl_p": int(ardl_p),
    "ardl_q": int(ardl_q),
    "best_valid_model": best_valid["Model"],
    "best_valid_rmse": float(best_valid["RMSE (million vehicles, SAAR)"]),
    "best_valid_mae_vehicles": float(best_valid["Mean absolute quarterly error (vehicles)"]),
    "oracle_rmse_change_pct": float(oracle_change),
    "metrics": metrics.to_dict(orient="records"),
}
(work_dir / "summary.json").write_text(json.dumps(summary_payload, indent=2))
print("Reproducibility outputs saved.")
"""),
]

nbf.write(nb, OUT)
print(OUT)
