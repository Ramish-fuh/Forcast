"""Build the modeling dataset, run rolling validation, and save final forecasts."""

from __future__ import annotations

import json
import os
import re
import sys
import warnings
from difflib import SequenceMatcher
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/final_housing_mpl")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.ensemble import ExtraTreesRegressor, GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import ElasticNet, Ridge
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.forecasting.theta import ThetaModel
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.statespace.structural import UnobservedComponents

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import (  # noqa: E402
    DOWN_PAYMENT,
    FIGURES,
    FRED_SERIES,
    HORIZONS,
    METROS,
    MORTGAGE_TERM_YEARS,
    PROCESSED,
    RAW,
    RESULTS,
)

warnings.filterwarnings("ignore")
FEATURES = [
    "burden_lag1",
    "burden_lag3",
    "burden_lag6",
    "burden_lag12",
    "home_value_growth_12m",
    "mortgage_rate",
    "unemployment_rate",
    "permits_growth_12m",
    "starts_growth_12m",
    "federal_funds_rate",
    "inflation_12m",
    "income_growth_12m",
    "consumer_sentiment",
    "treasury_10y",
    "payroll_growth_12m",
    "real_income_growth_12m",
    "credit_spread",
    "months_supply",
    "new_home_sales_growth_12m",
    "rent_growth_12m",
    "inventory_growth_12m",
]


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def monthly_payment(price: pd.Series, annual_rate: pd.Series) -> pd.Series:
    principal = price * (1 - DOWN_PAYMENT)
    r = annual_rate / 100 / 12
    n = MORTGAGE_TERM_YEARS * 12
    factor = np.where(r.abs() < 1e-10, 1 / n, r * (1 + r) ** n / ((1 + r) ** n - 1))
    return principal * factor


def read_fred() -> pd.DataFrame:
    frames = []
    for name, sid in FRED_SERIES.items():
        d = pd.read_csv(RAW / f"fred_{sid}.csv")
        d.columns = ["date", name]
        d["date"] = pd.to_datetime(d["date"])
        d[name] = pd.to_numeric(d[name], errors="coerce")
        d = d.set_index("date")
        if name == "median_household_income":
            d = d.resample("MS").interpolate("linear")
        else:
            d = d.resample("MS").mean()
        frames.append(d)
    out = pd.concat(frames, axis=1).sort_index()
    out["median_household_income"] = out["median_household_income"].interpolate().ffill().bfill()
    return out


def read_acs_anchors() -> tuple[dict[str, float], pd.DataFrame]:
    values = pd.read_csv(RAW / "acsdt1y2024-b19013.dat", sep="|")
    geos = pd.read_csv(RAW / "Geos20241YR.txt", sep="|", low_memory=False)
    d = geos[["GEO_ID", "SUMLEVEL", "NAME"]].merge(values, on="GEO_ID", how="inner")
    d["B19013_E001"] = pd.to_numeric(d["B19013_E001"], errors="coerce")
    us_income = float(d.loc[d["GEO_ID"] == "0100000US", "B19013_E001"].iloc[0])
    metro = d[(d["SUMLEVEL"] == 310) & d["NAME"].str.contains("Metro Area", na=False)].dropna(
        subset=["B19013_E001"]
    ).copy()

    anchors = {"United States": us_income}
    matches = []
    for target in METROS:
        city = target.split(",")[0].lower()
        candidates = metro[metro["NAME"].str.lower().str.startswith(city)].copy()
        if candidates.empty:
            candidates = metro
        candidates["score"] = candidates["NAME"].map(
            lambda x: SequenceMatcher(None, target.lower(), str(x).lower()).ratio()
        )
        row = candidates.sort_values("score", ascending=False).iloc[0]
        anchors[target] = float(row["B19013_E001"])
        matches.append(
            {
                "project_name": target,
                "census_name": row["NAME"],
                "income_2024": row["B19013_E001"],
                "match_score": row["score"],
            }
        )
    return anchors, pd.DataFrame(matches)


