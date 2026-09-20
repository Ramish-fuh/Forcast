from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    Image,
    KeepTogether,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)


ROOT = Path("/Users/shuramish/Documents/Harvard/Forcast")
DATA = ROOT / "Assignments/1/Data and Script 2/Health in America Covid19 Variation"
OUT = ROOT / "output/pdf/Assignment01_PartB_Final.pdf"
OUT.parent.mkdir(parents=True, exist_ok=True)

PAGE_W, PAGE_H = letter
MARGIN_X = 0.7 * inch
MARGIN_TOP = 0.62 * inch
MARGIN_BOTTOM = 0.58 * inch


def footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#D8DEE8"))
    canvas.setLineWidth(0.5)
    canvas.line(MARGIN_X, 0.43 * inch, PAGE_W - MARGIN_X, 0.43 * inch)
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#667085"))
    canvas.drawString(MARGIN_X, 0.25 * inch, "Assignment 1 - Part B")
    canvas.drawRightString(PAGE_W - MARGIN_X, 0.25 * inch, f"Page {doc.page}")
    canvas.restoreState()


doc = BaseDocTemplate(
    str(OUT),
    pagesize=letter,
    leftMargin=MARGIN_X,
    rightMargin=MARGIN_X,
    topMargin=MARGIN_TOP,
    bottomMargin=MARGIN_BOTTOM,
    title="Assignment 1 - Part B: Updated COVID-19 Mortality Models",
    author="",
    subject="County-level Models 1 and 5 using deaths through December 31, 2022",
)
frame = Frame(
    MARGIN_X,
    MARGIN_BOTTOM,
    PAGE_W - 2 * MARGIN_X,
    PAGE_H - MARGIN_TOP - MARGIN_BOTTOM,
    id="main",
)
doc.addPageTemplates(PageTemplate(id="standard", frames=[frame], onPage=footer))

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(
    name="ReportTitle",
    parent=styles["Title"],
    fontName="Helvetica-Bold",
    fontSize=18,
    leading=22,
    alignment=TA_LEFT,
    textColor=colors.HexColor("#17365D"),
    spaceAfter=5,
))
styles.add(ParagraphStyle(
    name="Subtitle",
    parent=styles["Normal"],
    fontName="Helvetica",
    fontSize=9.5,
    leading=12,
    textColor=colors.HexColor("#475467"),
    spaceAfter=10,
))
styles.add(ParagraphStyle(
    name="Section",
    parent=styles["Heading2"],
    fontName="Helvetica-Bold",
    fontSize=11.5,
    leading=14,
    textColor=colors.HexColor("#17365D"),
    spaceBefore=5,
    spaceAfter=3,
))
styles.add(ParagraphStyle(
    name="BodyCompact",
    parent=styles["BodyText"],
    fontName="Helvetica",
    fontSize=9.2,
    leading=12.1,
    alignment=TA_LEFT,
    textColor=colors.HexColor("#1D2939"),
    spaceAfter=5,
))
styles.add(ParagraphStyle(
    name="SmallNote",
    parent=styles["BodyText"],
    fontName="Helvetica",
    fontSize=7.5,
    leading=9.3,
    textColor=colors.HexColor("#667085"),
    spaceAfter=2,
))
styles.add(ParagraphStyle(
    name="AppendixTitle",
    parent=styles["Title"],
    fontName="Helvetica-Bold",
    fontSize=16,
    leading=20,
    textColor=colors.HexColor("#17365D"),
    spaceAfter=10,
))
styles.add(ParagraphStyle(
    name="Caption",
    parent=styles["BodyText"],
    fontName="Helvetica-Bold",
    fontSize=9,
    leading=11,
    alignment=TA_CENTER,
    textColor=colors.HexColor("#344054"),
    spaceBefore=5,
))


def P(text, style="BodyCompact"):
    return Paragraph(text, styles[style])


story = []

