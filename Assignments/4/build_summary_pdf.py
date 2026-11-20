from pathlib import Path
import csv
import json

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, KeepTogether


root = Path(__file__).resolve().parent
work = root / "work"
output = root / "Sub" / "Assignment04_Executive_Summary.pdf"
summary = json.loads((work / "summary.json").read_text())

with (work / "forecast_metrics.csv").open() as f:
    metrics = list(csv.DictReader(f))
with (work / "ols_coefficients.csv").open() as f:
    coefs = list(csv.DictReader(f))

full = {r["Variable"]: r for r in coefs if r["Model"] == "Full structural model"}
selected = {r["Variable"]: r for r in coefs if r["Model"] == "Selected structural model"}

doc = SimpleDocTemplate(
    str(output), pagesize=letter,
    rightMargin=0.48 * inch, leftMargin=0.48 * inch,
    topMargin=0.38 * inch, bottomMargin=0.34 * inch,
)
styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="TitleA4", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=17, leading=20, textColor=colors.HexColor("#17365D"), spaceAfter=3, alignment=TA_LEFT))
styles.add(ParagraphStyle(name="Meta", parent=styles["Normal"], fontName="Helvetica", fontSize=8.4, leading=10.5, textColor=colors.HexColor("#595959"), spaceAfter=4))
styles.add(ParagraphStyle(name="HeadingA4", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=10.2, leading=12, textColor=colors.HexColor("#17365D"), spaceBefore=3, spaceAfter=2))
styles.add(ParagraphStyle(name="BodyA4", parent=styles["BodyText"], fontName="Helvetica", fontSize=8.25, leading=10.3, spaceAfter=3))
styles.add(ParagraphStyle(name="Small", parent=styles["BodyText"], fontName="Helvetica", fontSize=6.9, leading=8.2, textColor=colors.HexColor("#666666")))

story = [
    Paragraph("Assignment 4: Predicting U.S. Vehicle Sales", styles["TitleA4"]),
    Paragraph("Executive summary | Training: 1976Q2-2024Q2 | Test: 2024Q3-2025Q2 | Target: TOTALSA (millions of vehicles, SAAR)", styles["Meta"]),
    Paragraph("Approach", styles["HeadingA4"]),
    Paragraph(
        "Seven FRED series were aligned to calendar quarters. Trending positive levels were converted to log differences; interest and unemployment rates were first-differenced. ADF and KPSS tests were reported before and after transformation. The structural OLS began with all six predictors and used backward elimination with Newey-West p-values at the 10% threshold. Each retained predictor was forecast separately with an AIC-selected ARMA model. The reduced-form model used an AIC-selected ARIMA on log sales, and the dynamic model used a BIC-selected ARDL lag structure. All valid forecasts use information available through 2024Q2.",
        styles["BodyA4"],
    ),
]

coef_data = [["Predictor", "Full model", "Selected model", "Change in inference"]]
for name in ["NASDAQ Composite", "Unemployment rate"]:
    f = full[name]
    s = selected[name]
    coef_data.append([
        name,
        f"{float(f['Coefficient']):.3f}{f['Significance']}",
        f"{float(s['Coefficient']):.3f}{s['Significance']}",
        "Remains significant; magnitude " + ("increases" if abs(float(s["Coefficient"])) > abs(float(f["Coefficient"])) else "decreases"),
    ])
coef_table = Table(coef_data, colWidths=[1.35*inch, .9*inch, .95*inch, 3.55*inch], repeatRows=1)
coef_table.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#17365D")),
    ("TEXTCOLOR", (0,0), (-1,0), colors.white),
    ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTNAME", (0,1), (-1,-1), "Helvetica"),
    ("FONTSIZE", (0,0), (-1,-1), 7.2),
    ("LEADING", (0,0), (-1,-1), 8.5),
    ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#F2F6FA")]),
    ("GRID", (0,0), (-1,-1), .35, colors.HexColor("#B4C7E7")),
    ("LEFTPADDING", (0,0), (-1,-1), 4), ("RIGHTPADDING", (0,0), (-1,-1), 4),
    ("TOPPADDING", (0,0), (-1,-1), 3), ("BOTTOMPADDING", (0,0), (-1,-1), 3),
]))
story += [
    Paragraph("Variable selection and coefficient stability", styles["HeadingA4"]),
    coef_table,
    Paragraph("Removed after HAC p-values exceeded 0.10: payroll employment, house prices, gasoline CPI, and the federal funds rate.", styles["Small"]),
    Spacer(1, 2),
]

