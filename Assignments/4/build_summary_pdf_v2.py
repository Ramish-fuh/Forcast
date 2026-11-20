from pathlib import Path
import csv
import json

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image


root = Path(__file__).resolve().parent
work = root / "work"
output = root / "Sub" / "Assignment04_Executive_Summary.pdf"
summary = json.loads((work / "summary.json").read_text())

def read_csv(name):
    with (work / name).open() as handle:
        return list(csv.DictReader(handle))

required_metrics = read_csv("required_metrics.csv")
coef_rows = read_csv("coefficient_comparison.csv")
explore_metrics = read_csv("exploration_metrics.csv")
monthly_metrics = read_csv("monthly_metrics.csv")

doc = SimpleDocTemplate(
    str(output), pagesize=letter,
    rightMargin=.44*inch, leftMargin=.44*inch, topMargin=.34*inch, bottomMargin=.30*inch,
)
styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="A4Title", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=16.5, leading=19, textColor=colors.HexColor("#17365D"), spaceAfter=2, alignment=TA_LEFT))
styles.add(ParagraphStyle(name="A4Meta", parent=styles["Normal"], fontName="Helvetica", fontSize=8.0, leading=9.5, textColor=colors.HexColor("#595959"), spaceAfter=3))
styles.add(ParagraphStyle(name="A4Head", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=9.8, leading=11, textColor=colors.HexColor("#17365D"), spaceBefore=2, spaceAfter=2))
styles.add(ParagraphStyle(name="A4Body", parent=styles["BodyText"], fontName="Helvetica", fontSize=7.7, leading=9.4, spaceAfter=2))
styles.add(ParagraphStyle(name="A4Small", parent=styles["BodyText"], fontName="Helvetica", fontSize=6.6, leading=7.7, textColor=colors.HexColor("#606060")))

story = [
    Paragraph("Assignment 4: Predicting U.S. Vehicle Sales", styles["A4Title"]),
    Paragraph("Executive summary | Train: 1976Q2-2024Q2 | Test: 2024Q3-2025Q2 | TOTALSA in millions of vehicles, SAAR", styles["A4Meta"]),
    Paragraph("Required approach", styles["A4Head"]),
    Paragraph(
        "All six assigned FRED predictors were included before any exploration: payroll employment, federal funds rate, unemployment, NASDAQ Composite, house prices, and gasoline CPI. Mixed frequencies were averaged to quarters. Positive levels were log-differenced; rates were first-differenced; ADF and KPSS results supported the stationary transformations. Part A used full structural OLS and separately forecast all six predictors with AIC-selected ARMA models. Part B fit ARMA directly to stationary sales growth. Part C implemented one lag of sales growth plus all six current predictors. No valid forecast used test-period predictor values.",
        styles["A4Body"],
    ),
]

coef_data = [["Predictor", "Part A coef.", "Part A sig.", "Part C coef.", "Part C sig.", "Magnitude change"]]
for row in coef_rows:
    coef_data.append([
        row["Predictor"], f"{float(row['Part A coefficient']):.3f}", row["Part A stars"] or "-",
        f"{float(row['Part C coefficient']):.3f}", row["Part C stars"] or "-",
        f"{float(row['Magnitude change']):+.3f}",
    ])
coef_table = Table(coef_data, colWidths=[1.53*inch, .83*inch, .72*inch, .83*inch, .72*inch, 1.12*inch], repeatRows=1)
coef_table.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#17365D")),
    ("TEXTCOLOR", (0,0), (-1,0), colors.white), ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTNAME", (0,1), (-1,-1), "Helvetica"), ("FONTSIZE", (0,0), (-1,-1), 6.7),
    ("ALIGN", (1,1), (-1,-1), "RIGHT"), ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#F2F6FA")]),
    ("GRID", (0,0), (-1,-1), .3, colors.HexColor("#B4C7E7")),
    ("LEFTPADDING", (0,0), (-1,-1), 3), ("RIGHTPADDING", (0,0), (-1,-1), 3),
    ("TOPPADDING", (0,0), (-1,-1), 2.2), ("BOTTOMPADDING", (0,0), (-1,-1), 2.2),
]))
story += [Paragraph("Predictor significance and magnitude", styles["A4Head"]), coef_table]