# Page 1: one-page executive summary.
story += [
    P("Assignment 1 - Part B", "ReportTitle"),
    P("Executive Summary | Updated county COVID-19 mortality through December 31, 2022", "Subtitle"),
    P("Objective and method", "Section"),
    P(
        "This analysis evaluates whether the county-level predictors of COVID-19 mortality identified through "
        "January 23, 2021 remained important when the dependent variable was replaced with cumulative deaths "
        "through December 31, 2022. The assignment's <font name='Courier'>covid_deaths_new.csv</font> corresponds "
        "to the supplied <font name='Courier'>covid_deaths_usafacts_Jul2023.csv</font>. County deaths were converted "
        "to deaths per one million residents. Models 1 and 5 were then re-estimated with every explanatory variable "
        "held at its original value; Model 5 additionally includes state fixed effects."
    ),
    P("Model performance", "Section"),
    P(
        "The updated Model 1 uses 2,691 complete observations and has an adjusted R-squared of 0.494, up from "
        "0.35 in the original report. Updated Model 5 uses 2,828 observations and has an adjusted R-squared of "
        "0.659, up from 0.48. The unchanged predictor sets therefore explain a larger share of cross-county "
        "variation in cumulative mortality through 2022, particularly after accounting for state effects."
    ),
    P("Findings that persisted", "Section"),
    P(
        "The broad conclusions for age, education, work arrangements, politics, and nursing homes remain durable. "
        "The shares of residents ages 85+ and 75-84 remain positively associated with mortality. Latino population "
        "share, single-parent households, public-transit commuting, nursing-home employment, premature mortality, "
        "and low birth weight have significant positive associations in at least one updated model. Human capital, "
        "public insurance, Democratic vote share, working from home, and computer access retain significant negative "
        "associations. Several effects became larger in absolute magnitude. For example, in Model 1 the Democratic "
        "vote coefficient changed from -9.32 to -22.05, working from home from -30.35 to -62.47, computer access "
        "from -22.24 to -43.51, and nursing-home employment from 184.52 to 331.03."
    ),
    P("Findings that changed", "Section"),
    P(
        "Native American and Black population shares lose statistical significance in both updated models. In "
        "Model 1, ages 20-34, poverty, disability, and liquor-store employment also lose significance, while low "
        "birth weight becomes significant. Excess drinking changes from a positive significant coefficient "
        "(+27.94) to a negative significant coefficient (-27.58). In Model 5, median income, excess drinking, and "
        "low birth weight become significant. Florida, Hawaii, Nebraska, and Utah have significant negative state "
        "effects relative to the omitted state category; the original report found no significant state effects."
    ),
    P("Conclusion", "Section"),
    P(
        "The updated evidence supports the original study's central conclusion that mortality differences are "
        "systematically related to age structure, human capital, work arrangements, political context, and nursing-"
        "home exposure. However, the weakened race coefficients and changed socioeconomic and health effects show "
        "that relationships observed early in the pandemic did not all persist through 2022. These regression "
        "coefficients are conditional associations and should not be interpreted as causal effects."
    ),
    Spacer(1, 3),
    P(
        "Sources: USAFacts county COVID-19 deaths; 2019 ACS five-year estimates; William Yu, 'Health in America: "
        "What Explains the Variation in COVID-19 Mortality Rate Across the United States,' UCLA Anderson Forecast, "
        "March 2021, original Models 1 and 5 on printed pages 94 and 96.",
        "SmallNote",
    ),
    PageBreak(),
]

# Page 2: compact comparison appendix.
story += [
    P("Appendix A - Regression Comparison", "AppendixTitle"),
    P(
        "Only the dependent variable changed. Original significance is based on the March 2021 report; updated "
        "significance uses p &lt; 0.05.",
        "SmallNote",
    ),
    Spacer(1, 6),
]

fit_data = [
    ["Model", "Original adj. R2", "Updated adj. R2", "Updated n"],
    ["Model 1", "0.350", "0.494", "2,691"],
    ["Model 5", "0.480", "0.659", "2,828"],
]
fit_table = Table(fit_data, colWidths=[1.35*inch, 1.55*inch, 1.55*inch, 1.15*inch])
fit_table.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#17365D")),
    ("TEXTCOLOR", (0,0), (-1,0), colors.white),
    ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTNAME", (0,1), (-1,-1), "Helvetica"),
    ("FONTSIZE", (0,0), (-1,-1), 8.5),
    ("ALIGN", (1,0), (-1,-1), "CENTER"),
    ("GRID", (0,0), (-1,-1), 0.4, colors.HexColor("#B8C4D6")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#F4F7FB")]),
    ("TOPPADDING", (0,0), (-1,-1), 6),
    ("BOTTOMPADDING", (0,0), (-1,-1), 6),
]))
story += [fit_table, Spacer(1, 14), P("Changes in statistical significance", "Section")]

