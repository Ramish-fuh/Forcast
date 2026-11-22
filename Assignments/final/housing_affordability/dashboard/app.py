"""Interactive housing-affordability forecasting laboratory."""

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
PANEL = ROOT / "data" / "processed" / "housing_affordability_panel.csv"
METRICS = ROOT / "results" / "model_metrics.csv"
PREDICTIONS = ROOT / "results" / "rolling_predictions.csv"
FORECASTS = ROOT / "results" / "final_forecasts.csv"
FOCUS_MODELS = ["Persistence", "Theta", "ARIMA", "Forecast ensemble"]

st.set_page_config(page_title="Housing Affordability Lab", page_icon="🏠", layout="wide")

# Streamlit renders select boxes with an internal text field. These controls are
# finite-choice menus, so prevent the text field from taking mouse focus while
# preserving normal menu clicks and option selection.
st.html(
    """
    <style>
    input[role="combobox"] {
      pointer-events: none !important;
      caret-color: transparent !important;
      user-select: none !important;
    }
    </style>
    """
)


@st.cache_data
def load_data():
    panel = pd.read_csv(PANEL, parse_dates=["date"])
    metrics = pd.read_csv(METRICS)
    predictions = pd.read_csv(PREDICTIONS, parse_dates=["origin_date", "target_date"])
    forecasts = pd.read_csv(FORECASTS, parse_dates=["origin_date"])
    return panel, metrics, predictions, forecasts


def payment(price: float, down: float, rate: float, years: int = 30) -> float:
    principal = price * (1 - down)
    monthly_rate = rate / 100 / 12
    periods = years * 12
    if abs(monthly_rate) < 1e-12:
        return principal / periods
    return principal * monthly_rate * (1 + monthly_rate) ** periods / ((1 + monthly_rate) ** periods - 1)


def burden(price: float, down: float, rate: float, income: float) -> float:
    return 100 * payment(price, down, rate) / (income / 12)


def click_choice(label: str, options: list[str], key: str, default: str, note: str | None = None) -> str:
    """Standard compact dropdown restricted to the supplied options."""
    if key not in st.session_state or st.session_state[key] not in options:
        st.session_state[key] = default if default in options else options[0]
    return st.selectbox(label, options, key=key, help=note)


panel, metrics, predictions, forecasts = load_data()
geographies = ["United States"] + sorted(g for g in panel["geography"].unique() if g != "United States")

# Keep the analysis and comparison locations mutually exclusive in both menus.
if "primary_location" not in st.session_state or st.session_state.primary_location not in geographies:
    st.session_state.primary_location = "United States"
if "comparison_location" not in st.session_state or st.session_state.comparison_location not in geographies:
    st.session_state.comparison_location = "Atlanta, GA" if "Atlanta, GA" in geographies else geographies[1]
if st.session_state.primary_location == st.session_state.comparison_location:
    st.session_state.comparison_location = next(g for g in geographies if g != st.session_state.primary_location)

st.title("Housing Affordability Forecasting Lab")
st.caption("Explore historical pressure, compare forecasting models, and test mortgage-rate and home-price scenarios")

with st.sidebar:
    st.header("Market selection")
    primary_choices = [g for g in geographies if g != st.session_state.comparison_location]
    if st.session_state.primary_location not in primary_choices:
        st.session_state.primary_location = primary_choices[0]
    geography = click_choice(
        "Analysis location",
        primary_choices,
        "primary_location",
        st.session_state.primary_location,
        "Select United States for the national outlook or choose a metro for a local analysis.",
    )
    comparison_choices = [g for g in geographies if g != geography]
    if st.session_state.comparison_location not in comparison_choices:
        st.session_state.comparison_location = comparison_choices[0]
    comparison = click_choice(
        "Comparison benchmark",
        comparison_choices,
        "comparison_location",
        st.session_state.comparison_location,
        "The analysis location is excluded so the two selections cannot be identical.",
    )
    st.caption("United States provides the national benchmark. Select a metro as the analysis location when the focus is local.")

selected = panel[panel["geography"] == geography].dropna(subset=["affordability_burden"]).sort_values("date")
compare = panel[panel["geography"] == comparison].dropna(subset=["affordability_burden"]).sort_values("date")
latest = selected.iloc[-1]
previous_year = selected[selected["date"] <= latest["date"] - pd.DateOffset(months=12)].iloc[-1]