metric_data = [["Required model", "RMSE\n(million SAAR)", "Mean absolute error\n(vehicles/quarter)", "Bias\n(vehicles/quarter)"]]
short = {
    "Part A structural OLS (all assigned predictors)": "Part A structural OLS",
    "Part B reduced-form ARMA": "Part B reduced-form ARMA",
    "Part C dynamic regression (all assigned predictors)": "Part C dynamic regression",
}
for row in required_metrics:
    metric_data.append([
        short[row["Model"]], f"{float(row['RMSE (million vehicles, SAAR)']):.3f}",
        f"{float(row['Mean absolute period error (vehicles)']):,.0f}",
        f"{float(row['Bias (vehicles per period)']):,.0f}",
    ])
metric_table = Table(metric_data, colWidths=[2.28*inch, 1.15*inch, 1.77*inch, 1.35*inch], repeatRows=1)
metric_table.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#17365D")),
    ("TEXTCOLOR", (0,0), (-1,0), colors.white), ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTNAME", (0,1), (-1,-1), "Helvetica"), ("FONTSIZE", (0,0), (-1,-1), 6.9),
    ("ALIGN", (1,1), (-1,-1), "RIGHT"), ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
    ("BACKGROUND", (0,1), (-1,1), colors.HexColor("#E2F0D9")),
    ("ROWBACKGROUNDS", (0,2), (-1,-1), [colors.white, colors.HexColor("#F2F6FA")]),
    ("GRID", (0,0), (-1,-1), .3, colors.HexColor("#B4C7E7")),
    ("LEFTPADDING", (0,0), (-1,-1), 3), ("RIGHTPADDING", (0,0), (-1,-1), 3),
    ("TOPPADDING", (0,0), (-1,-1), 2.4), ("BOTTOMPADDING", (0,0), (-1,-1), 2.4),
]))
story += [Paragraph("Required out-of-sample results", styles["A4Head"]), metric_table, Spacer(1, 2)]
story.append(Image(str(work / "summary_forecast.png"), width=6.62*inch, height=2.13*inch))

best_required = min(required_metrics, key=lambda x: float(x["RMSE (million vehicles, SAAR)"]))
selected = next(x for x in explore_metrics if x["Model"] == "Selected structural model")
monthly = monthly_metrics[0]
story += [
    Paragraph("Findings", styles["A4Head"]),
    Paragraph(
        f"Part A was the best required model (RMSE {float(best_required['RMSE (million vehicles, SAAR)']):.3f}; mean absolute error {float(best_required['Mean absolute period error (vehicles)']):,.0f} vehicles per quarter). NASDAQ remained positive and significant at 1% in Parts A and C. Unemployment remained negative and strengthened from 5% significance in Part A to 1% in Part C; its absolute coefficient increased from 0.054 to 0.059. The other four assigned predictors remained nonsignificant. All three required models underpredicted on average.",
        styles["A4Body"],
    ),
    Paragraph("Further Inspection", styles["A4Head"]),
    Paragraph(
        f"After the required analysis, transparent backward selection retained NASDAQ and unemployment and modestly improved structural RMSE to {float(selected['RMSE (million vehicles, SAAR)']):.3f}. A tuned dynamic model, seasonal-naive benchmark, known-input diagnostic, and monthly sensitivity were also evaluated. Monthly structural RMSE was {float(monthly['RMSE (million vehicles, SAAR)']):.3f} million SAAR; its lower vehicle-per-period error is not directly comparable because it is divided across 12 months rather than four quarters.",
        styles["A4Body"],
    ),
    Paragraph(
        "Significance: *** p&lt;0.01, ** p&lt;0.05, * p&lt;0.10. Sources: FRED TOTALSA, PAYEMS, DFF, UNRATE, NASDAQCOM, USSTHPI, and CUSR0000SETB01. Quarterly vehicle error equals the SAAR difference times 1,000,000/4.",
        styles["A4Small"],
    ),
]

doc.build(story)
print(output)