change_data = [
    ["Model", "Predictor", "Original", "Updated", "Change"],
    ["1", "Age 20-34", "-16.72*", "-25.75", "Lost"],
    ["1", "Native American share", "20.17*", "3.02", "Lost"],
    ["1", "Black share", "15.30*", "2.68", "Lost"],
    ["1", "Poverty", "12.23*", "14.57", "Lost"],
    ["1", "Disability", "-22.41*", "7.74", "Lost; sign reversed"],
    ["1", "Liquor-store employment", "903.72*", "606.24", "Lost"],
    ["1", "Low birth weight", "21.61", "78.43*", "Gained"],
    ["1", "Excess drinking", "27.94*", "-27.58*", "Sign reversed"],
    ["5", "Native American share", "16.25*", "5.36", "Lost"],
    ["5", "Black share", "11.00*", "1.62", "Lost"],
    ["5", "Median income", "0.00", "-0.0096*", "Gained"],
    ["5", "Excess drinking", "-8.89", "-53.73*", "Gained"],
    ["5", "Low birth weight", "0.16", "51.28*", "Gained"],
]
change_table = Table(change_data, colWidths=[0.42*inch, 1.75*inch, 1.05*inch, 1.05*inch, 1.55*inch], repeatRows=1)
change_table.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#17365D")),
    ("TEXTCOLOR", (0,0), (-1,0), colors.white),
    ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTNAME", (0,1), (-1,-1), "Helvetica"),
    ("FONTSIZE", (0,0), (-1,-1), 7.7),
    ("ALIGN", (0,0), (0,-1), "CENTER"),
    ("ALIGN", (2,1), (3,-1), "RIGHT"),
    ("GRID", (0,0), (-1,-1), 0.35, colors.HexColor("#B8C4D6")),
    ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, colors.HexColor("#F4F7FB")]),
    ("TOPPADDING", (0,0), (-1,-1), 4),
    ("BOTTOMPADDING", (0,0), (-1,-1), 4),
]))
story += [change_table, Spacer(1, 8), P("* Statistically significant at the 5% level.", "SmallNote")]

state_data = [
    ["Updated Model 5 state effect", "Coefficient", "p-value"],
    ["Florida", "-2,842", "0.004"],
    ["Hawaii", "-2,402", "0.033"],
    ["Nebraska", "-3,016", "0.002"],
    ["Utah", "-2,594", "0.011"],
]
state_table = Table(state_data, colWidths=[2.55*inch, 1.25*inch, 1.0*inch])
state_table.setStyle(TableStyle([
    ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#DCE6F1")),
    ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
    ("FONTNAME", (0,1), (-1,-1), "Helvetica"),
    ("FONTSIZE", (0,0), (-1,-1), 8),
    ("ALIGN", (1,0), (-1,-1), "RIGHT"),
    ("GRID", (0,0), (-1,-1), 0.35, colors.HexColor("#B8C4D6")),
    ("TOPPADDING", (0,0), (-1,-1), 4),
    ("BOTTOMPADDING", (0,0), (-1,-1), 4),
]))
story += [Spacer(1, 8), state_table, PageBreak()]


def add_map(title, filename, caption):
    path = DATA / filename
    story.extend([
        P(title, "AppendixTitle"),
        Spacer(1, 6),
        Image(str(path), width=7.0*inch, height=4.45*inch),
        P(caption, "Caption"),
        Spacer(1, 8),
        P("Gray counties indicate unavailable or unmatched values in the plotting data.", "SmallNote"),
        PageBreak(),
    ])


add_map(
    "Appendix B - Updated Mortality Map",
    "part_b_death_rate_map.png",
    "Figure B1. County COVID-19 death rate through December 31, 2022 (deciles).",
)
add_map(
    "Appendix C - Original Case-Rate Map",
    "part_b_case_rate_map.png",
    "Figure C1. County COVID-19 case rate through January 23, 2021 (deciles).",
)
add_map(
    "Appendix D - Case-Fatality Map",
    "part_b_case_fatality_map.png",
    "Figure D1. County COVID-19 case-fatality measure using updated deaths and original cases (deciles).",
)

# Avoid a trailing blank page caused by the final PageBreak.
if isinstance(story[-1], PageBreak):
    story.pop()

doc.build(story)
print(OUT)