market_models = set(forecasts[forecasts["geography"] == geography]["model"].unique())
available_models_all = [model for model in FOCUS_MODELS if model in market_models]
default_model = "ARIMA" if "ARIMA" in available_models_all else available_models_all[0]
with st.sidebar:
    st.divider()
    with st.expander("Forecast controls", expanded=True):
        horizon = st.select_slider(
            "Forecast horizon",
            [3, 6, 12],
            value=6,
            format_func=lambda x: f"{x} months",
            key="global-horizon",
            help="Changes the forecast target, model ranking, forecast chart, and backtest results. It does not change historical data or the scenario calculator.",
        )
        selected_model = click_choice(
            "Model shown",
            available_models_all,
            "global-model",
            default_model,
            "One model is used consistently in the forecast, backtest, and validation results.",
        )
    with st.expander("Scenario controls", expanded=True):
        down = st.slider("Down payment", 0, 50, 20, 5, key="global-down") / 100
        rate = st.slider("Mortgage rate", 2.0, 12.0, float(round(latest["mortgage_rate"], 1)), 0.1, key="global-rate")
        price_change = st.slider("Home-price change", -25, 25, 0, 1, key="global-price") / 100
        income_change = st.slider("Income change", -15, 20, 0, 1, key="global-income") / 100
    st.caption("These controls remain available while you move between the six analysis workspaces.")

# Calculate the visible impact of every control before rendering the tabs so that
# users receive immediate feedback regardless of which workspace is open.
base_burden = burden(latest["home_value"], down, latest["mortgage_rate"], latest["local_income"])
price_burden = burden(latest["home_value"] * (1 + price_change), down, latest["mortgage_rate"], latest["local_income"])
rate_burden = burden(latest["home_value"] * (1 + price_change), down, rate, latest["local_income"])
final_burden = burden(latest["home_value"] * (1 + price_change), down, rate, latest["local_income"] * (1 + income_change))
scenario_payment = payment(latest["home_value"] * (1 + price_change), down, rate)
selected_forecasts = forecasts[
    (forecasts["geography"] == geography)
    & (forecasts["horizon"] == horizon)
    & (forecasts["model"] == selected_model)
].copy()
if selected_forecasts.empty:
    forecast_model, forecast_value = selected_model, np.nan
    forecast_target = None
else:
    forecast_model = selected_model
    forecast_value = selected_forecasts["forecast_burden"].iloc[0]
    forecast_target = pd.Timestamp(selected_forecasts["origin_date"].max()) + pd.DateOffset(months=horizon)

st.subheader("Live control impact")
live1, live2, live3, live4 = st.columns(4)
live1.metric("Observed current burden", f"{latest['affordability_burden']:.2f}%")
live2.metric(
    f"{selected_model} forecast",
    "N/A" if pd.isna(forecast_value) else f"{forecast_value:.2f}%",
    None if pd.isna(forecast_value) else f"{forecast_value-latest['affordability_burden']:+.2f} pp",
)
live3.metric("Forecast horizon", f"{horizon} months")
live4.metric(
    "Scenario burden",
    f"{final_burden:.1f}%",
    f"${scenario_payment:,.0f}/mo · {final_burden-base_burden:+.1f} pp",
)
if forecast_target is None:
    st.info(f"No {horizon}-month {selected_model} forecast is available for this market.")
else:
    st.info(
        f"**{selected_model} · {horizon}-month outlook through {forecast_target:%B %Y}:** "
        f"forecast burden **{forecast_value:.2f}%** "
        f"({forecast_value-latest['affordability_burden']:+.2f} percentage points versus the current burden)."
    )
st.caption("The forecast horizon changes forecast targets and validation results only. Scenario controls change the affordability calculator; market history remains observed data.")

tabs = st.tabs(["Market overview", "Forecast laboratory", "Scenario laboratory", "Metro explorer", "Drivers and data", "About project"])