def build_panel() -> pd.DataFrame:
    z = pd.read_csv(RAW / "zillow_metro_zhvi.csv")
    selected = ["United States"] + METROS
    z = z[z["RegionName"].isin(selected)].copy()
    date_cols = [c for c in z.columns if re.fullmatch(r"\d{4}-\d{2}-\d{2}", c)]
    z = z.melt(
        id_vars=["RegionName", "SizeRank"],
        value_vars=date_cols,
        var_name="date",
        value_name="home_value",
    )
    z["date"] = pd.to_datetime(z["date"]).dt.to_period("M").dt.to_timestamp()
    z = z.rename(columns={"RegionName": "geography", "SizeRank": "size_rank"})

    def read_zillow_wide(filename: str, value_name: str) -> pd.DataFrame:
        q = pd.read_csv(RAW / filename)
        q = q[q["RegionName"].isin(selected)].copy()
        qdates = [c for c in q.columns if re.fullmatch(r"\d{4}-\d{2}-\d{2}", c)]
        q = q.melt(id_vars=["RegionName"], value_vars=qdates, var_name="date", value_name=value_name)
        q["date"] = pd.to_datetime(q["date"]).dt.to_period("M").dt.to_timestamp()
        return q.rename(columns={"RegionName": "geography"})

    inventory = read_zillow_wide("zillow_metro_inventory.csv", "for_sale_inventory")
    rents = read_zillow_wide("zillow_metro_rent.csv", "rent_index")

    fred = read_fred().reset_index()
    anchors, matches = read_acs_anchors()
    matches.to_csv(PROCESSED / "metro_income_matches.csv", index=False)
    us_anchor = anchors["United States"]

    out = (z.merge(inventory, on=["geography", "date"], how="left")
             .merge(rents, on=["geography", "date"], how="left")
             .merge(fred, on="date", how="left")
             .sort_values(["geography", "date"]))
    out = out[out["date"] >= "2010-01-01"].copy()
    for col in FRED_SERIES:
        out[col] = out.groupby("geography")[col].transform(lambda s: s.interpolate().ffill().bfill())
    out["income_anchor_ratio"] = out["geography"].map({k: v / us_anchor for k, v in anchors.items()})
    out["local_income"] = out["median_household_income"] * out["income_anchor_ratio"]
    out["monthly_payment"] = monthly_payment(out["home_value"], out["mortgage_rate"])
    out["affordability_burden"] = 100 * out["monthly_payment"] / (out["local_income"] / 12)

    g = out.groupby("geography", group_keys=False)
    out["home_value_growth_12m"] = 100 * g["home_value"].pct_change(12)
    out["income_growth_12m"] = 100 * g["local_income"].pct_change(12)
    out["permits_growth_12m"] = 100 * g["housing_permits"].pct_change(12)
    out["starts_growth_12m"] = 100 * g["housing_starts"].pct_change(12)
    out["inflation_12m"] = 100 * g["cpi"].pct_change(12)
    out["payroll_growth_12m"] = 100 * g["payroll_employment"].pct_change(12)
    out["real_income_growth_12m"] = 100 * g["real_disposable_income"].pct_change(12)
    out["new_home_sales_growth_12m"] = 100 * g["new_home_sales"].pct_change(12)
    out["rent_growth_12m"] = 100 * g["rent_index"].pct_change(12)
    out["inventory_growth_12m"] = 100 * g["for_sale_inventory"].pct_change(12)
    for lag in (1, 3, 6, 12):
        out[f"burden_lag{lag}"] = g["affordability_burden"].shift(lag)
    return out


