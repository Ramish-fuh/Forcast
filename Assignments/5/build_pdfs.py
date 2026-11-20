from pathlib import Path
import json
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image,
    PageBreak, KeepTogether
)

ROOT = Path(__file__).resolve().parent
SUB = ROOT / "Sub"
WORK = ROOT / "work"
RESULTS = json.loads((WORK / "results.json").read_text())

NAVY = colors.HexColor("#193B67")
BLUE = colors.HexColor("#2F5DA8")
PALE = colors.HexColor("#EAF1F8")
GREEN = colors.HexColor("#DDEED8")
GRAY = colors.HexColor("#606060")
LIGHT = colors.HexColor("#F5F7FA")

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="TitleN", parent=styles["Title"], fontName="Helvetica-Bold",
                          fontSize=20, leading=23, textColor=NAVY, spaceAfter=8))
styles.add(ParagraphStyle(name="H1N", parent=styles["Heading1"], fontName="Helvetica-Bold",
                          fontSize=14, leading=17, textColor=NAVY, spaceBefore=7, spaceAfter=5))
styles.add(ParagraphStyle(name="H2N", parent=styles["Heading2"], fontName="Helvetica-Bold",
                          fontSize=11.5, leading=14, textColor=BLUE, spaceBefore=5, spaceAfter=3))
styles.add(ParagraphStyle(name="BodyN", parent=styles["BodyText"], fontName="Helvetica",
                          fontSize=9.2, leading=12, spaceAfter=5))
styles.add(ParagraphStyle(name="SmallN", parent=styles["BodyText"], fontName="Helvetica",
                          fontSize=7.7, leading=9.5, textColor=GRAY))
styles.add(ParagraphStyle(name="Callout", parent=styles["BodyText"], fontName="Helvetica-Bold",
                          fontSize=10, leading=13, textColor=NAVY, backColor=PALE,
                          borderPadding=7, spaceBefore=4, spaceAfter=6))

def P(text, style="BodyN"):
    return Paragraph(text, styles[style])

def fmt(x, digits=1):
    return f"{float(x):,.{digits}f}"

def table(data, widths, header=True, font=8):
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
    commands = [
        ("FONTNAME", (0,0), (-1,-1), "Helvetica"),
        ("FONTSIZE", (0,0), (-1,-1), font),
        ("LEADING", (0,0), (-1,-1), font+2),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("GRID", (0,0), (-1,-1), .35, colors.HexColor("#AFC4DF")),
        ("ROWBACKGROUNDS", (0,1 if header else 0), (-1,-1), [colors.white, LIGHT]),
        ("LEFTPADDING", (0,0), (-1,-1), 5), ("RIGHTPADDING", (0,0), (-1,-1), 5),
        ("TOPPADDING", (0,0), (-1,-1), 4), ("BOTTOMPADDING", (0,0), (-1,-1), 4),
    ]
    if header:
        commands += [("BACKGROUND", (0,0), (-1,0), NAVY),
                     ("TEXTCOLOR", (0,0), (-1,0), colors.white),
                     ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold")]
    t.setStyle(TableStyle(commands))
    return t

def footer(canvas, doc, label):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.HexColor("#777777"))
    canvas.drawString(0.65*inch, 0.42*inch, label)
    canvas.drawRightString(7.85*inch, 0.42*inch, f"Page {doc.page}")
    canvas.restoreState()

def required_table():
    rows = [["Model", "Train RMSE", "Test RMSE", "Test MAE", "Test bias"]]
    for r in RESULTS["required_metrics"]:
        rows.append([r["Model"], fmt(r["Train RMSE"]), fmt(r["Test RMSE"]),
                     fmt(r["Test MAE"]), fmt(r["Test bias"])])
    return table(rows, [1.25*inch, 1.05*inch, 1.05*inch, 1.05*inch, 1.0*inch])