with tabs[0]:
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Typical home value", f"${latest['home_value']:,.0f}", f"{latest['home_value']/previous_year['home_value']-1:+.1%} YoY")
    c2.metric("Payment burden", f"{latest['affordability_burden']:.1f}%", f"{latest['affordability_burden']-previous_year['affordability_burden']:+.1f} pp YoY")
    c3.metric("Mortgage rate", f"{latest['mortgage_rate']:.2f}%", f"{latest['mortgage_rate']-previous_year['mortgage_rate']:+.2f} pp YoY")
    c4.metric("Estimated income", f"${latest['local_income']:,.0f}", f"{latest['local_income']/previous_year['local_income']-1:+.1%} YoY")
    inventory_text = "N/A" if pd.isna(latest.get("for_sale_inventory")) else f"{latest['for_sale_inventory']:,.0f}"
    inventory_delta = None if pd.isna(latest.get("inventory_growth_12m")) else f"{latest['inventory_growth_12m']:+.1f}% YoY"
    c5.metric("For-sale inventory", inventory_text, inventory_delta)

    metric_options = {
        "Payment burden (%)": "affordability_burden",
        "Typical home value ($)": "home_value",
        "Rent index ($)": "rent_index",
        "For-sale inventory": "for_sale_inventory",
        "Home-value growth (%)": "home_value_growth_12m",
        "Rent growth (%)": "rent_growth_12m",
    }
    metric_label = click_choice("History measure", list(metric_options), "history-measure", "Payment burden (%)")
    metric_col = metric_options[metric_label]
    history = panel[panel["geography"].isin([geography, comparison])].dropna(subset=[metric_col])
    fig = px.line(history, x="date", y=metric_col, color="geography",
                  labels={metric_col: metric_label, "date": "", "geography": "Location"},
                  title=f"{metric_label}: {geography} compared with {comparison}")
    fig.update_layout(hovermode="x unified", legend_orientation="h", legend_y=1.12, height=470)
    st.plotly_chart(fig, width="stretch", key=f"history-{geography}-{comparison}-{metric_col}")

    st.subheader("What changed the payment burden?")
    annual = selected.set_index("date")[["home_value", "mortgage_rate", "local_income"]].resample("YS").last().dropna()
    annual["home_value_index"] = 100 * annual["home_value"] / annual["home_value"].iloc[0]
    annual["income_index"] = 100 * annual["local_income"] / annual["local_income"].iloc[0]
    annual["rate_index"] = 100 * annual["mortgage_rate"] / annual["mortgage_rate"].iloc[0]
    indexed = annual.reset_index().melt("date", value_vars=["home_value_index", "income_index", "rate_index"], var_name="Driver", value_name="Index")
    indexed["Driver"] = indexed["Driver"].map({"home_value_index": "Home value", "income_index": "Income", "rate_index": "Mortgage rate"})
    driver_fig = px.line(indexed, x="date", y="Index", color="Driver", markers=True,
                         title=f"Indexed drivers in {geography} (first available year = 100)")
    driver_fig.update_layout(height=400, hovermode="x unified", legend_orientation="h", legend_y=1.12)
    st.plotly_chart(driver_fig, width="stretch")