def forecast_models(history: pd.DataFrame, origin_i: int, horizon: int) -> dict[str, float]:
    y = history["affordability_burden"]
    origin_y = float(y.iloc[origin_i])
    out = {
        "Persistence": origin_y,
        "Seasonal naive": float(y.iloc[origin_i + horizon - 12]),
        "Drift": origin_y + horizon * (origin_y - float(y.iloc[origin_i - 12])) / 12,
    }
    train_y = y.iloc[: origin_i + 1]
    try:
        ets = ExponentialSmoothing(
            train_y, trend="add", damped_trend=True, seasonal="add", seasonal_periods=12
        ).fit(optimized=True, use_brute=False)
        out["ETS"] = float(ets.forecast(horizon).iloc[-1])
    except Exception:
        out["ETS"] = origin_y
    try:
        arima = ARIMA(train_y, order=(1, 1, 1), seasonal_order=(1, 0, 0, 12)).fit()
        out["ARIMA"] = float(arima.forecast(horizon).iloc[-1])
    except Exception:
        out["ARIMA"] = origin_y
    try:
        structural = UnobservedComponents(
            train_y, level="local linear trend", seasonal=12, autoregressive=1
        ).fit(disp=False)
        out["Structural state space"] = float(structural.forecast(horizon).iloc[-1])
    except Exception:
        out["Structural state space"] = origin_y
    try:
        theta = ThetaModel(train_y, period=12, deseasonalize=True).fit()
        out["Theta"] = float(theta.forecast(horizon).iloc[-1])
    except Exception:
        out["Theta"] = origin_y

    model_frame = history.copy()
    model_frame["target"] = model_frame["affordability_burden"].shift(-horizon)
    train_end = origin_i - horizon
    train = model_frame.iloc[: train_end + 1].dropna(subset=["target"]).copy()
    test = model_frame.iloc[[origin_i]].copy()
    medians = train[FEATURES].median()
    train.loc[:, FEATURES] = train[FEATURES].fillna(medians).fillna(0)
    test.loc[:, FEATURES] = test[FEATURES].fillna(medians).fillna(0)
    if len(train) >= 60 and not test.empty:
        linear = Pipeline(
            [("scale", StandardScaler()), ("model", ElasticNet(alpha=0.02, l1_ratio=0.25, max_iter=10000))]
        )
        linear.fit(train[FEATURES], train["target"])
        out["Dynamic regression"] = float(linear.predict(test[FEATURES])[0])

        ridge = Pipeline([("scale", StandardScaler()), ("model", Ridge(alpha=10.0))])
        ridge.fit(train[FEATURES], train["target"])
        out["Ridge regression"] = float(ridge.predict(test[FEATURES])[0])

        forest = RandomForestRegressor(
            n_estimators=150,
            min_samples_leaf=5,
            max_features=0.75,
            random_state=116,
            n_jobs=-1,
        )
        forest.fit(train[FEATURES], train["target"])
        out["Random forest"] = float(forest.predict(test[FEATURES])[0])

        extra = ExtraTreesRegressor(
            n_estimators=150, min_samples_leaf=4, max_features=0.75,
            random_state=116, n_jobs=-1,
        )
        extra.fit(train[FEATURES], train["target"])
        out["Extra trees"] = float(extra.predict(test[FEATURES])[0])

        boost = GradientBoostingRegressor(
            n_estimators=150, learning_rate=0.035, max_depth=2,
            min_samples_leaf=5, loss="huber", random_state=116,
        )
        boost.fit(train[FEATURES], train["target"])
        out["Gradient boosting"] = float(boost.predict(test[FEATURES])[0])
    else:
        out["Dynamic regression"] = origin_y
        out["Ridge regression"] = origin_y
        out["Random forest"] = origin_y
        out["Extra trees"] = origin_y
        out["Gradient boosting"] = origin_y

    out["Forecast ensemble"] = np.mean(
        [out["ETS"], out["ARIMA"], out["Structural state space"], out["Theta"]]
    )
    return out


def rolling_validation(panel: pd.DataFrame) -> pd.DataFrame:
    records = []
    for geo, d in panel.groupby("geography"):
        d = d.dropna(subset=["affordability_burden"]).sort_values("date").reset_index(drop=True)
        for horizon in HORIZONS:
            first = max(96, len(d) - 72)
            origins = list(range(first, len(d) - horizon, 3))
            for i in origins:
                actual = float(d.loc[i + horizon, "affordability_burden"])
                base = float(d.loc[i, "affordability_burden"])
                for model, prediction in forecast_models(d, i, horizon).items():
                    records.append(
                        {
                            "geography": geo,
                            "origin_date": d.loc[i, "date"],
                            "target_date": d.loc[i + horizon, "date"],
                            "horizon": horizon,
                            "model": model,
                            "actual": actual,
                            "prediction": prediction,
                            "origin_value": base,
                        }
                    )
    return pd.DataFrame(records)


def summarize_metrics(pred: pd.DataFrame) -> pd.DataFrame:
    d = pred.copy()
    d["error"] = d["prediction"] - d["actual"]
    d["abs_error"] = d["error"].abs()
    d["sq_error"] = d["error"] ** 2
    d["ape"] = 100 * d["abs_error"] / d["actual"].abs().clip(lower=1e-6)
    d["direction_correct"] = (
        np.sign(d["prediction"] - d["origin_value"])
        == np.sign(d["actual"] - d["origin_value"])
    )
    m = (
        d.groupby(["geography", "horizon", "model"])
        .agg(
            MAE=("abs_error", "mean"),
            RMSE=("sq_error", lambda x: np.sqrt(x.mean())),
            MAPE=("ape", "mean"),
            bias=("error", "mean"),
            directional_accuracy=("direction_correct", "mean"),
            forecasts=("error", "size"),
        )
        .reset_index()
    )
    return m


