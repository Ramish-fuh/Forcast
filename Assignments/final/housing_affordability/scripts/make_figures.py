"""Render publication-quality figures from frozen analysis results."""

import os
import sys
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/final_housing_mpl")

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import FIGURES, PROCESSED, RESULTS  # noqa: E402


def main() -> None:
    FIGURES.mkdir(parents=True, exist_ok=True)
    panel = pd.read_csv(PROCESSED / "housing_affordability_panel.csv", parse_dates=["date"])
    predictions = pd.read_csv(
        RESULTS / "rolling_predictions.csv", parse_dates=["origin_date", "target_date"]
    )
    metrics = pd.read_csv(RESULTS / "model_metrics.csv")
    sns.set_theme(style="whitegrid", context="talk")
    blue, red, green = "#173F5F", "#C0392B", "#219653"
    national = panel[panel["geography"] == "United States"].dropna(subset=["affordability_burden"])

    corr_cols = [
        "affordability_burden", "home_value_growth_12m", "mortgage_rate",
        "unemployment_rate", "permits_growth_12m", "inflation_12m", "income_growth_12m",
    ]
    fig, ax = plt.subplots(figsize=(10, 8))
    sns.heatmap(national[corr_cols].corr(), annot=True, fmt=".2f", cmap="vlag", center=0, ax=ax)
    ax.set_title("Correlation Map: Affordability and Market Conditions")
    fig.tight_layout()
    fig.savefig(FIGURES / "00_correlation_map.png", dpi=180)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(12, 6.5))
    ax.plot(national["date"], national["affordability_burden"], color=blue, linewidth=2.5)
    ax.axhline(30, color=red, linestyle="--", label="30% reference line")
    ax.set_title("Mortgage Payments Consume a Larger Share of Household Income")
    ax.set_ylabel("Principal and interest (% of median monthly income)")
    ax.set_xlabel("")
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(FIGURES / "01_national_affordability_history.png", dpi=180)
    plt.close(fig)

    latest = panel.dropna(subset=["affordability_burden"]).sort_values("date").groupby("geography").tail(1)
    latest = latest.sort_values("affordability_burden")
    fig, ax = plt.subplots(figsize=(11, 7))
    sns.barplot(data=latest, x="affordability_burden", y="geography", color="#2F80ED", ax=ax)
    ax.set_title("Affordability Differs Sharply Across Major Markets")
    ax.set_xlabel("Payment burden (% of median monthly income)")
    ax.set_ylabel("")
    fig.tight_layout()
    fig.savefig(FIGURES / "02_latest_metro_burden.png", dpi=180)
    plt.close(fig)

    nat_m = metrics[metrics["geography"] == "United States"].copy()
    rmse = nat_m.pivot(index="model", columns="horizon", values="RMSE").sort_values(6)
    fig, ax = plt.subplots(figsize=(9, 8))
    sns.heatmap(rmse, annot=True, fmt=".2f", cmap="YlGnBu_r", cbar_kws={"label": "RMSE"}, ax=ax)
    ax.set_title("Rolling Out-of-Sample RMSE by Model and Horizon")
    ax.set_xlabel("Forecast horizon (months)")
    ax.set_ylabel("")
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
    ax.set_title("Six-Month Rolling Forecasts: Actual versus Predicted")
    ax.set_ylabel("Payment burden (%)")
    ax.set_xlabel("")
    ax.legend(frameon=False, ncol=2, fontsize=9)
    fig.tight_layout()
    fig.savefig(FIGURES / "04_rolling_forecasts.png", dpi=180)
    plt.close(fig)

    latest_nat = national.iloc[-1]
    rates = [max(2.0, latest_nat["mortgage_rate"] - 2), latest_nat["mortgage_rate"], latest_nat["mortgage_rate"] + 2]
    prices = [latest_nat["home_value"] * 0.9, latest_nat["home_value"], latest_nat["home_value"] * 1.1]
    rows = []
    for rate in rates:
        for price in prices:
            r = rate / 100 / 12
            n = 360
            payment = price * 0.8 * r * (1 + r) ** n / ((1 + r) ** n - 1)
            burden = 100 * payment / (latest_nat["local_income"] / 12)
            rows.append({"Mortgage rate": f"{rate:.1f}%", "Home-price scenario": f"{price/latest_nat['home_value']-1:+.0%}", "Burden": burden})
    scenarios = pd.DataFrame(rows).pivot(index="Mortgage rate", columns="Home-price scenario", values="Burden")
    scenarios.to_csv(RESULTS / "scenario_matrix.csv")
    fig, ax = plt.subplots(figsize=(8.5, 5.5))
    sns.heatmap(scenarios, annot=True, fmt=".1f", cmap="YlOrRd", ax=ax, cbar_kws={"label": "Payment burden (%)"})
    ax.set_title("Affordability Is Highly Sensitive to Rates and Prices")
    fig.tight_layout()
    fig.savefig(FIGURES / "05_scenario_matrix.png", dpi=180)
    plt.close(fig)
    print(f"Rendered 6 figures to {FIGURES}")


if __name__ == "__main__":
    main()

