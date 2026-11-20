from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns


root = Path(__file__).resolve().parent
work = root / "work"
df = pd.read_csv(work / "required_forecasts.csv", index_col=0)

sns.set_theme(style="whitegrid")
colors = {
    "Actual": "#111111",
    "Part A structural OLS (all assigned predictors)": "#1f4e79",
    "Part B reduced-form ARMA": "#70ad47",
    "Part C dynamic regression (all assigned predictors)": "#c00000",
}

fig, ax = plt.subplots(figsize=(8.6, 3.0))
for col, color in colors.items():
    width = 2.6 if col == "Actual" else 1.8
    label = {
        "Actual": "Actual",
        "Part A structural OLS (all assigned predictors)": "Part A structural OLS",
        "Part B reduced-form ARMA": "Part B reduced-form ARMA",
        "Part C dynamic regression (all assigned predictors)": "Part C dynamic regression",
    }[col]
    ax.plot(df.index, df[col], marker="o", linewidth=width, color=color, label=label)
ax.set_ylabel("Millions of vehicles, SAAR")
ax.set_xlabel("")
ax.set_title("Required Parts A-C: test-period forecasts", loc="left", fontsize=12, fontweight="bold")
ax.legend(ncol=3, fontsize=7.5, frameon=False, loc="upper left")
ax.grid(axis="y", color="#d9d9d9", linewidth=.7)
ax.grid(axis="x", visible=False)
for spine in ("top", "right"):
    ax.spines[spine].set_visible(False)
fig.tight_layout()
fig.savefig(work / "summary_forecast.png", dpi=220, bbox_inches="tight")
plt.close(fig)