def final_forecasts(panel: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for geo, d in panel.groupby("geography"):
        d = d.dropna(subset=["affordability_burden"]).sort_values("date").reset_index(drop=True)
        i = len(d) - 1
        for horizon in HORIZONS:
            values = forecast_models(d, i, horizon)
            for model, value in values.items():
                rows.append(
                    {
                        "geography": geo,
                        "origin_date": d.loc[i, "date"],
                        "horizon": horizon,
                        "model": model,
                        "forecast_burden": value,
                        "current_burden": d.loc[i, "affordability_burden"],
                    }
                )
    return pd.DataFrame(rows)


def make_figures(panel: pd.DataFrame, predictions: pd.DataFrame, metrics: pd.DataFrame) -> None:
    sns.set_theme(style="whitegrid", context="talk")
    FIGURES.mkdir(parents=True, exist_ok=True)
    national = panel[panel["geography"] == "United States"].dropna(subset=["affordability_burden"])

    fig, ax = plt.subplots(figsize=(12, 6.5))
    ax.plot(national["date"], national["affordability_burden"], color="#173F5F", linewidth=2.5)
    ax.axhline(30, color="#C0392B", linestyle="--", linewidth=1.5, label="30% reference line")
    ax.set(title="The Representative Mortgage Payment Now Claims a Larger Share of Income",
           ylabel="Principal and interest payment (% of median monthly income)", xlabel="")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(FIGURES / "01_national_affordability_history.png", dpi=180)
    plt.close(fig)

    latest = panel.sort_values("date").groupby("geography").tail(1).sort_values("affordability_burden")
    fig, ax = plt.subplots(figsize=(11, 7))
    sns.barplot(data=latest, x="affordability_burden", y="geography", color="#2F80ED", ax=ax)
    ax.set(title="Housing Affordability Differs Sharply Across Major Markets",
           xlabel="Payment burden (% of median monthly income)", ylabel="")
    fig.tight_layout()
    fig.savefig(FIGURES / "02_latest_metro_burden.png", dpi=180)
    plt.close(fig)

    nat_m = metrics[metrics["geography"] == "United States"].copy()
    rmse = nat_m.pivot(index="model", columns="horizon", values="RMSE").sort_values(6)
    fig, ax = plt.subplots(figsize=(9, 8))
    sns.heatmap(rmse, annot=True, fmt=".2f", cmap="YlGnBu_r", cbar_kws={"label": "RMSE"}, ax=ax)
    ax.set(title="Rolling Out-of-Sample RMSE by Model and Horizon",
           xlabel="Forecast horizon (months)", ylabel="")
    fig.tight_layout()
    fig.savefig(FIGURES / "03_model_rmse.png", dpi=200)
    plt.close(fig)

    p = predictions[(predictions["geography"] == "United States") & (predictions["horizon"] == 6)]
    fig, ax = plt.subplots(figsize=(12, 7))
    actual = p[["target_date", "actual"]].drop_duplicates().sort_values("target_date")
    ax.plot(actual["target_date"], actual["actual"], color="black", linewidth=3, label="Actual")
    for model in ["Seasonal naive", "ETS", "ARIMA", "Structural state space", "Theta", "Dynamic regression", "Forecast ensemble"]:
        q = p[p["model"] == model].sort_values("target_date")
        ax.plot(q["target_date"], q["prediction"], linewidth=1.7, label=model)
    ax.set(title="Six-Month Rolling Forecasts: Actual versus Predicted Affordability",
           ylabel="Payment burden (%)", xlabel="")
    ax.legend(frameon=False, ncol=2, fontsize=9)
    fig.tight_layout()
    fig.savefig(FIGURES / "04_rolling_forecasts.png", dpi=180)
    plt.close(fig)

    corr_cols = ["affordability_burden", "home_value_growth_12m", "mortgage_rate",
                 "unemployment_rate", "permits_growth_12m", "inflation_12m", "income_growth_12m"]
    corr = national[corr_cols].corr()
    fig, ax = plt.subplots(figsize=(10, 8))
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="vlag", center=0, ax=ax)
    ax.set_title("Correlation Map: National Affordability and Market Conditions")
    fig.tight_layout()
    fig.savefig(FIGURES / "00_correlation_map.png", dpi=180)
    plt.close(fig)


def main() -> None:
    for folder in (PROCESSED, RESULTS, FIGURES):
        folder.mkdir(parents=True, exist_ok=True)
    panel = build_panel()
    panel.to_csv(PROCESSED / "housing_affordability_panel.csv", index=False)
    predictions = rolling_validation(panel)
    predictions.to_csv(RESULTS / "rolling_predictions.csv", index=False)
    metrics = summarize_metrics(predictions)
    metrics.to_csv(RESULTS / "model_metrics.csv", index=False)
    forecasts = final_forecasts(panel)
    forecasts.to_csv(RESULTS / "final_forecasts.csv", index=False)
    make_figures(panel, predictions, metrics)

    national = metrics[metrics["geography"] == "United States"]
    winners = national.loc[national.groupby("horizon")["RMSE"].idxmin(), ["horizon", "model", "RMSE"]]
    summary = {
        "observations": int(len(panel)),
        "geographies": int(panel["geography"].nunique()),
        "start": str(panel["date"].min().date()),
        "end": str(panel["date"].max().date()),
        "national_winners": winners.to_dict("records"),
    }
    (RESULTS / "analysis_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()