with tabs[1]:
    st.subheader("Forecast and validation")
    available_models = sorted(forecasts[(forecasts["geography"] == geography) & (forecasts["horizon"] == horizon)]["model"].unique())
    st.caption(f"{selected_model} · {geography} · {horizon}-month forecast horizon")

    f = forecasts[(forecasts["geography"] == geography) & (forecasts["horizon"] == horizon) & (forecasts["model"] == selected_model)].copy()
    if f.empty:
        st.warning("No forecast is available for this market, model, and horizon.")
    else:
        origin_date = pd.Timestamp(f["origin_date"].iloc[0])
        target_date = origin_date + pd.DateOffset(months=horizon)
        history_window = selected[selected["date"] >= origin_date - pd.DateOffset(months=24)][["date", "affordability_burden"]]
        forecast_fig = go.Figure()
        forecast_fig.add_trace(go.Scatter(
            x=history_window["date"], y=history_window["affordability_burden"],
            mode="lines", name="Observed burden", line={"color": "#718096", "width": 2},
        ))
        forecast_fig.add_trace(go.Scatter(
            x=[origin_date, target_date],
            y=[float(f["current_burden"].iloc[0]), float(f["forecast_burden"].iloc[0])],
            mode="lines+markers", name=f"{selected_model} forecast",
            line={"color": "#C84B5A", "width": 3, "dash": "dash"}, marker={"size": 9},
        ))
        forecast_fig.update_layout(
            title=f"Observed burden and {selected_model} outlook",
            xaxis_title="", yaxis_title="Payment burden (%)", height=430,
            hovermode="x unified", legend_orientation="h", legend_y=1.12,
        )
        st.plotly_chart(forecast_fig, width="stretch")

        left, right = st.columns([1.5, 1])
        with left:
            p = predictions[(predictions["geography"] == geography) & (predictions["horizon"] == horizon) & (predictions["model"] == selected_model)].sort_values("target_date")
            back = pd.concat([
                p[["target_date", "actual"]].rename(columns={"target_date": "date", "actual": "Burden"}).assign(Series="Actual"),
                p[["target_date", "prediction"]].rename(columns={"target_date": "date", "prediction": "Burden"}).assign(Series=selected_model),
            ])
            back_fig = px.line(back, x="date", y="Burden", color="Series", markers=True,
                               title=f"Rolling backtest: {selected_model}", labels={"Burden": "Payment burden (%)", "date": ""})
            back_fig.update_layout(height=430, hovermode="x unified")
            st.plotly_chart(back_fig, width="stretch")
        with right:
            score = metrics[(metrics["geography"] == geography) & (metrics["horizon"] == horizon) & (metrics["model"] == selected_model)]
            if not score.empty:
                score = score.iloc[0]
                st.markdown("#### Validation summary")
                st.metric("RMSE", f"{score['RMSE']:.2f} pp")
                st.metric("MAE", f"{score['MAE']:.2f} pp")
                st.metric("MAPE", f"{score['MAPE']:.1f}%")
                st.metric("Directional accuracy", f"{score['directional_accuracy']:.0%}")

    with st.expander("Compare the four models"):
        leaderboard = metrics[
            (metrics["geography"] == geography)
            & (metrics["horizon"] == horizon)
            & (metrics["model"].isin(FOCUS_MODELS))
        ].sort_values("RMSE").copy()
        leaderboard["Rank"] = np.arange(1, len(leaderboard) + 1)
        styled = leaderboard[["Rank", "model", "RMSE", "MAE", "MAPE", "directional_accuracy"]].rename(columns={"model": "Model", "directional_accuracy": "Direction"})
        st.dataframe(styled.style.format({"RMSE": "{:.2f}", "MAE": "{:.2f}", "MAPE": "{:.1f}%", "Direction": "{:.0%}"}),
                     hide_index=True, width="stretch")

with tabs[2]:
    st.subheader("Mortgage and affordability scenario laboratory")
    st.caption("Use the always-visible sidebar controls to change the down payment, mortgage rate, home price, and income assumptions.")

    s1, s2, s3 = st.columns(3)
    s1.metric("Scenario monthly payment", f"${scenario_payment:,.0f}")
    s2.metric("Scenario payment burden", f"{final_burden:.1f}%", f"{final_burden-base_burden:+.1f} pp")
    s3.metric("Estimated annual income", f"${latest['local_income']*(1+income_change):,.0f}")

    waterfall = go.Figure(go.Waterfall(
        orientation="v", measure=["absolute", "relative", "relative", "relative", "total"],
        x=["Current", "Home price", "Mortgage rate", "Income", "Scenario"],
        y=[base_burden, price_burden-base_burden, rate_burden-price_burden, final_burden-rate_burden, final_burden],
        text=[f"{base_burden:.1f}%", f"{price_burden-base_burden:+.1f}", f"{rate_burden-price_burden:+.1f}", f"{final_burden-rate_burden:+.1f}", f"{final_burden:.1f}%"],
        textposition="outside", connector={"line": {"color": "gray"}},
    ))
    waterfall.update_layout(title=f"Scenario decomposition for {geography}", yaxis_title="Payment burden (%)", height=430)
    st.plotly_chart(waterfall, width="stretch")

    rates = np.round(np.linspace(max(2.0, rate - 2), min(12.0, rate + 2), 9), 2)
    prices = np.linspace(-0.15, 0.15, 9)
    matrix = np.array([[burden(latest["home_value"] * (1 + pc), down, rr, latest["local_income"] * (1 + income_change)) for pc in prices] for rr in rates])
    sensitivity = px.imshow(matrix, x=[f"{x:+.0%}" for x in prices], y=[f"{x:.1f}%" for x in rates], text_auto=".1f", aspect="auto",
                            color_continuous_scale="YlOrRd", labels={"x": "Home-price change", "y": "Mortgage rate", "color": "Burden (%)"},
                            title="Rate and price sensitivity matrix")
    sensitivity.update_layout(height=520)
    st.plotly_chart(sensitivity, width="stretch")
    st.info("This market-level calculator excludes taxes, insurance, maintenance, mortgage insurance, closing costs, and household debt. It is not a mortgage approval or personal financial recommendation.")

