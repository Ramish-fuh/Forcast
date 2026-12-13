"""Generate the final analytical report with a dedicated cover."""

from pathlib import Path

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "Submission" / "Housing_Affordability_Report.pdf"
FIG = ROOT / "figures"
RES = ROOT / "results"
DATA = ROOT / "data" / "processed"

NAVY = colors.HexColor("#173F5F")
BLUE = colors.HexColor("#2F80ED")
RED = colors.HexColor("#C0392B")
LIGHT = colors.HexColor("#EAF1F8")
GRAY = colors.HexColor("#555555")


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    panel = pd.read_csv(DATA / "housing_affordability_panel.csv", parse_dates=["date"])
    metrics = pd.read_csv(RES / "model_metrics.csv")
    forecasts = pd.read_csv(RES / "final_forecasts.csv")
    latest = panel.dropna(subset=["affordability_burden"]).sort_values("date").groupby("geography").tail(1)
    us = latest[latest["geography"] == "United States"].iloc[0]
    nat = metrics[metrics["geography"] == "United States"]
    winners = nat.loc[nat.groupby("horizon")["RMSE"].idxmin()].sort_values("horizon")

    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="Title2", parent=styles["Title"], fontName="Helvetica-Bold",
                              fontSize=26, leading=31, textColor=NAVY, alignment=TA_CENTER, spaceAfter=18))
    styles.add(ParagraphStyle(name="SubTitle", parent=styles["Normal"], fontName="Helvetica",
                              fontSize=15, leading=20, textColor=GRAY, alignment=TA_CENTER))
    styles.add(ParagraphStyle(name="H1x", parent=styles["Heading1"], fontName="Helvetica-Bold",
                              fontSize=18, leading=22, textColor=NAVY, spaceAfter=10))
    styles.add(ParagraphStyle(name="H2x", parent=styles["Heading2"], fontName="Helvetica-Bold",
                              fontSize=12, leading=15, textColor=BLUE, spaceBefore=7, spaceAfter=5))
    styles.add(ParagraphStyle(name="Bodyx", parent=styles["BodyText"], fontName="Helvetica",
                              fontSize=9.4, leading=13.2, textColor=colors.HexColor("#222222"), spaceAfter=7))
    styles.add(ParagraphStyle(name="Small", parent=styles["BodyText"], fontName="Helvetica",
                              fontSize=7.5, leading=10, textColor=GRAY, spaceAfter=4))
    styles.add(ParagraphStyle(name="TableHead", parent=styles["BodyText"], fontName="Helvetica-Bold",
                              fontSize=7.2, leading=8.6, textColor=colors.white, wordWrap="CJK"))
    styles.add(ParagraphStyle(name="TableBody", parent=styles["BodyText"], fontName="Helvetica",
                              fontSize=7.2, leading=8.8, textColor=colors.HexColor("#222222"), wordWrap="CJK"))
    styles.add(ParagraphStyle(name="Callout", parent=styles["Bodyx"], fontName="Helvetica-Bold",
                              fontSize=11, leading=15, textColor=NAVY,
                              spaceBefore=9, spaceAfter=13))

    def p(text, style="Bodyx"):
        return Paragraph(text, styles[style])

    def img(name, width=7.0, height=None):
        path = FIG / name
        im = Image(str(path), width=width * inch, height=height * inch if height else None)
        if height is None:
            im._restrictSize(width * inch, 5.2 * inch)
        return im

    def table(data, widths=None, font=7.8):
        wrapped = [[Paragraph(str(value), styles["TableHead"] if row_i == 0 else styles["TableBody"])
                    for value in row] for row_i, row in enumerate(data)]
        t = Table(wrapped, colWidths=[w * inch for w in widths] if widths else None, repeatRows=1)
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), NAVY), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"), ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
            ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#C7D2DE")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F7FA")]),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5), ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ]))
        return t

    story = [
        Spacer(1, 1.45 * inch),
        p("Can I Afford to Buy?", "Title2"),
        p("Forecasting U.S. Housing Affordability", "SubTitle"),
        Spacer(1, 0.48 * inch),
        p("Ramish Shu", "SubTitle"),
        Spacer(1, 0.12 * inch),
        p("CSCI E-116 Section 1 (16856)", "SubTitle"),
        p("Dynamic Modeling and Forecasting in Big Data", "SubTitle"),
        PageBreak(),
    ]
    # 1
    story += [
              Spacer(1, 0.35 * inch), p("Executive summary", "H1x"),
              p(f"I measure affordability as the monthly principal-and-interest payment on a typical home, assuming 20% down and a 30-year fixed mortgage, divided by monthly median household income. The national burden is {us['affordability_burden']:.1f}% in the latest observation, compared with roughly 15%–18% through much of the 2010s."),
              p("The shift after 2021 reflects two forces acting together: home values remained elevated while mortgage rates increased. Income growth did not offset the resulting payment increase. The burden is highest in Los Angeles and New York among the ten selected metropolitan areas."),
              p("I evaluate thirteen forecasts using rolling chronological origins. Persistence has the lowest RMSE at three and twelve months, while ARIMA wins at six months. Theta nearly matches the persistence benchmark while providing useful directional information. The tree ensembles perform poorly because they cannot extrapolate the post-2021 level shift."),
              p("The main practical result is that the forecast should support scenarios rather than pretend rates and prices are known. I therefore provide an interactive dashboard that combines validated forecasts with user-controlled assumptions.", "Callout"),
              p("The measure supports market comparison and planning. It does not represent mortgage approval or personal financial advice.", "Small"), PageBreak()]

    # 2
    story += [p("1. Purpose, motivation, and scope", "H1x"),
              p("A purchase decision depends on more than the sticker price. The same home can become much less affordable when financing costs increase, even if its price changes little. I ask how mortgage rates, home values, income, and market conditions affect affordability over the next 3, 6, and 12 months."),
              p("Decision use", "H2x"),
              p("The project supports prospective buyers comparing timing and locations, planners monitoring stress, and analysts assessing whether local affordability is improving. I focus on a transparent market-level measure that can be recalculated under alternative assumptions."),
              p("Geographic scope", "H2x"),
              p("I select the United States and ten large metros before fitting models: New York, Los Angeles, Chicago, Dallas, Houston, Washington, Miami, Philadelphia, Atlanta, and Phoenix. Fixing the locations before evaluation prevents me from choosing attractive markets after observing performance."),
              p("Data sources", "H2x"),
              table([["Source", "Variables", "Frequency and use"],
                     ["Zillow Research", "Seasonally adjusted ZHVI, observed rent index, and for-sale inventory", "Monthly housing price, rent, and market-supply measures"],
                     ["FRED", "Mortgage and Treasury rates; labor, credit, sentiment, construction, inflation, supply, sales, and income series", "Weekly, monthly, or annual observations aligned to a monthly panel"],
                     ["U.S. Census ACS", "2024 median household income by metro", "Local income-level anchor"]], [1.35, 2.75, 2.9]),
              Spacer(1, 0.12 * inch), p("The final panel contains 2,211 monthly geography observations from January 2010 through September 2026. Every downloaded file is frozen locally with its source URL and retrieval timestamp."),
              p("Research contribution", "H2x"),
              p("Previous housing discussions often show prices or mortgage rates separately. I combine them in a payment burden, evaluate forecasts at decision-relevant horizons, and expose the assumptions through a dashboard."), PageBreak()]

    # 3
    story += [p("2. Measuring housing affordability", "H1x"),
              p("For home value P, down-payment share d, monthly mortgage rate r, and n monthly payments, I calculate principal-and-interest payment as (P × (1 − d)) × r(1+r)^n / ((1+r)^n − 1). The historical index uses d = 20% and n = 360."),
              p("I divide the resulting monthly payment by monthly median household income and multiply by 100. This produces a payment burden in percentage points. A larger value indicates that financing the representative home absorbs more income."),
              img("01_national_affordability_history.png", 7.0, 4.2),
              p("Figure 1. National affordability burden. The 30% line is a familiar housing-cost reference, but my numerator includes principal and interest only; I do not claim equivalence to a complete housing-cost ratio.", "Small"),
              p("The burden declined during the low-rate years after the financial crisis. It moved sharply higher after 2021 as rates increased while home values remained high. The series has eased from its peak but remains well above most of the 2010s."), PageBreak()]

    # 4
    story += [p("3. Local variation", "H1x"),
              img("02_latest_metro_burden.png", 7.0, 5.15),
              p("Figure 2. Latest burden by geography using a common financing assumption and metro-specific 2024 income anchors.", "Small"),
              p("Los Angeles and New York have the largest burdens among the selected markets. Houston, Dallas, Chicago, and Atlanta are lower. These are market comparisons, not claims that every household within a metro faces the same cost."),
              p("Income construction", "H2x"),
              p("The ACS supplies a reliable 2024 cross-section but not a complete monthly local-income history. I anchor each metro to its 2024 ACS income and extend it through time using the national household-income growth path. This preserves local level differences while avoiding an artificial monthly interpolation across changing ACS metro definitions. The trade-off is that historical local income divergence is not fully captured."), PageBreak()]

    # 5
    story += [p("4. Forecasting methodology and validation", "H1x"),
              p("Models", "H2x"),
              table([["Model family", "Models", "Purpose"],
                     ["Benchmarks", "Persistence, seasonal naive, annual drift", "Set transparent minimum standards"],
                     ["Statistical", "ETS, seasonal ARIMA, Theta, structural state space", "Model trend, seasonality, persistence, and evolving levels"],
                     ["Regression", "Elastic Net dynamic regression and Ridge", "Use lagged affordability and economic drivers"],
                     ["Machine learning", "Random forest, extra trees, gradient boosting", "Test nonlinear interactions without a fixed functional form"],
                     ["Combination", "Equal-weight statistical ensemble", "Reduce dependence on one model specification"]], [1.25, 2.25, 3.5]),
              p("Predictors", "H2x"),
              p("The supervised models include affordability lags, home-value and rent growth, mortgage and Treasury rates, unemployment and payroll growth, permits, starts, inventory, months supply, new-home sales, the federal funds rate, credit spreads, inflation, real income growth, and consumer sentiment. I standardize predictors inside each training window where appropriate."),
              p("Rolling evaluation", "H2x"),
              p("I use quarterly-spaced rolling origins over the final six years and evaluate 3-, 6-, and 12-month horizons. At each origin, the model sees only information available at that date. For direct-horizon regression, I remove training rows whose future target would not yet have been observed. This is stricter than simply shifting the target before one static split."),
              p("Metrics", "H2x"),
              p("RMSE is the primary selection metric because large misses matter. I also report MAE, MAPE, bias, and directional accuracy. Model selection depends on future-period performance rather than in-sample fit, AIC, or visual smoothness."),
              p("A model must beat the simple baselines to demonstrate practical forecasting value.", "Callout"), PageBreak()]

    # 6
    metric_rows = [["Horizon", "Best model", "RMSE", "MAE", "Direction"]]
    for _, r in winners.iterrows():
        metric_rows.append([f"{int(r.horizon)} months", r.model,
                            f"{r.RMSE:.2f}", f"{r.MAE:.2f}", f"{r.directional_accuracy:.0%}"])
    story += [p("5. Out-of-sample results", "H1x"), img("03_model_rmse.png", 7.0, 4.35),
              p("Figure 3. National RMSE by horizon. Lower values are better.", "Small"),
              table(metric_rows, [1.0, 2.5, 1.05, 1.05, 1.2]), Spacer(1, 0.12 * inch),
              p("Persistence has the lowest RMSE at three months (1.69 burden percentage points) and twelve months (4.01). ARIMA wins at six months with RMSE 2.46. Forecast error generally rises with the horizon, as expected."),
              p("RMSE alone does not tell the whole story. Persistence forecasts no change and therefore has zero directional accuracy. Theta is only slightly less accurate at three and twelve months while identifying direction more often. At twelve months, Ridge and Elastic Net identify direction well but miss the magnitude of the regime shift."), PageBreak()]

    # 7
    story += [p("6. What additional models and variables reveal", "H1x"),
              p("I broaden the comparison to thirteen models and expand the information set to include rents, inventory, months supply, sentiment, Treasury yields, credit spreads, payrolls, real income, and new-home sales. I define the forecast ensemble before reviewing the evaluation outcomes so I do not tune weights on the test period."),
              img("04_rolling_forecasts.png", 7.0, 4.2),
              p("Figure 4. Six-month national rolling forecasts from representative model families.", "Small"),
              p("Random forest, extra trees, and gradient boosting underperform, especially at longer horizons. These models interpolate within observed outcomes and struggle when affordability enters a new range after 2021. The additional variables are economically relevant, but they do not consistently add incremental forecasting information beyond the current burden and its lags."),
              p("The evidence supports a model portfolio rather than a complexity contest: ARIMA for six-month point accuracy, Theta when directional information matters, and persistence as a demanding benchmark.", "Callout"), PageBreak()]

    # 8
    story += [p("7. Scenarios and dashboard", "H1x"),
              p("The forecast alone cannot know future mortgage rates, prices, income, or a buyer's down payment. The dashboard therefore allows the user to select a location and horizon, then change those assumptions directly."),
              img("05_scenario_matrix.png", 6.7, 4.4),
              p("Figure 5. National payment burden under combinations of rate and home-price assumptions.", "Small"),
              p("The matrix shows why interest-rate assumptions matter. A lower rate can offset part of a higher home price, while a rate increase can erase the affordability benefit of a modest price decline. The relationship is nonlinear because the mortgage-payment formula compounds the monthly rate over 360 payments."),
              p("Dashboard output", "H2x"),
              p("The Streamlit application now includes five interactive workspaces: market history, a forecast laboratory, a scenario laboratory, a metro explorer, and a drivers-and-data audit. Controls update Plotly charts, model leaderboards, backtests, sensitivity results, and location comparisons in real time."), PageBreak()]

    # 9
    story += [p("8. Limitations", "H1x"),
              p("Incomplete housing costs", "H2x"),
              p("The measure excludes property tax, homeowners insurance, maintenance, closing costs, mortgage insurance, homeowners-association fees, and other household debt. It should not replace underwriting or a household budget."),
              p("Representative values", "H2x"),
              p("ZHVI describes the typical home rather than a specific transaction. Median household income and typical home value do not necessarily describe the same household. The ratio is a market pressure indicator."),
              p("Income history", "H2x"),
              p("Metro incomes use a 2024 ACS level anchor and national income growth through time. This approach creates a consistent panel but understates periods when one metro's income path diverged from the country."),
              p("Data vintages", "H2x"),
              p("FRED and housing data can be revised. I evaluate the latest-vintage historical series, not the exact values available in real time. A future version should use archived vintages where available."),
              p("Forecast uncertainty", "H2x"),
              p("Structural breaks can make historical error estimates optimistic. I report multiple horizons and models, retain simple baselines, and make scenarios central to the dashboard."),
              p("Responsible use", "H2x"),
              p("The output supports comparison and planning. It does not recommend purchasing, selling, borrowing, or selecting a mortgage product. Users should add local taxes, insurance, property condition, and their own financial constraints."),
              p("AI contribution", "H2x"),
              p("I used AI to help structure code, identify reproducibility checks, and improve explanations. I retained responsibility for the research question, assumptions, validation design, interpretation, and final review. Conventional models generate the numerical forecasts."), PageBreak()]

    # 10
    story += [p("9. Conclusions and reproducibility", "H1x"),
              p("I find that U.S. housing affordability changed materially after 2021. Elevated home values and higher mortgage rates increased the representative payment burden faster than income could compensate."),
              p("The forecasting evidence favors restraint. Persistence has the lowest RMSE at three and twelve months, while ARIMA wins at six months. Theta supplies a useful directional signal with competitive error. The expanded machine-learning models do not improve point accuracy. These findings reinforce the value of chronological validation, multiple metrics, and simple benchmarks."),
              p("The final product connects the statistical evidence to a decision tool. A user can inspect historical model performance and then test how different rates, prices, income, and down payments change the burden."),
              p("Reproducible files", "H2x"),
              p("The submission includes an executed notebook with retained outputs, the dashboard source, downloaded raw data with a source manifest, processed data, frozen forecasts, this report, and a presentation. The README lists the commands needed to recreate each artifact."),
              p("References", "H2x"),
              p("Federal Housing Finance Agency. House Price Index datasets. https://www.fhfa.gov/data/house-price-index", "Small"),
              p("Federal Reserve Bank of St. Louis. FRED economic data. https://fred.stlouisfed.org/", "Small"),
              p("U.S. Census Bureau. American Community Survey summary files. https://www.census.gov/programs-surveys/acs/data/summary-file.html", "Small"),
              p("Zillow Research. Housing market data. https://www.zillow.com/research/data/", "Small"),
              p("Hyndman, R. J., and Athanasopoulos, G. Forecasting: Principles and Practice, third edition. https://otexts.com/fpp3/", "Small"),
              Spacer(1, 0.30 * inch),
              p("Housing affordability is a joint outcome of price, financing cost, and income. Forecasting it responsibly requires both model evidence and transparent scenarios.", "Callout"),
              p("Project links", "H2x"),
              p('Presentation recording: <a href="https://youtu.be/UU0W8stqbhg" color="#1764A0"><u>https://youtu.be/UU0W8stqbhg</u></a>'),
              p('Live dashboard: <a href="https://housing-affordability-lab.streamlit.app/" color="#1764A0"><u>https://housing-affordability-lab.streamlit.app/</u></a>')]

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(GRAY)
        canvas.drawString(0.7 * inch, 0.42 * inch, "Can I Afford to Buy?")
        canvas.drawRightString(7.8 * inch, 0.42 * inch, str(doc.page))
        canvas.restoreState()

    doc = SimpleDocTemplate(str(OUT), pagesize=letter, rightMargin=0.65 * inch, leftMargin=0.65 * inch,
                            topMargin=0.58 * inch, bottomMargin=0.62 * inch,
                            title="Can I Afford to Buy?", author="")
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    print(f"Wrote report to {OUT}")


if __name__ == "__main__":
    main()