metric_map = {r["Model"]: r for r in metrics}
order = ["Structural (forecasted inputs)", "Dynamic ARDL", "Reduced-form ARIMA", "Seasonal naive", "Structural (known inputs, benchmark only)"]
labels = {"Structural (forecasted inputs)": "Structural OLS", "Dynamic ARDL": "Dynamic ARDL", "Reduced-form ARIMA": "Reduced-form ARIMA", "Seasonal naive": "Seasonal naive", "Structural (known inputs, benchmark only)": "Known-input benchmark"}
metric_data = [["Model", "RMSE\n(million SAAR)", "Mean absolute error\n(vehicles/quarter)", "Bias\n(vehicles/quarter)"]]
for name in order:
    r = metric_map[name]
    metric_data.append([
        labels[name],
        f"{float(r['RMSE (million vehicles, SAAR)']):.3f}",
        f"{float(r['Mean absolute quarterly error (vehicles)']):,.0f}",
        f"{float(r['Bias (vehicles per quarter)']):,.0f}",
    ])
metric_table = Table(metric_data, colWidths=[2.25*inch, 1.22*inch, 1.75*inch, 1.45*inch], repeatRows=1)
metric_table.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#17365D")),
    ("TEXTCOLOR", (0,0), (-1,0), colors.white),
    ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTNAME", (0,1), (-1,-1), "Helvetica"),
    ("FONTSIZE", (0,0), (-1,-1), 7.3),
    ("LEADING", (0,0), (-1,-1), 8.5),
    ("ALIGN", (1,1), (-1,-1), "RIGHT"),
    ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
    ("BACKGROUND", (0,1), (-1,1), colors.HexColor("#E2F0D9")),
    ("ROWBACKGROUNDS", (0,2), (-1,-1), [colors.white, colors.HexColor("#F2F6FA")]),
    ("GRID", (0,0), (-1,-1), .35, colors.HexColor("#B4C7E7")),
    ("LEFTPADDING", (0,0), (-1,-1), 4), ("RIGHTPADDING", (0,0), (-1,-1), 4),
    ("TOPPADDING", (0,0), (-1,-1), 3), ("BOTTOMPADDING", (0,0), (-1,-1), 3),
]))
story += [Paragraph("Out-of-sample accuracy", styles["HeadingA4"]), metric_table, Spacer(1, 3)]

img = Image(str(work / "summary_forecast.png"), width=6.75*inch, height=2.30*inch)
story += [img]

best_name = summary["best_valid_model"]
best_rmse = summary["best_valid_rmse"]
best_mae = summary["best_valid_mae_vehicles"]
oracle_delta = summary["oracle_rmse_change_pct"]
interpretation = (
    f"<b>Conclusion.</b> The structural OLS was the best valid real-time model, with RMSE {best_rmse:.3f} million vehicles SAAR and mean absolute error {best_mae:,.0f} vehicles per quarter. "
    "NASDAQ growth had a positive association with vehicle-sales growth, while an increase in unemployment had a negative association. The ARDL selected one sales-growth lag and no predictor lags; it was close to OLS but did not improve the test RMSE. The direct ARIMA had the largest error and underpredicted every test quarter. "
    f"Using the now-known predictor values did not improve this sample: its RMSE was {abs(oracle_delta):.1f}% higher than the real-time structural forecast. This is plausible because actual inputs cannot correct omitted shocks or coefficient error, and the forecasted inputs happened to offset some of those errors."
)
story += [Paragraph(interpretation, styles["BodyA4"])]
story += [Paragraph(
    "Significance: *** p&lt;0.01, ** p&lt;0.05, * p&lt;0.10. Source: Federal Reserve Bank of St. Louis, FRED series TOTALSA, PAYEMS, DFF, UNRATE, NASDAQCOM, USSTHPI, and CUSR0000SETB01. Forecast errors convert SAAR differences to quarterly vehicles by multiplying by 1,000,000/4.",
    styles["Small"],
)]

doc.build(story)
print(output)