with tabs[3]:
    st.subheader("Metro affordability explorer")
    latest_all = panel.dropna(subset=["affordability_burden"]).sort_values("date").groupby("geography").tail(1).copy()
    rank_fig = px.bar(latest_all.sort_values("affordability_burden"), x="affordability_burden", y="geography", orientation="h",
                      color="affordability_burden", color_continuous_scale="RdYlGn_r", text_auto=".1f",
                      labels={"affordability_burden": "Payment burden (%)", "geography": ""}, title="Latest payment burden by market")
    rank_fig.update_layout(height=520, yaxis={"categoryorder": "total ascending"}, coloraxis_showscale=False)
    st.plotly_chart(rank_fig, width="stretch")

    scatter = px.scatter(latest_all, x="local_income", y="home_value", size="affordability_burden", color="affordability_burden",
                         hover_name="geography", text="geography", color_continuous_scale="RdYlGn_r",
                         labels={"local_income": "Estimated median household income ($)", "home_value": "Typical home value ($)", "affordability_burden": "Burden (%)"},
                         title="Home values, income, and payment burden")
    scatter.update_traces(textposition="top center")
    scatter.update_layout(height=560)
    st.plotly_chart(scatter, width="stretch")

    # Mortgage rates are national in this data set, so repeating the same value
    # for every metro adds no useful cross-market information.
    table_cols = ["geography", "home_value", "local_income", "affordability_burden", "rent_growth_12m", "inventory_growth_12m"]
    metro_table = latest_all[table_cols].sort_values("affordability_burden")
    st.dataframe(metro_table.style.format({"home_value": "${:,.0f}", "local_income": "${:,.0f}", "affordability_burden": "{:.1f}%", "rent_growth_12m": "{:+.1f}%", "inventory_growth_12m": "{:+.1f}%"}, na_rep="N/A"),
                 hide_index=True, width="stretch")

with tabs[4]:
    st.subheader("Drivers, correlations, and data coverage")
    driver_labels = {
        "affordability_burden": "Payment burden", "home_value_growth_12m": "Home-value growth",
        "rent_growth_12m": "Rent growth", "inventory_growth_12m": "Inventory growth",
        "mortgage_rate": "Mortgage rate", "treasury_10y": "10-year Treasury",
        "consumer_sentiment": "Consumer sentiment", "unemployment_rate": "Unemployment",
        "permits_growth_12m": "Permit growth", "months_supply": "New-home supply",
        "inflation_12m": "Inflation", "income_growth_12m": "Household-income growth",
        "payroll_growth_12m": "Payroll growth", "real_income_growth_12m": "Real-income growth",
        "credit_spread": "BAA credit spread",
    }
    corr_cols = [c for c in driver_labels if c in selected.columns]
    corr = selected[corr_cols].corr().rename(index=driver_labels, columns=driver_labels)
    corr_fig = px.imshow(corr, text_auto=".2f", aspect="auto", color_continuous_scale="RdBu_r", zmin=-1, zmax=1,
                         title=f"Correlation map for {geography}")
    corr_fig.update_layout(height=720)
    st.plotly_chart(corr_fig, width="stretch")

    coverage_start = panel["date"].min()
    coverage_end = panel["date"].max()
    observations_per_market = panel.groupby("geography").size().iloc[0]
    st.caption(
        f"Shared data coverage: {coverage_start:%B %Y}–{coverage_end:%B %Y} · "
        f"{observations_per_market:,} monthly observations per market."
    )

    with st.expander("Model and validation details", expanded=True):
        st.markdown("""
        **Persistence:** carries the latest burden forward as the no-change benchmark.  
        **Theta:** combines a long-run trend with short-run dynamics and 12-month seasonality.  
        **ARIMA:** uses first differencing, short-run autoregression, forecast errors, and annual seasonality.  
        **Forecast ensemble:** averages four prespecified statistical component forecasts to reduce dependence on one specification.  

        I use rolling chronological forecast origins at 3, 6, and 12 months. At each origin, supervised models train only on outcomes already observed by that date. I compare RMSE, MAE, MAPE, bias, and directional accuracy.
        """)
    with st.expander("Data sources and limitations"):
        st.markdown("""
        - Zillow Research: typical home values, observed rents, and for-sale inventory.
        - FRED: mortgage rates, Treasury yields, consumer sentiment, unemployment, payrolls, construction, inflation, disposable income, credit spreads, and household income.
        - U.S. Census ACS: 2024 metropolitan median household-income anchors.

        Metro income histories use a fixed 2024 ACS relative-income anchor extended with national income growth. Economic series use the latest data vintage. Correlation does not establish causality.
        """)

