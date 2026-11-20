from pathlib import Path
import csv
import json

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, Image, KeepTogether


root = Path(__file__).resolve().parent
work = root / "work"
output = root / "Assignment04_Process_Review.pdf"
summary = json.loads((work / "summary.json").read_text())

def read_csv(name):
    with (work / name).open() as handle:
        return list(csv.DictReader(handle))

required_metrics = read_csv("required_metrics.csv")
coef_rows = read_csv("coefficient_comparison.csv")
orders = read_csv("predictor_orders.csv")
selection = read_csv("selection_trace.csv")
explore_metrics = read_csv("exploration_metrics.csv")
monthly_metrics = read_csv("monthly_metrics.csv")

doc = SimpleDocTemplate(str(output), pagesize=letter, rightMargin=.62*inch, leftMargin=.62*inch, topMargin=.55*inch, bottomMargin=.55*inch)
styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="PRTitle", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=20, leading=24, textColor=colors.HexColor("#17365D"), alignment=TA_LEFT, spaceAfter=8))
styles.add(ParagraphStyle(name="PRSub", parent=styles["Normal"], fontName="Helvetica", fontSize=10, leading=13, textColor=colors.HexColor("#595959"), spaceAfter=12))
styles.add(ParagraphStyle(name="PRH1", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=15, leading=18, textColor=colors.HexColor("#17365D"), spaceBefore=7, spaceAfter=5))
styles.add(ParagraphStyle(name="PRH2", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=11, leading=14, textColor=colors.HexColor("#2F5597"), spaceBefore=6, spaceAfter=3))
styles.add(ParagraphStyle(name="PRBody", parent=styles["BodyText"], fontName="Helvetica", fontSize=9.2, leading=12.2, spaceAfter=5))
styles.add(ParagraphStyle(name="PRSmall", parent=styles["BodyText"], fontName="Helvetica", fontSize=7.4, leading=9.2, textColor=colors.HexColor("#666666")))
styles.add(ParagraphStyle(name="PRCall", parent=styles["BodyText"], fontName="Helvetica-Bold", fontSize=9.2, leading=12, textColor=colors.HexColor("#17365D"), backColor=colors.HexColor("#EAF2F8"), borderPadding=7, spaceBefore=5, spaceAfter=7))

def footer(canvas, document):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.HexColor("#777777"))
    canvas.drawString(.62*inch, .30*inch, "Assignment 4 process review - not a submission file")
    canvas.drawRightString(7.88*inch, .30*inch, f"Page {document.page}")
    canvas.restoreState()

def styled_table(data, widths, font=7.4):
    table = Table(data, colWidths=widths, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#17365D")),
        ("TEXTCOLOR", (0,0), (-1,0), colors.white),
        ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTNAME", (0,1), (-1,-1), "Helvetica"),
        ("FONTSIZE", (0,0), (-1,-1), font),
        ("VALIGN", (0,0), (-1,-1), "TOP"),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#F4F7FA")]),
        ("GRID", (0,0), (-1,-1), .35, colors.HexColor("#B4C7E7")),
        ("LEFTPADDING", (0,0), (-1,-1), 4), ("RIGHTPADDING", (0,0), (-1,-1), 4),
        ("TOPPADDING", (0,0), (-1,-1), 3), ("BOTTOMPADDING", (0,0), (-1,-1), 3),
    ]))
    return table