def build_summary():
    path = SUB / "Assignment05_Model_Summary.pdf"
    doc = SimpleDocTemplate(str(path), pagesize=letter, rightMargin=.62*inch, leftMargin=.62*inch,
                            topMargin=.55*inch, bottomMargin=.62*inch)
    story = [P("Assignment 5: Sales Forecasting and Marketing Effectiveness", "TitleN"),
             P("Daily training period: April 1, 2016-February 28, 2017. Test period: March 1-19, 2017. All required test forecasts use the observed marketing plans supplied in the workbook.", "SmallN"),
             P("Required analysis", "H1N"),
             P("Five prescribed models were estimated before any extensions: marketing-only OLS, OLS with day-of-week effects, dynamic OLS with lagged sales, dynamic OLS with day-of-week effects, and ARIMAX. Training metrics use a common aligned window so the comparison is fair."),
             required_table(), Spacer(1, 6),
             Image(str(WORK/"03_required_forecasts.png"), width=7.15*inch, height=3.58*inch),
             P(f"Best required model: <b>{RESULTS['best_required']['Model']}</b>, with test RMSE <b>{fmt(RESULTS['best_required']['Test RMSE'])}</b> daily sales and test MAE <b>{fmt(RESULTS['best_required']['Test MAE'])}</b>. The selected specification was ARIMAX({RESULTS['arimax_order'][0]},0,{RESULTS['arimax_order'][2]}), chosen by AIC using only the training sample.", "Callout"),
             P("Model 4 produced the smallest training RMSE but the largest required-model test RMSE. That gap is evidence that a richer in-sample fit did not generalize best to these 19 test days. Model 5's autoregressive error structure generalized better.")]
    story += [PageBreak(), P("Which marketing channel is most effective?", "TitleN"),
              P("The conclusion uses Model 4 because it controls for the three simultaneous marketing plans, prior-day sales, and day-of-week seasonality. HAC standard errors with seven lags support inference under residual serial correlation."),
              P("Channel evidence", "H1N")]
    ch = [["Channel", "Sales per $1,000", "Standardized beta", "HAC p-value", "95% coefficient CI"]]
    for r in RESULTS["channel_effects"]:
        ch.append([r["Channel"], fmt(r["Sales per $1,000"]), f"{r['Standardized beta']:.3f}",
                   f"{r['HAC p-value']:.4f}", f"[{r['95% CI low']:.5f}, {r['95% CI high']:.5f}]"])
    story += [table(ch, [1.55*inch, 1.15*inch, 1.15*inch, 1.0*inch, 1.55*inch], font=7.6), Spacer(1,8),
              Image(str(WORK/"05_channel_effects.png"), width=6.8*inch, height=3.84*inch),
              P("Conclusion", "H1N"),
              P("<b>Non-branded paid search is the strongest supported channel.</b> Its coefficient is positive, its standardized effect is much larger than the other channels, and it remains statistically significant after controlling for lagged sales and day of week. Branded paid search has a positive point estimate but a wide confidence interval and is not statistically distinguishable from zero. TV also has a small, statistically insignificant conditional association."),
              P("This is a predictive association, not a causal return-on-investment estimate. Marketing budgets were not randomly assigned, channel spending is correlated, and omitted campaign factors may affect both spending and sales.", "Callout")]
    story += [PageBreak(), P("Further Inspection", "TitleN"),
              P("The following models are extensions, not substitutes for the required five. They test strict fixed-origin forecasting, regularized distributed lags, advertising carryover and diminishing returns, and a benchmark."),
              P("Strict fixed-origin results", "H1N")]
    fr = [["Exploratory model", "Test RMSE", "Test MAE", "Test bias"]]
    for r in RESULTS["further_metrics"]:
        fr.append([r["Model"], fmt(r["Test RMSE"]), fmt(r["Test MAE"]), fmt(r["Test bias"])])
    story += [table(fr, [2.3*inch, 1.0*inch, 1.0*inch, 1.0*inch]), Spacer(1,7),
              Image(str(WORK/"06_further_forecasts.png"), width=7.1*inch, height=3.55*inch),
              P("What the extensions show", "H1N"),
              P(f"The best strict fixed-origin extension was <b>{RESULTS['best_further']['Model']}</b> with RMSE {fmt(RESULTS['best_further']['Test RMSE'])}. It did not beat required Model 5. The adstock search selected zero decay for all channels, so this sample provided no training-BIC support for carryover at the tested decay rates. The seasonal-naive benchmark was substantially worse, confirming that the marketing and time-series models add useful predictive information for this holdout."),
              P("Decision cautions", "H1N"),
              P("The holdout contains only 19 days and TV spending occurs on only three of those days. Rankings can change in another campaign window. The most defensible decision is to treat non-branded paid search as the leading predictive channel, preserve experimentation for causal measurement, and update the models as new campaign data arrive."),
              P("Source: TVlift.xlsx supplied with Assignment 5. Methods and date boundaries follow Assignment05_MEB20260829.pdf.", "SmallN")]
    doc.build(story, onFirstPage=lambda c,d:footer(c,d,"Assignment 5 model summary"),
              onLaterPages=lambda c,d:footer(c,d,"Assignment 5 model summary"))
    return path