with tabs[5]:
    st.subheader("About this project")
    st.markdown("""
    This project examines how housing costs, household income, mortgage rates, and broader economic conditions combine to shape U.S. housing affordability. I define affordability as the estimated monthly principal-and-interest payment on a typical home, using a 20% down payment and a 30-year mortgage, divided by estimated monthly household income. The main outcome is therefore a **payment burden percentage**: the share of income required for the modeled mortgage payment.

    The dashboard has two complementary purposes. First, it forecasts the market-level payment burden 3, 6, and 12 months ahead. Second, it lets me change mortgage, price, income, and down-payment assumptions to understand how affordability could respond under alternative scenarios. The forecasts are model estimates; the scenario calculator is a transparent “what-if” exercise rather than a statistical forecast.
    """)

    st.markdown("#### How I completed the analysis")
    process1, process2, process3, process4 = st.columns(4)
    process1.markdown("**1. Build the panel**\n\nI aligned monthly housing, interest-rate, labor-market, inflation, income, sentiment, credit, and construction series by date and geography.")
    process2.markdown("**2. Engineer variables**\n\nI calculated the mortgage payment burden, year-over-year growth rates, rate spreads, lags, and location-specific income estimates.")
    process3.markdown("**3. Fit and validate**\n\nI estimated baseline, statistical, regression, machine-learning, and ensemble models using rolling chronological forecast origins.")
    process4.markdown("**4. Compare and explain**\n\nI ranked models with out-of-sample errors, examined drivers and correlations, and translated results into interactive forecasts and scenarios.")

    model_col, validation_col = st.columns(2)
    with model_col:
        st.markdown("#### Models considered")
        st.markdown("""
        The dashboard compares four models selected for their strong rolling out-of-sample performance and complementary behavior:

        - **Persistence:** the demanding no-change benchmark and the strongest average RMSE performer.
        - **Theta:** nearly matches persistence while providing useful directional information.
        - **ARIMA:** the strongest six-month model for the United States and a consistent top performer overall.
        - **Forecast ensemble:** combines four statistical component forecasts to reduce specification risk.
        """)
    with validation_col:
        st.markdown("#### How model performance is judged")
        st.markdown("""
        I use rolling, chronological backtests rather than random train/test splits. Each forecast origin uses only information that would have been available at that time, which limits look-ahead bias.

        - **RMSE:** emphasizes larger misses; lower is better.
        - **MAE:** the average absolute miss in percentage points; lower is better.
        - **MAPE:** average error relative to the actual burden; lower is better, but it can be unstable near zero.
        - **Bias:** shows whether forecasts tend to be systematically too high or too low; values near zero are preferred.
        - **Directional accuracy:** the share of occasions when the model correctly predicts whether burden rises or falls; higher is better.
        """)

    st.markdown("#### Training and validation window")
    st.markdown("""
    The monthly modeling sample runs from **January 2010 through September 2026**. I use expanding-window, rolling chronological validation rather than one random train/test split. The first forecast origin is October 2020, so the initial time-series training window is January 2010–October 2020. The training window then expands at three-month intervals. At every origin, the model uses only information available by that date.

    | Forecast horizon | Forecast origins | Out-of-sample test targets | Forecast origins tested |
    |---|---|---|---:|
    | 3 months | Oct 2020–Apr 2026 | Jan 2021–Jul 2026 | 23 |
    | 6 months | Oct 2020–Jan 2026 | Apr 2021–Jul 2026 | 22 |
    | 12 months | Oct 2020–Jul 2025 | Oct 2021–Jul 2026 | 20 |

    After validation, I refit each final model using all observations available through **September 2026**. Those fitted models produce the December 2026, March 2027, and September 2027 forecasts shown for the 3-, 6-, and 12-month horizons.
    """)

    st.markdown("#### Model equations and specifications")
    st.markdown(r"""
    Every model forecasts the payment burden $B_t=100(M_t/(Y_t/12))$, where $Y_t$ is annual household income and
    $M_t=L_t\frac{r_t(1+r_t)^{360}}{(1+r_t)^{360}-1}$ is the monthly principal-and-interest payment on
    $L_t=0.80P_t$. Here, $P_t$ is the typical home value and $r_t$ is the annual mortgage rate divided by 12.
    """)
    equation_model = click_choice(
        "Choose a model equation",
        FOCUS_MODELS,
        "equation-model",
        "ARIMA",
    )
    equation_text = {
        "Persistence": r"""**Equation:** $\widehat B_{t+h\mid t}=B_t$.  
        The most recent burden is carried forward unchanged. It is the simplest benchmark.""",
        "ARIMA": r"""**Specification:** $ARIMA(1,1,1)(1,0,0)_{12}$.  
        $(1-\phi L)(1-\Phi L^{12})(1-L)B_t=(1+\theta L)\varepsilon_t$. The model combines first differencing, one-month autoregression, a moving-average error term, and annual seasonality.""",
        "Theta": r"""**Core transformation:** $Z_t(\theta)=\theta B_t+(1-\theta)(a+bt)$.  
        The implementation deseasonalizes at period 12, forecasts the Theta components, combines them, and restores seasonality.""",
        "Forecast ensemble": r"""**Equation:** $\widehat B^{ens}_{t+h}=\frac{1}{4}\sum_{j=1}^{4}\widehat B^{(j)}_{t+h}$.  
        This is a prespecified equal-weight average of four statistical component forecasts, so it does not tune weights on the evaluation period.""",
    }
    st.info(equation_text[equation_model])

    st.markdown("#### Variables used or considered")
    variables = pd.DataFrame([
        ("Target", "Payment burden", "Estimated principal-and-interest payment as a percentage of monthly household income."),
        ("Housing", "Typical home value; home-value growth", "Captures the purchase price and its recent momentum."),
        ("Housing", "Rent index; rent growth", "Provides a view of rental-market pressure and the alternative cost of housing."),
        ("Housing supply", "For-sale inventory; inventory growth", "Measures the availability and recent change in homes listed for sale."),
        ("Housing supply", "Building permits; permit growth; months of new-home supply", "Represents construction activity and the balance between new-home supply and demand."),
        ("Interest rates", "30-year mortgage rate; 10-year Treasury yield", "Measures borrowing costs and the longer-term risk-free rate that helps anchor mortgages."),
        ("Credit", "BAA corporate credit spread", "Provides a broad measure of credit-market risk and financing conditions."),
        ("Households", "Local income; household-income growth; real-income growth", "Measures purchasing power and whether income is keeping pace with prices."),
        ("Labor market", "Unemployment rate; payroll growth", "Captures labor-market strength and household income security."),
        ("Macro conditions", "Inflation; consumer sentiment", "Represents purchasing-power pressure and households' outlook on economic conditions."),
        ("Model history", "Lagged burden and lagged predictors", "Lets the models use information available before the forecast origin without using future data."),
    ], columns=["Group", "Variable", "Role in the analysis"])
    st.dataframe(variables, hide_index=True, width="stretch")

    st.markdown("#### How to interpret the dashboard")
    interpret1, interpret2 = st.columns(2)
    with interpret1:
        st.markdown("""
        **Forecast results**

        - A forecast burden of **27%** means the modeled principal-and-interest payment would equal about 27% of estimated monthly household income.
        - Compare the forecast with the current burden and read changes in **percentage points**, not percent. A move from 25% to 27% is a 2-percentage-point increase.
        - The lowest backtest RMSE identifies the most accurate model for the selected location and horizon among the models tested; it does not guarantee the smallest future error.
        - Agreement across several models increases confidence in the direction, while a wide spread signals model uncertainty.
        """)
    with interpret2:
        st.markdown("""
        **Scenarios and relationships**

        - Scenario controls change assumptions directly. They answer “what would the burden be if these inputs changed?” and do not estimate the probability of that scenario.
        - The waterfall separates the effects of home price, mortgage rate, and income changes. Positive bars worsen the burden; negative bars improve it.
        - Correlations range from −1 to +1. Values near either endpoint indicate a strong historical relationship, but **correlation does not prove causation**.
        - Metro comparisons describe market-level conditions and are not mortgage-approval estimates for an individual household.
        """)

    st.info("Scope note: the payment calculation excludes property taxes, homeowners insurance, maintenance, mortgage insurance, closing costs, and other household debts. Results should be interpreted as comparative market evidence, not personal financial advice.")