story = [
    Paragraph("Assignment 4 Process Review", styles["PRTitle"]),
    Paragraph("How the required analysis was structured, why each modeling choice was made, what tradeoffs were accepted, and what was added under Further Inspection", styles["PRSub"]),
    Paragraph("Purpose of this review", styles["PRH1"]),
    Paragraph(
        "This memo is a review aid, not a submission artifact. It records the modeling rationale and quality-control decisions behind the executed notebook, executive summary, and CRISP-DM tracker. It explains the work at a level that allows the analysis to be audited or reproduced later without relying on memory.",
        styles["PRBody"],
    ),
    Paragraph("The correction that shaped the final structure", styles["PRH2"]),
    Paragraph(
        "The first version moved too quickly to backward selection and treated the smaller model as the main answer. That analysis was defensible as exploration, but it did not foreground the instructor's requested workflow. The corrected version now completes the prescribed analysis first with every listed predictor. Only after Parts A-C are complete does the notebook introduce selection, tuned lags, benchmarks, known inputs, and monthly frequency under the explicit heading Further Inspection.",
        styles["PRBody"],
    ),
    Paragraph("Rule used throughout: required work first; enhancements second; labels prevent the two from being confused.", styles["PRCall"]),
    Paragraph("Assignment-to-notebook map", styles["PRH2"]),
    styled_table([
        ["Assignment instruction", "Implementation", "Evidence shown"],
        ["Import TOTALSA plus six predictors", "fredapi retrieves all seven named FRED series", "Series dictionary and downloaded head/tail"],
        ["Visualize all variables", "Seven quarterly small-multiple plots", "Test period shaded"],
        ["Convert to quarterly", "Calendar-quarter mean for daily/monthly data; HPI remains quarterly", "Frequency explanation and aligned table"],
        ["1976Q2-2024Q2 train", "Fixed PeriodIndex boundaries", "Printed first/last quarter and explicit constants"],
        ["Test and transform stationarity", "ADF and KPSS; log differences for positive levels; first differences for rates", "Before/after p-value table"],
        ["Part A structural OLS", "All six assigned predictors enter the required model", "HAC coefficient table with stars"],
        ["Forecast explanatory variables", "Each of all six predictors receives an AIC-selected ARMA forecast", "Order table and no-leakage forecast code"],
        ["Part B reduced form", "ARMA on stationary sales growth, restored to TOTALSA levels", "Candidate-order table and forecast"],
        ["Part C dynamic regression", "One lag of sales growth plus all six current predictors", "Coefficient table and recursive forecast"],
        ["Forecast errors in vehicles", "SAAR error multiplied by 1,000,000/4", "Quarter-level signed and absolute errors"],
    ], [2.0*inch, 2.85*inch, 2.25*inch], 7.0),
    PageBreak(),
    Paragraph("1. Data and frequency decisions", styles["PRH1"]),
    Paragraph("Why quarterly frequency", styles["PRH2"]),
    Paragraph(
        "The source frequencies are mixed: DFF and NASDAQCOM are daily; TOTALSA, PAYEMS, UNRATE, and gasoline CPI are monthly; USSTHPI is quarterly. Quarterly aggregation creates one common time index without inventing high-frequency housing observations. It also reduces daily noise and aligns the analysis with the instructor's requested train and test quarters.",
        styles["PRBody"],
    ),
    Paragraph("Aggregation tradeoff", styles["PRH2"]),
    Paragraph(
        "Quarterly means preserve the average economic condition during each quarter but smooth within-quarter turning points. TOTALSA is already a seasonally adjusted annualized rate, so its quarterly mean remains an annualized rate rather than a quarterly count. This is why forecast errors are divided by four when translated into approximate vehicles sold during a quarter.",
        styles["PRBody"],
    ),
    Paragraph("Stationarity choice", styles["PRH2"]),
    Paragraph(
        "Trending levels can generate apparently strong regressions even when variables are unrelated. ADF and KPSS were used together because their null hypotheses point in opposite directions. Vehicle sales, payrolls, NASDAQ, house prices, and gasoline CPI are positive levels, so log differences provide approximate growth rates. Federal funds and unemployment are already rates, so ordinary first differences preserve percentage-point meaning.",
        styles["PRBody"],
    ),
    Paragraph("No imputation in the required quarterly sample", styles["PRH2"]),
    Paragraph(
        "The seven series were joined on their complete common quarterly range. The first transformation-induced missing row was dropped. No model input was filled with an estimated value. This keeps preprocessing easy to audit and avoids allowing an imputation model to influence the holdout forecast.",
        styles["PRBody"],
    ),
    Paragraph("2. Required model design", styles["PRH1"]),
    Paragraph("Part A: full structural OLS", styles["PRH2"]),
    Paragraph(
        "All six assigned predictors enter the required equation. Newey-West/HAC standard errors with four lags support inference in quarterly data when residual variance or serial dependence remains. HAC changes standard errors and p-values, not the OLS point forecasts. The full model is retained as the assignment answer even though four predictors are not statistically significant.",
        styles["PRBody"],
    ),
    Paragraph("Part B: direct reduced-form ARMA", styles["PRH2"]),
    Paragraph(
        "The assignment calls for ARMA on vehicle sales. Because stationarity is also required, ARMA is fitted to log sales growth, not the trending level. Candidate p and q values from zero through three are compared by AIC. Forecasted growth is accumulated from the last observed 2024Q2 sales level so predictions can be compared with TOTALSA actuals.",
        styles["PRBody"],
    ),
    Paragraph("Part C: exact one-lag mixed form", styles["PRH2"]),
    Paragraph(
        "The required dynamic equation uses one lag of stationary sales growth plus current values of all six transformed predictors. Its forecast is recursive: the predicted sales growth for one quarter becomes the lag used in the next quarter. Forecasted predictor paths from Part A are reused, which prevents test-period leakage.",
        styles["PRBody"],
    ),
    PageBreak(),
    Paragraph("3. Real-time forecasting and leakage control", styles["PRH1"]),
    Paragraph("Information cutoff", styles["PRH2"]),
    Paragraph(
        "Every valid forecast is constructed as if the analyst were standing at the end of 2024Q2. Actual explanatory-variable observations from 2024Q3-2025Q2 are excluded from Parts A and C, even though they are now available. Each assigned predictor is forecast individually with an ARMA model selected only from training data.",
        styles["PRBody"],
    ),
    Paragraph("Predictor ARMA orders", styles["PRH2"]),
    styled_table(
        [["Predictor", "Selected order", "AIC", "Candidates"]] +
        [[r["Predictor"], r["Selected order"], f"{float(r['AIC']):.2f}", r["Candidates tried"]] for r in orders],
        [2.45*inch, 1.35*inch, 1.25*inch, 1.10*inch], 7.4,
    ),
    Paragraph("Required holdout results", styles["PRH2"]),
    styled_table(
        [["Model", "RMSE (million SAAR)", "MAE (vehicles/quarter)", "Bias (vehicles/quarter)"]] +
        [[r["Model"], f"{float(r['RMSE (million vehicles, SAAR)']):.3f}", f"{float(r['Mean absolute period error (vehicles)']):,.0f}", f"{float(r['Bias (vehicles per period)']):,.0f}"] for r in required_metrics],
        [2.75*inch, 1.35*inch, 1.55*inch, 1.45*inch], 7.1,
    ),
    Spacer(1, 7),
    Image(str(work / "summary_forecast.png"), width=6.9*inch, height=2.22*inch),
    Paragraph(
        "Interpretation: Part A has the lowest required-model RMSE. All three required models have negative average bias, especially after 2024Q3, so they underpredict the stronger observed sales levels in late 2024 and 2025. The close RMSE values also caution against claiming a decisive winner from only four holdout quarters.",
        styles["PRBody"],
    ),
    PageBreak(),
    Paragraph("4. Significance and coefficient magnitude", styles["PRH1"]),
    Paragraph(
        "The instructor specifically asks which predictors change statistical significance and magnitude. The comparison is made between the full Part A model and the required Part C dynamic regression. This is the cleanest like-for-like comparison because both contain every assigned predictor; Part C additionally controls for lagged sales growth.",
        styles["PRBody"],
    ),
    styled_table(
        [["Predictor", "Part A coef.", "Part A p", "Part C coef.", "Part C p", "Magnitude change"]] +
        [[r["Predictor"], f"{float(r['Part A coefficient']):.3f}{r['Part A stars']}", f"{float(r['Part A p-value']):.3f}", f"{float(r['Part C coefficient']):.3f}{r['Part C stars']}", f"{float(r['Part C p-value']):.3f}", f"{float(r['Magnitude change']):+.3f}"] for r in coef_rows],
        [1.55*inch, .95*inch, .80*inch, .95*inch, .80*inch, 1.10*inch], 7.1,
    ),
    Paragraph("What changed", styles["PRH2"]),
    Paragraph(
        "NASDAQ remains positive and significant at the 1% level, and its coefficient is nearly unchanged. Unemployment remains negative; its absolute coefficient increases from about 0.054 to 0.059 and its significance strengthens from 5% to 1%. Payroll employment, house prices, gasoline CPI, and the federal funds rate remain nonsignificant. Their coefficient changes should not be overinterpreted because the confidence intervals include zero.",
        styles["PRBody"],
    ),
    Paragraph("Economic interpretation boundary", styles["PRH2"]),
    Paragraph(
        "The coefficients are predictive associations in transformed time-series data. They do not establish causal effects. The signs for NASDAQ and unemployment are economically plausible, but omitted factors, revisions, and structural breaks may affect both significance and forecast performance.",
        styles["PRBody"],
    ),
    Paragraph("5. Further Inspection", styles["PRH1"]),
    Paragraph("Backward selection", styles["PRH2"]),
    Paragraph(
        "The exploratory selection starts from the same six-variable model and removes the largest HAC p-value above 0.10. The sequence is federal funds, gasoline CPI, payroll employment, and house prices. NASDAQ and unemployment remain. Keeping the path visible is important because it shows that the reduced model was derived rather than assumed in advance.",
        styles["PRBody"],
    ),
    styled_table(
        [["Step", "Largest p", "Decision", "Adjusted R-squared"]] +
        [[r["Step"], f"{float(r['Largest p-value']):.3f}", r["Decision"], f"{float(r['Adjusted R-squared']):.3f}"] for r in selection],
        [.55*inch, 1.0*inch, 3.1*inch, 1.35*inch], 7.4,
    ),
    PageBreak(),
    Paragraph("Further Inspection results and tradeoffs", styles["PRH1"]),
    styled_table(
        [["Exploratory model", "RMSE (million SAAR)", "Mean absolute vehicles/quarter"]] +
        [[r["Model"], f"{float(r['RMSE (million vehicles, SAAR)']):.3f}", f"{float(r['Mean absolute period error (vehicles)']):,.0f}"] for r in explore_metrics],
        [3.1*inch, 1.55*inch, 2.05*inch], 7.4,
    ),
    Paragraph("Smaller structural model", styles["PRH2"]),
    Paragraph(
        "The selected structural model improves RMSE from 0.555 to 0.537 million SAAR. This is useful evidence for parsimony, but it remains exploratory because the assignment-first model intentionally retains all listed predictors. Selection also introduces model-selection uncertainty that ordinary post-selection p-values do not fully capture.",
        styles["PRBody"],
    ),
    Paragraph("Tuned dynamic model", styles["PRH2"]),
    Paragraph(
        "A BIC grid over one to four sales lags and zero to two predictor lags selects ARDL(1,0) with the selected predictors. Its RMSE is 0.568, so extra lag searching does not beat the smaller structural OLS in this holdout.",
        styles["PRBody"],
    ),
    Paragraph("Known-input diagnostic", styles["PRH2"]),
    Paragraph(
        "Using actual test-period NASDAQ and unemployment changes produces RMSE 0.590, worse than using their forecasts. This does not mean forecasted inputs are inherently better. Forecast errors can accidentally offset omitted-variable and coefficient errors. The known-input result is labeled diagnostic only because the assignment explicitly asks us to pretend those values are unavailable.",
        styles["PRBody"],
    ),
    Paragraph("Monthly sensitivity", styles["PRH2"]),
    Paragraph(
        f"The monthly structural model has RMSE {float(monthly_metrics[0]['RMSE (million vehicles, SAAR)']):.3f} million SAAR and mean absolute error {float(monthly_metrics[0]['Mean absolute period error (vehicles)']):,.0f} vehicles per month. Quarterly USSTHPI is carried forward within each quarter, so this sensitivity adds monthly timing for most series but no new monthly housing information. The vehicle-count error is divided by 12 and is therefore not directly comparable with quarterly vehicle-count error divided by four.",
        styles["PRBody"],
    ),
    Paragraph("Seasonal-naive benchmark", styles["PRH2"]),
    Paragraph(
        "The seasonal-naive RMSE of 0.712 is worse than the required models and the selected structural model. This supports the conclusion that the modeled relationships add forecast value in this particular holdout, while the short test period still limits confidence.",
        styles["PRBody"],
    ),
    Paragraph("6. Quality-control checklist", styles["PRH1"]),
    styled_table([
        ["Check", "Result"],
        ["All assignment variables included before exploration", "Passed"],
        ["All seven variables visualized", "Passed"],
        ["Quarterly train/test dates match instructions", "Passed"],
        ["ADF and KPSS shown before and after transformation", "Passed"],
        ["All six predictors forecast without test leakage", "Passed"],
        ["Parts A, B, and C evaluated against the same actuals", "Passed"],
        ["Vehicle-count conversion shown explicitly", "Passed"],
        ["Coefficient significance and magnitude compared", "Passed"],
        ["Exploration clearly separated and labeled", "Passed"],
        ["Notebook outputs retained; no execution errors", "Passed"],
        ["FRED API key absent from submission files", "Passed"],
        ["Executive summary remains one page", "Passed"],
    ], [5.7*inch, 1.0*inch], 8.0),
    Paragraph("Files and review order", styles["PRH2"]),
    Paragraph(
        "Review the executed notebook first for calculations and complete output. Review the one-page executive summary second for the submission narrative. Review the CRISP-DM tracker third for project documentation. This process memo should remain in the Assignment 4 parent folder and should not be submitted unless the instructor requests supporting documentation.",
        styles["PRBody"],
    ),
    Paragraph("Source: Federal Reserve Bank of St. Louis FRED series TOTALSA, PAYEMS, DFF, UNRATE, NASDAQCOM, USSTHPI, and CUSR0000SETB01. Assignment requirements: Assignment04_MEB20260829-1.pdf.", styles["PRSmall"]),
]

doc.build(story, onFirstPage=footer, onLaterPages=footer)
print(output)
