from pathlib import Path
import nbformat as nbf


root = Path(__file__).resolve().parent
path = root / "Sub" / "Assignment04.ipynb"
nb = nbf.read(path, as_version=4)


def md(text):
    return nbf.v4.new_markdown_cell(text.strip())


def code(text):
    return nbf.v4.new_code_cell(text.strip())


# Retain the data retrieval, visualizations, stationarity work, and heatmap.
nb.cells = nb.cells[:10]
nb.cells[8].source = """
## 4. Correlation map of stationary variables

The heatmap is descriptive. It helps identify relationships and possible multicollinearity, but it does **not** remove any assigned variable from the required model. Parts A-C first use all six predictors named in the assignment. Model reduction and additional diagnostics appear later under **Further Inspection**.
""".strip()

nb.cells.extend([
    md(r"""
# Part A. Required structural OLS model

The assignment identifies six potential predictors: payroll employment, the federal funds rate, unemployment, the NASDAQ Composite, the house-price index, and the gasoline CPI. The required analysis begins with **all six predictors together**.

The dependent variable is quarterly log growth in vehicle sales. Positive level variables use log differences, while the two rate variables use first differences. The model uses Newey-West/HAC standard errors so the significance tests are less sensitive to remaining heteroskedasticity and serial correlation.
"""),
    code(r"""
Y = "Vehicle sales"
assignment_x = [c for c in transformed.columns if c != Y]
train_model = transformed.loc[TRAIN_START:TRAIN_END, [Y] + assignment_x].dropna()

def fit_hac(data, predictors):
    X = sm.add_constant(data[predictors], has_constant="add")
    return sm.OLS(data[Y], X).fit(cov_type="HAC", cov_kwds={"maxlags": 4})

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

full_model = fit_hac(train_model, assignment_x)
full_coefficients = coefficient_table(full_model, "Part A: all assigned predictors")
significant_x = [x for x in assignment_x if full_model.pvalues[x] < .10]

print("All assigned predictors entered:", ", ".join(assignment_x))
print("Significant at the 10% level:", ", ".join(significant_x))
display(full_coefficients.style.format({
    "Coefficient": "{:.4f}", "HAC standard error": "{:.4f}", "p-value": "{:.4f}",
    "95% CI lower": "{:.4f}", "95% CI upper": "{:.4f}",
}))
"""),
    md(r"""
## Forecast every assigned explanatory variable

The assignment specifically warns that a real-time structural forecast cannot use the test-period predictor values. Each of the six assigned stationary predictors is therefore forecast independently with an ARMA model. For each predictor, the notebook estimates every ARMA(p,q) combination with p and q from 0 through 3 and selects the lowest-AIC converged specification.

Forecasting all six variables is stricter than forecasting only the significant pair and ensures the full assigned structural model can be used without any test-period leakage.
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
for col in assignment_x:
    series = transformed.loc[TRAIN_START:TRAIN_END, col].dropna()
    order, model, candidates = select_arima(series, d_values=(0,))
    predictor_forecasts[col] = np.asarray(model.forecast(h))
    predictor_order_rows.append({
        "Predictor": col,
        "Selected order": f"ARMA({order[0]},{order[2]})",
        "AIC": model.aic,
        "Candidates tried": len(candidates),
    })
    predictor_candidate_tables[col] = candidates

predictor_orders = pd.DataFrame(predictor_order_rows)
display(predictor_orders.style.format({"AIC": "{:.2f}"}))
"""),
    code(r"""
def growth_to_level(growth_forecast, last_level):
    return pd.Series(last_level * np.exp(np.cumsum(np.asarray(growth_forecast))), index=growth_forecast.index)

# Required Part A forecast: full OLS with all six forecasted predictors.
X_future_all = sm.add_constant(predictor_forecasts[assignment_x], has_constant="add")
part_a_growth = pd.Series(full_model.predict(X_future_all), index=test_index)
last_sales_level = quarterly.loc[TRAIN_END, Y]
part_a_forecast = growth_to_level(part_a_growth, last_sales_level)

display(pd.DataFrame({"Forecasted transformed predictor": predictor_forecasts.stack()}).head(12))
"""),
    md(r"""
# Part B. Required reduced-form ARMA model

The assignment asks for an ARMA model directly on total vehicle sales. Because the stationarity section showed that sales levels are not reliably stationary, the ARMA model is estimated on stationary log sales growth. The resulting growth forecasts are accumulated back to the original `TOTALSA` level for comparison with actual sales.
"""),
    code(r"""
sales_growth_train = transformed.loc[TRAIN_START:TRAIN_END, Y].dropna()
sales_order, sales_arma, sales_candidates = select_arima(sales_growth_train, d_values=(0,))
part_b_growth = pd.Series(np.asarray(sales_arma.forecast(h)), index=test_index)
part_b_forecast = growth_to_level(part_b_growth, last_sales_level)

print(f"Selected required reduced-form model: ARMA({sales_order[0]},{sales_order[2]})")
display(sales_candidates.head(12).style.format({"AIC": "{:.2f}", "BIC": "{:.2f}"}))
"""),
    md(r"""
# Part C. Required dynamic regression model

The required mixed-form equation is implemented directly:

\[
\Delta\log(\mathrm{Sales}_t)=a+b_1\Delta\log(\mathrm{Sales}_{t-1})+b_2X_{1,t}+\cdots+b_7X_{6,t}+e_t.
\]

It contains exactly one lag of stationary vehicle-sales growth and the current stationary transformation of **every assigned predictor**. Test-period predictors are the ARMA forecasts from Part A, and vehicle-sales growth is forecast recursively.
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

part_c_frame = make_ardl_frame(
    transformed.loc[TRAIN_START:TRAIN_END, [Y] + assignment_x], Y, assignment_x, p=1, q=0
)
part_c_ols = sm.OLS(
    part_c_frame[Y], sm.add_constant(part_c_frame.drop(columns=Y), has_constant="add")
).fit()
part_c_model = part_c_ols.get_robustcov_results(cov_type="HAC", maxlags=4)

# Rebuild a named results table because robust results expose parameter arrays.
part_c_coefficients = pd.DataFrame({
    "Model": "Part C: one sales lag plus all assigned predictors",
    "Variable": part_c_ols.params.index,
    "Coefficient": part_c_ols.params.values,
    "HAC standard error": part_c_model.bse,
    "p-value": part_c_model.pvalues,
    "Significance": [stars(p) for p in part_c_model.pvalues],
})

history_all = transformed.loc[TRAIN_START:TRAIN_END, [Y] + assignment_x].dropna()
part_c_growth = recursive_ardl_forecast(
    part_c_ols, history_all, predictor_forecasts, Y, assignment_x, p=1, q=0
)
part_c_forecast = growth_to_level(part_c_growth, last_sales_level)

display(part_c_coefficients.style.format({
    "Coefficient": "{:.4f}", "HAC standard error": "{:.4f}", "p-value": "{:.4f}"
}))
"""),
    md(r"""
## Required coefficient comparison

The submission specifically requests attention to changes in statistical significance and coefficient magnitude. The following table aligns the six assigned predictors in Part A and Part C. Differences arise because Part C controls for lagged sales growth and loses one observation to the lag.
"""),
    code(r"""
coef_compare_rows = []
part_c_lookup = part_c_coefficients.set_index("Variable")
for x in assignment_x:
    dyn_name = f"{x}_lag0"
    coef_compare_rows.append({
        "Predictor": x,
        "Part A coefficient": full_model.params[x],
        "Part A p-value": full_model.pvalues[x],
        "Part A stars": stars(full_model.pvalues[x]),
        "Part C coefficient": part_c_lookup.loc[dyn_name, "Coefficient"],
        "Part C p-value": part_c_lookup.loc[dyn_name, "p-value"],
        "Part C stars": part_c_lookup.loc[dyn_name, "Significance"],
        "Magnitude change": abs(part_c_lookup.loc[dyn_name, "Coefficient"]) - abs(full_model.params[x]),
    })
coefficient_comparison = pd.DataFrame(coef_compare_rows)
display(coefficient_comparison.style.format({
    "Part A coefficient": "{:.4f}", "Part A p-value": "{:.4f}",
    "Part C coefficient": "{:.4f}", "Part C p-value": "{:.4f}", "Magnitude change": "{:+.4f}",
}))
"""),
    md(r"""
# Required forecast evaluation

The three assigned models are evaluated first and kept separate from the later exploration. `TOTALSA` is measured in millions of vehicles at a seasonally adjusted annual rate. A quarterly forecast error in the approximate number of vehicles sold is therefore:

\[
\text{quarterly vehicle error}=\frac{\text{forecast}-\text{actual}}{4}\times1{,}000{,}000.
\]
"""),
    code(r"""
actual = quarterly.loc[TEST_START:TEST_END, Y]
required_forecasts = pd.DataFrame({
    "Actual": actual,
    "Part A structural OLS (all assigned predictors)": part_a_forecast,
    "Part B reduced-form ARMA": part_b_forecast,
    "Part C dynamic regression (all assigned predictors)": part_c_forecast,
})

def evaluate_forecasts(table, periods_per_year=4):
    metric_rows, error_rows = [], []
    actual_series = table.iloc[:, 0]
    for model_name in table.columns[1:]:
        pred = table[model_name]
        err = pred - actual_series
        metric_rows.append({
            "Model": model_name,
            "RMSE (million vehicles, SAAR)": np.sqrt(mean_squared_error(actual_series, pred)),
            "MAE (million vehicles, SAAR)": mean_absolute_error(actual_series, pred),
            "Mean absolute period error (vehicles)": np.mean(np.abs(err)) * 1_000_000 / periods_per_year,
            "Bias (vehicles per period)": np.mean(err) * 1_000_000 / periods_per_year,
        })
        for period in table.index:
            error_rows.append({
                "Period": str(period), "Model": model_name,
                "Forecast error (vehicles in period)": err.loc[period] * 1_000_000 / periods_per_year,
                "Absolute error (vehicles in period)": abs(err.loc[period]) * 1_000_000 / periods_per_year,
            })
    return pd.DataFrame(metric_rows).sort_values("RMSE (million vehicles, SAAR)"), pd.DataFrame(error_rows)

required_metrics, required_errors = evaluate_forecasts(required_forecasts)
display(required_forecasts.style.format("{:.3f}"))
display(required_metrics.style.format({
    "RMSE (million vehicles, SAAR)": "{:.3f}", "MAE (million vehicles, SAAR)": "{:.3f}",
    "Mean absolute period error (vehicles)": "{:,.0f}", "Bias (vehicles per period)": "{:,.0f}",
}))
display(required_errors.pivot(index="Period", columns="Model", values="Forecast error (vehicles in period)").style.format("{:,.0f}"))
"""),
    code(r"""
plot_dates = required_forecasts.index.to_timestamp(how="end")
fig, ax = plt.subplots(figsize=(13, 7))
history = quarterly.loc[pd.Period("2019Q1", freq="Q"):TRAIN_END, Y]
ax.plot(history.index.to_timestamp(how="end"), history, color="#595959", linewidth=2.2, label="Historical actual")
ax.plot(plot_dates, actual, color="#000000", marker="o", linewidth=2.8, label="Test actual")
required_colors = {
    "Part A structural OLS (all assigned predictors)": "#1f77b4",
    "Part B reduced-form ARMA": "#2ca02c",
    "Part C dynamic regression (all assigned predictors)": "#d62728",
}
for col, color in required_colors.items():
    ax.plot(plot_dates, required_forecasts[col], marker="o", linewidth=2, color=color, label=col)
ax.axvline(TRAIN_END.end_time, color="#333333", linestyle=":", linewidth=1.4)
ax.axvspan(TEST_START.start_time, TEST_END.end_time, color="#f4b183", alpha=.18)
ax.set_title("Required Parts A-C: vehicle sales forecasts")
ax.set_ylabel("Millions of vehicles, SAAR")
ax.set_xlabel("Quarter")
ax.legend(ncol=2, fontsize=8.5)
fig.tight_layout()
plt.show()
"""),
    code(r"""
plt.figure(figsize=(12, 6))
sns.barplot(data=required_errors, x="Period", y="Forecast error (vehicles in period)", hue="Model")
plt.axhline(0, color="black", linewidth=1)
plt.title("Required models: signed forecast error by quarter")
plt.ylabel("Forecast minus actual vehicles")
plt.xlabel("Quarter")
plt.legend(ncol=1, fontsize=8.5)
plt.tight_layout()
plt.show()
"""),
    md(r"""
# Further Inspection

Everything above follows the assignment sequence and uses all assigned predictors. This section deliberately goes beyond the requirements. It asks whether a smaller structural model, a tuned lag structure, a simple seasonal benchmark, known test-period inputs, or monthly frequency changes the conclusions.

## Further Inspection 1: transparent backward selection

Starting from all six assigned predictors, remove the largest HAC p-value above 0.10 and refit until all retained predictors meet the threshold. The complete path is printed rather than jumping directly to the final pair.
"""),
    code(r"""
selection_rows = []
remaining = assignment_x.copy()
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
        "Decision": f"Remove {worst}" if worst_p > .10 and len(remaining) > 1 else "Stop",
        "AIC": fit.aic,
        "Adjusted R-squared": fit.rsquared_adj,
    })
    if worst_p <= .10 or len(remaining) == 1:
        break
    remaining.remove(worst)
    step += 1

selected_x = remaining
selection_trace = pd.DataFrame(selection_rows)
selected_model = fit_hac(train_model, selected_x)
selected_coefficients = coefficient_table(selected_model, "Further Inspection: selected structural model")
selected_growth = pd.Series(
    selected_model.predict(sm.add_constant(predictor_forecasts[selected_x], has_constant="add")), index=test_index
)
selected_forecast = growth_to_level(selected_growth, last_sales_level)

print("Exploratory selected predictors:", ", ".join(selected_x))
display(selection_trace.style.format({"Largest p-value": "{:.4f}", "AIC": "{:.2f}", "Adjusted R-squared": "{:.3f}"}))
display(selected_coefficients.style.format({"Coefficient": "{:.4f}", "HAC standard error": "{:.4f}", "p-value": "{:.4f}"}))
"""),
    md(r"""
## Further Inspection 2: tune the dynamic lag structure

The required Part C model fixes one sales lag and current predictors. Here, p = 1 through 4 and a common predictor lag q = 0 through 2 are compared by BIC using only the exploratory selected predictors.
"""),
    code(r"""
ardl_search_rows = []
best_ardl = None
for p in range(1, 5):
    for q in range(0, 3):
        frame = make_ardl_frame(
            transformed.loc[TRAIN_START:TRAIN_END, [Y] + selected_x], Y, selected_x, p, q
        )
        model = sm.OLS(
            frame[Y], sm.add_constant(frame.drop(columns=Y), has_constant="add")
        ).fit()
        ardl_search_rows.append({
            "Sales lags (p)": p, "Predictor lags (q)": q,
            "AIC": model.aic, "BIC": model.bic, "Adjusted R-squared": model.rsquared_adj,
        })
        if best_ardl is None or model.bic < best_ardl[0]:
            best_ardl = (model.bic, p, q, model)

ardl_search = pd.DataFrame(ardl_search_rows).sort_values("BIC")
_, exploratory_p, exploratory_q, exploratory_ardl = best_ardl
history_selected = transformed.loc[TRAIN_START:TRAIN_END, [Y] + selected_x].dropna()
exploratory_ardl_growth = recursive_ardl_forecast(
    exploratory_ardl, history_selected, predictor_forecasts, Y, selected_x, exploratory_p, exploratory_q
)
exploratory_ardl_forecast = growth_to_level(exploratory_ardl_growth, last_sales_level)
print(f"Exploratory selected dynamic model: ARDL({exploratory_p}, {exploratory_q})")
display(ardl_search.style.format({"AIC": "{:.2f}", "BIC": "{:.2f}", "Adjusted R-squared": "{:.3f}"}))
"""),
    md(r"""
## Further Inspection 3: benchmarks and known-input diagnostic

The seasonal-naive model predicts each quarter with the same quarter one year earlier. The known-input model uses actual test-period values for the exploratory selected predictors. It is **not** a valid real-time assignment forecast; it only diagnoses whether predictor forecasting caused much of the error.
"""),
    code(r"""
seasonal_naive = pd.Series([quarterly.loc[p - 4, Y] for p in test_index], index=test_index)
actual_selected_x = transformed.loc[TEST_START:TEST_END, selected_x]
known_growth = pd.Series(
    selected_model.predict(sm.add_constant(actual_selected_x, has_constant="add")), index=test_index
)
known_input_forecast = growth_to_level(known_growth, last_sales_level)

exploration_forecasts = pd.DataFrame({
    "Actual": actual,
    "Selected structural model": selected_forecast,
    "Tuned dynamic model": exploratory_ardl_forecast,
    "Seasonal naive": seasonal_naive,
    "Known-input diagnostic only": known_input_forecast,
})
exploration_metrics, exploration_errors = evaluate_forecasts(exploration_forecasts)
display(exploration_metrics.style.format({
    "RMSE (million vehicles, SAAR)": "{:.3f}", "MAE (million vehicles, SAAR)": "{:.3f}",
    "Mean absolute period error (vehicles)": "{:,.0f}", "Bias (vehicles per period)": "{:,.0f}",
}))
"""),
    md(r"""
## Further Inspection 4: monthly-frequency sensitivity

The assignment suggests trying monthly frequency if time permits. Daily and monthly series are averaged by calendar month. The quarterly house-price index is carried forward within the quarter because no true monthly observation exists. This provides more observations and a finer forecast path, but the carried-forward housing value is a tradeoff and does not create new housing information.
"""),
    code(r"""
monthly_index = pd.period_range("1976-01", "2025-06", freq="M")
monthly = pd.DataFrame(index=monthly_index)
for name, s in raw.items():
    grouped = s.groupby(s.index.to_period("M")).mean().reindex(monthly_index)
    if name == "House price index":
        grouped = grouped.ffill()
    monthly[name] = grouped
monthly = monthly.loc[pd.Period("1976-04", "M"):pd.Period("2025-06", "M")].dropna()

monthly_tx = pd.DataFrame(index=monthly.index)
for col in log_diff_cols:
    monthly_tx[col] = np.log(monthly[col]).diff()
for col in rate_diff_cols:
    monthly_tx[col] = monthly[col].diff()

m_train_start, m_train_end = pd.Period("1976-04", "M"), pd.Period("2024-06", "M")
m_test_start, m_test_end = pd.Period("2024-07", "M"), pd.Period("2025-06", "M")
m_train = monthly_tx.loc[m_train_start:m_train_end, [Y] + assignment_x].dropna()
m_full_model = fit_hac(m_train, assignment_x)
m_test_index = monthly.loc[m_test_start:m_test_end].index
m_predictor_forecasts = pd.DataFrame(index=m_test_index)
m_order_rows = []
for col in assignment_x:
    order, model, candidates = select_arima(m_train[col], d_values=(0,))
    m_predictor_forecasts[col] = np.asarray(model.forecast(len(m_test_index)))
    m_order_rows.append({"Predictor": col, "Monthly ARMA order": f"ARMA({order[0]},{order[2]})", "AIC": model.aic})

m_growth = pd.Series(
    m_full_model.predict(sm.add_constant(m_predictor_forecasts, has_constant="add")), index=m_test_index
)
m_forecast = growth_to_level(m_growth, monthly.loc[m_train_end, Y])
m_actual = monthly.loc[m_test_start:m_test_end, Y]
monthly_forecasts = pd.DataFrame({"Actual": m_actual, "Monthly structural OLS": m_forecast})
monthly_metrics, monthly_errors = evaluate_forecasts(monthly_forecasts, periods_per_year=12)

display(pd.DataFrame(m_order_rows).style.format({"AIC": "{:.2f}"}))
display(monthly_metrics.style.format({
    "RMSE (million vehicles, SAAR)": "{:.3f}", "MAE (million vehicles, SAAR)": "{:.3f}",
    "Mean absolute period error (vehicles)": "{:,.0f}", "Bias (vehicles per period)": "{:,.0f}",
}))

plt.figure(figsize=(12, 5))
plt.plot(m_actual.index.to_timestamp(how="end"), m_actual, marker="o", color="black", label="Monthly actual")
plt.plot(m_forecast.index.to_timestamp(how="end"), m_forecast, marker="o", color="#7030a0", label="Monthly structural forecast")
plt.title("Further Inspection: monthly-frequency sensitivity")
plt.ylabel("Millions of vehicles, SAAR")
plt.xlabel("Month")
plt.legend()
plt.tight_layout()
plt.show()
"""),
    md(r"""
# Conclusions

The required Parts A-C answer the assignment directly. The exploratory results are supplementary and should not be confused with the required specifications. The next cell prints both sets of conclusions from the estimated results.
"""),
    code(r"""
best_required = required_metrics.iloc[0]
best_exploration = exploration_metrics.iloc[0]
monthly_result = monthly_metrics.iloc[0]

print("REQUIRED ASSIGNMENT RESULTS")
print(f"Best required model: {best_required['Model']}")
print(f"Required-model RMSE: {best_required['RMSE (million vehicles, SAAR)']:.3f} million vehicles SAAR")
print(f"Mean absolute quarterly error: {best_required['Mean absolute period error (vehicles)']:,.0f} vehicles")
print(f"Significant Part A predictors at 10%: {', '.join(significant_x)}")
print(f"Required Part B order: ARMA({sales_order[0]},{sales_order[2]})")

print("\nFURTHER INSPECTION")
print(f"Backward selection retained: {', '.join(selected_x)}")
print(f"Exploratory tuned dynamic order: ARDL({exploratory_p},{exploratory_q})")
print(f"Best exploratory benchmark/model: {best_exploration['Model']} with RMSE {best_exploration['RMSE (million vehicles, SAAR)']:.3f}")
print(f"Monthly structural RMSE: {monthly_result['RMSE (million vehicles, SAAR)']:.3f} million vehicles SAAR")

print("\nRequired model comparison:")
for _, row in required_metrics.iterrows():
    print(f"- {row['Model']}: RMSE {row['RMSE (million vehicles, SAAR)']:.3f}; "
          f"mean absolute quarterly error {row['Mean absolute period error (vehicles)']:,.0f} vehicles; "
          f"bias {row['Bias (vehicles per period)']:,.0f} vehicles.")
"""),
    md(r"""
## Save reproducibility outputs

The notebook retains all tables and charts. Compact files are also written to the Assignment 4 working directory so the executive summary, tracker, and review memo use the exact same results.
"""),
    code(r"""
work_dir = assignment_dir / "work"
work_dir.mkdir(exist_ok=True)
quarterly.to_csv(work_dir / "fred_quarterly.csv")
required_forecasts.to_csv(work_dir / "required_forecasts.csv")
required_metrics.to_csv(work_dir / "required_metrics.csv", index=False)
required_errors.to_csv(work_dir / "required_errors.csv", index=False)
full_coefficients.to_csv(work_dir / "part_a_coefficients.csv", index=False)
part_c_coefficients.to_csv(work_dir / "part_c_coefficients.csv", index=False)
coefficient_comparison.to_csv(work_dir / "coefficient_comparison.csv", index=False)
predictor_orders.to_csv(work_dir / "predictor_orders.csv", index=False)
sales_candidates.to_csv(work_dir / "sales_arma_candidates.csv", index=False)
selection_trace.to_csv(work_dir / "selection_trace.csv", index=False)
exploration_forecasts.to_csv(work_dir / "exploration_forecasts.csv")
exploration_metrics.to_csv(work_dir / "exploration_metrics.csv", index=False)
ardl_search.to_csv(work_dir / "exploratory_ardl_search.csv", index=False)
monthly_forecasts.to_csv(work_dir / "monthly_forecasts.csv")
monthly_metrics.to_csv(work_dir / "monthly_metrics.csv", index=False)
stationarity_table.to_csv(work_dir / "stationarity_tests.csv", index=False)

summary_payload = {
    "assignment_predictors": assignment_x,
    "significant_part_a_predictors": significant_x,
    "part_b_order": list(sales_order),
    "best_required_model": best_required["Model"],
    "best_required_rmse": float(best_required["RMSE (million vehicles, SAAR)"]),
    "best_required_mae_vehicles": float(best_required["Mean absolute period error (vehicles)"]),
    "required_metrics": required_metrics.to_dict(orient="records"),
    "selected_predictors_further_inspection": selected_x,
    "exploratory_ardl_p": int(exploratory_p),
    "exploratory_ardl_q": int(exploratory_q),
    "exploration_metrics": exploration_metrics.to_dict(orient="records"),
    "monthly_metrics": monthly_metrics.to_dict(orient="records"),
}
(work_dir / "summary.json").write_text(json.dumps(summary_payload, indent=2))
print("Required and exploratory outputs saved separately.")
"""),
])

nbf.write(nb, path)
print(path)