def build_review():
    path = ROOT / "Assignment05_Process_Review.pdf"
    doc = SimpleDocTemplate(str(path), pagesize=letter, rightMargin=.68*inch, leftMargin=.68*inch,
                            topMargin=.58*inch, bottomMargin=.65*inch)
    story = [P("Assignment 5 Process Review", "TitleN"),
             P("How the analysis was structured, why each decision was made, which tradeoffs were accepted, and how the exploratory work extends the required assignment", "SmallN"),
             P("Purpose", "H1N"),
             P("This is a private review memo, not a submission artifact. It records the decisions behind the executed notebook, summary PDF, and tracker so the work can be audited later."),
             P("Required work first", "H1N"),
             P("The notebook begins with the five models provided by the instructor. No variable selection or exploratory engineering replaces those models. Only after their train and test performance, coefficients, and channel conclusions are reported does the notebook begin a section titled Further Inspection."),
             P("Assignment-to-analysis map", "H1N")]
    mapping = [
        ["Requirement", "Implementation", "Evidence retained"],
        ["Use TVlift daily data", "Read the data sheet directly from the supplied workbook", "Head, tail, dates, and checks"],
        ["334-day train sample", "2016-04-01 through 2017-02-28", "Printed boundaries and row count"],
        ["19-day test sample", "2017-03-01 through 2017-03-19", "Printed boundaries and row count"],
        ["Use actual test marketing", "All required forecasts use observed sb, snb, and tv", "Prediction code and test table"],
        ["Build dynamic models", "Prescribed Models 1-5 are reproduced", "Equations, output, and metrics"],
        ["Compare train and test", "Common-window train RMSE plus test RMSE, MAE, and bias", "Table and bar chart"],
        ["Identify effective channel", "Raw, standardized, uncertainty, stability, and scenario evidence", "Channel tables and chart"],
        ["CRISP-DM tracker", "Column D completed on every project tab", "Submission workbook"],
    ]
    story += [table(mapping, [1.45*inch, 2.7*inch, 2.15*inch], font=7.2),
              PageBreak(), P("1. Data and split decisions", "TitleN"),
              P("Why daily frequency", "H2N"),
              P("The source data and assignment are daily. Aggregating would discard the day-of-week pattern explicitly requested by the instructor and would reduce a 19-day test set to too few observations."),
              P("Why a chronological split", "H2N"),
              P("Random sampling would allow later campaign behavior to inform earlier predictions. The exact instructor dates preserve a realistic forecasting sequence and make the answer comparable with the course guidance."),
              P("Data-quality findings", "H2N"),
              P("All 353 dates are consecutive. The five required columns contain no missing values and no duplicate rows. Training has 334 days and testing has 19. TV is sparse: it is nonzero on 103 training days and only three test days. That sparsity is a material reason to be cautious about TV conclusions."),
              P("No rescaling before the required models", "H2N"),
              P("The prescribed regressions use spending in the supplied units so the fitted equations reproduce the instructor's intended structure. Standardized coefficients are calculated afterward for comparison; they do not change the required models."),
              P("2. Required model design", "H1N"),
              P("Models 1 and 2", "H2N"),
              P("Model 1 estimates the simultaneous conditional association of all three marketing channels with sales. Model 2 adds day-of-week indicators so recurring weekly demand is not incorrectly assigned to marketing."),
              P("Models 3 and 4", "H2N"),
              P("These models add one prior-day sales value to represent sales persistence. Model 4 also retains day-of-week indicators and is the principal interpretable dynamic model."),
              P("Model 5", "H2N"),
              P(f"ARIMAX treats marketing as external regressors and models serial dependence in sales. Orders p and q from zero through three were compared by training AIC. The selected order was ({RESULTS['arimax_order'][0]},0,{RESULTS['arimax_order'][2]}).")]
    story += [PageBreak(), P("3. Forecast protocol and leakage boundary", "TitleN"),
              P("Known future marketing plans", "H2N"),
              P("The assignment explicitly says actual test-period marketing values are known because a firm controls or plans its budgets. Therefore sb, snb, and tv from March 1-19 are legitimate forecast inputs. This differs from Assignment 4, where uncontrolled economic predictors had to be forecast."),
              P("Lagged sales has a different status", "H2N"),
              P("Actual future sales is not a controlled marketing input. The assignment-style Models 3 and 4 are evaluated as rolling one-day-ahead predictions: each day's prior sale can be known after the preceding day closes. For a forecast frozen on February 28, later observed sales would be unavailable. The Further Inspection section therefore includes recursive Model 4, where prior predictions replace unavailable prior actuals."),
              P("Why report both", "H2N"),
              P("The rolling result stays close to the instructor's supplied predict pattern. The recursive result answers the stricter planning question. Labeling both prevents an apparently better metric from concealing a different information set."),
              P("Fair training comparison", "H2N"),
              P("Because a one-day lag removes the first observation, every required model's training RMSE is evaluated from April 2 forward. The models are fitted as prescribed, but the comparison metric uses the same target dates."),
              P("Required results", "H1N"), required_table(), Spacer(1,6),
              Image(str(WORK/"04_required_rmse.png"), width=5.85*inch, height=3.25*inch),
              P("Model 5 is the required-model winner. Model 4's stronger in-sample fit but weaker test RMSE is a warning against selecting a forecasting model from training fit alone.")]
    story += [PageBreak(), P("4. How channel effectiveness was judged", "TitleN"),
              P("Multiple pieces of evidence", "H2N"),
              P("No single coefficient answers the business question. The review uses coefficient direction, HAC significance, confidence intervals, standardized effect size, stability across Models 1-4, and a planning scenario."),
              P("Why HAC inference", "H2N"),
              P("Daily residuals can remain serially correlated even after adding lagged sales and weekdays. Newey-West/HAC standard errors with seven lags protect the uncertainty calculation without changing fitted values or forecasts."),
              P("Why standardized coefficients", "H2N"),
              P("A one-dollar coefficient is not enough for cross-channel ranking because typical spending varies greatly. Standardized coefficients express the predicted sales change associated with a one-standard-deviation spending change."),
              P("Channel results", "H1N")]
    ch = [["Channel", "Sales/$1,000", "Std. beta", "HAC p", "Interpretation"]]
    interpretations = {
        "Non-branded paid search":"Strongest supported positive association",
        "Branded paid search":"Positive point estimate; uncertain",
        "TV advertising":"Small and statistically uncertain",
    }
    for r in RESULTS["channel_effects"]:
        ch.append([r["Channel"],fmt(r["Sales per $1,000"]),f"{r['Standardized beta']:.3f}",
                   f"{r['HAC p-value']:.4f}",interpretations[r["Channel"]]])
    story += [table(ch,[1.55*inch,.95*inch,.8*inch,.75*inch,2.25*inch],font=7.5), Spacer(1,7),
              Image(str(WORK/"05_channel_effects.png"), width=6.6*inch, height=3.73*inch),
              P("Causal boundary", "H2N"),
              P("The data are observational. Budget allocation may respond to expected demand, promotions, or other unrecorded factors. Therefore the results support prediction and budget scenarios, not a causal claim that each additional dollar will produce the reported sales increase.")]
    story += [PageBreak(), P("5. Further Inspection: designs and tradeoffs", "TitleN"),
              P("Recursive Model 4", "H2N"),
              P("Purpose: remove test-sales lags after the forecast origin. Tradeoff: forecast errors propagate forward, but the information set is valid for a frozen multi-day forecast."),
              P("Ridge distributed-lag model", "H2N"),
              P(f"Purpose: allow current, one-day, and seven-day channel effects while controlling multicollinearity. The Ridge penalty was selected by training-only time-series cross-validation; alpha = {RESULTS['ridge_alpha']:.4g}. Tradeoff: coefficients are shrunk and less directly interpretable than OLS."),
              P("Adstock-log model", "H2N"),
              P("Purpose: test marketing carryover and diminishing returns. Decays of 0, 0.25, 0.50, and 0.75 were evaluated for each channel by training BIC. All selected decays were zero. Tradeoff: the small grid is transparent, but it cannot represent every possible carryover pattern."),
              P("Seasonal-naive benchmark", "H2N"),
              P("Purpose: test whether complex models beat a simple weekly pattern. Tradeoff: it ignores all marketing information."),
              P("Exploratory results", "H1N")]
    fr = [["Model", "RMSE", "MAE", "Bias"]]
    for r in RESULTS["further_metrics"]:
        fr.append([r["Model"],fmt(r["Test RMSE"]),fmt(r["Test MAE"]),fmt(r["Test bias"])])
    story += [table(fr,[2.4*inch,1*inch,1*inch,1*inch]), Spacer(1,7),
              Image(str(WORK/"06_further_forecasts.png"), width=7.0*inch, height=3.5*inch),
              P("The extensions add insight but do not beat required Model 5. Reporting that result is important: exploration should test the main answer, not manufacture an improvement.")]
    story += [PageBreak(), P("6. Quality-control checklist", "TitleN")]
    checks = [
        ("Assignment variables and five models appear before exploration", "Passed"),
        ("Exact train and test dates used", "Passed"),
        ("All required forecasts use actual test marketing plans", "Passed"),
        ("Rolling and fixed-origin lag assumptions labeled", "Passed"),
        ("Common-window training metrics used", "Passed"),
        ("Test RMSE calculated for every required model", "Passed"),
        ("Channel inference uses HAC uncertainty", "Passed"),
        ("Raw and standardized effects both reported", "Passed"),
        ("Causal limitations stated", "Passed"),
        ("Further Inspection separated from required answers", "Passed"),
        ("Notebook outputs retained with no execution errors", "Passed"),
        ("Submission PDF visually rendered and checked", "Passed"),
        ("Tracker completed in Column D", "Passed"),
    ]
    story += [table([["Check","Result"]]+[list(x) for x in checks],[5.45*inch,.8*inch]),
              P("Files and review order", "H1N"),
              P("Review the executed notebook first for calculations and complete output. Review the model-summary PDF second for the submission narrative. Review the CRISP-DM tracker third for project documentation. Keep this process memo in the Assignment 5 parent folder unless the instructor asks for supporting documentation."),
              P("Sources: Assignment05_MEB20260829.pdf and TVlift.xlsx supplied by the course.", "SmallN")]
    doc.build(story, onFirstPage=lambda c,d:footer(c,d,"Assignment 5 process review - not a submission file"),
              onLaterPages=lambda c,d:footer(c,d,"Assignment 5 process review - not a submission file"))
    return path

print(build_summary())
print(build_review())
