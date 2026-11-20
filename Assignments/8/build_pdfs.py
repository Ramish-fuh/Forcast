from pathlib import Path
import json
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Image, Table, TableStyle,
    PageBreak, KeepTogether
)
from PIL import Image as PILImage

ROOT = Path(__file__).resolve().parent
WORK = ROOT / "work"
SUB = ROOT / "Sub"
SUB.mkdir(exist_ok=True)

NAVY = colors.HexColor("#17365D")
BLUE = colors.HexColor("#2F75B5")
LIGHT = colors.HexColor("#D9EAF7")
GRAY = colors.HexColor("#F2F2F2")
GREEN = colors.HexColor("#548235")

styles = getSampleStyleSheet()
styles.add(ParagraphStyle(name="TitleA8", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=20, leading=24, textColor=NAVY, spaceAfter=10))
styles.add(ParagraphStyle(name="SubTitleA8", parent=styles["Normal"], fontSize=10, leading=14, textColor=colors.HexColor("#555555"), spaceAfter=14))
styles.add(ParagraphStyle(name="H1A8", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=14, leading=17, textColor=NAVY, spaceBefore=4, spaceAfter=8))
styles.add(ParagraphStyle(name="H2A8", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=11, leading=14, textColor=BLUE, spaceBefore=4, spaceAfter=5))
styles.add(ParagraphStyle(name="BodyA8", parent=styles["BodyText"], fontName="Helvetica", fontSize=9.2, leading=13, spaceAfter=7))
styles.add(ParagraphStyle(name="SmallA8", parent=styles["BodyText"], fontName="Helvetica", fontSize=7.6, leading=10, spaceAfter=4))
styles.add(ParagraphStyle(name="CalloutA8", parent=styles["BodyText"], fontName="Helvetica-Bold", fontSize=10, leading=14, textColor=NAVY, backColor=LIGHT, borderPadding=8, spaceBefore=5, spaceAfter=10))

def p(text, style="BodyA8"):
    return Paragraph(text, styles[style])

def footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#D9D9D9"))
    canvas.line(0.65*inch, 0.48*inch, 7.85*inch, 0.48*inch)
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.HexColor("#666666"))
    canvas.drawString(0.65*inch, 0.3*inch, "Assignment 8")
    canvas.drawRightString(7.85*inch, 0.3*inch, f"Page {doc.page}")
    canvas.restoreState()

def table(data, widths, font=7.7, header=True, aligns=None):
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0, hAlign="LEFT")
    cmds = [
        ("FONTNAME", (0,0), (-1,-1), "Helvetica"),
        ("FONTSIZE", (0,0), (-1,-1), font),
        ("LEADING", (0,0), (-1,-1), font+2.5),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0,1 if header else 0), (-1,-1), [colors.white, GRAY]),
        ("LINEBELOW", (0,-1), (-1,-1), 0.4, colors.HexColor("#BFBFBF")),
        ("TOPPADDING", (0,0), (-1,-1), 4),
        ("BOTTOMPADDING", (0,0), (-1,-1), 4),
    ]
    if header:
        cmds += [("BACKGROUND", (0,0), (-1,0), NAVY), ("TEXTCOLOR", (0,0), (-1,0), colors.white), ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold")]
    if aligns:
        for col, align in aligns.items(): cmds.append(("ALIGN", (col,0), (col,-1), align))
    t.setStyle(TableStyle(cmds))
    return t

def pic(name, width=7.0*inch):
    path = WORK / name
    with PILImage.open(path) as source:
        pixel_width, pixel_height = source.size
    max_height = 4.2 * inch
    height = width * pixel_height / pixel_width
    if height > max_height:
        height = max_height
        width = height * pixel_width / pixel_height
    return Image(str(path), width=width, height=height)

def build_summary():
    metrics = pd.read_csv(WORK/"part_a_metrics.csv")
    regimes = pd.read_csv(WORK/"part_b_regime_coefficients.csv")
    models = pd.read_csv(WORK/"part_c_models_1_8.csv")
    screen = pd.read_csv(WORK/"part_c_indicator_screen.csv")
    out = SUB/"Assignment08_Model_Summary.pdf"
    doc = SimpleDocTemplate(str(out), pagesize=letter, rightMargin=.55*inch, leftMargin=.55*inch, topMargin=.55*inch, bottomMargin=.62*inch)
    s=[]
    s += [p("Assignment 8: Structural Change and Leading Indicators", "TitleA8"),
          p("Forecasting", "SubTitleA8"),
          p("Executive Summary", "H1A8"),
          p("I evaluated four real-GDP forecasting approaches, tested whether the payroll-growth relationship changed over time, replicated eight leading-indicator models, and screened four additional indicators. I used time-ordered test periods, HAC standard errors where serial correlation could affect inference, and rolling forecasts for my additional indicator comparison."),
          p("The structural trend model produced the lowest GDP forecast RMSE. The payroll model has statistically significant structural instability, with breaks in 1963 Q1, 1990 Q2, and 2009 Q1. Establishment births contributed substantially more explanatory power than stock returns for GDP and payroll growth. In my further inspection, initial claims modestly improved payroll-growth forecasts, but the statistical evidence was not strong enough to treat that result as definitive.", "CalloutA8"),
          p("Part A — Real GDP Forecasts", "H1A8")]
    dat=[["Model","Test RMSE"]]+[[r["Model"],f'{r["RMSE"]:,.2f}'] for _,r in metrics.iterrows()]
    s += [table(dat,[4.8*inch,1.4*inch],aligns={1:"RIGHT"}), Spacer(1,8), pic("02_part_a_forecasts.png",6.9*inch),
          p("Figure 1. Out-of-sample forecasts for 2023 Q3–2026 Q3. The training sample ends in 2023 Q2.","SmallA8"), PageBreak()]
    s += [p("Part A — Interpretation", "H1A8"), pic("03_part_a_rmse.png",6.8*inch),
          p("Figure 2. Test RMSE comparison; lower values indicate better forecasts.","SmallA8"),
          p("The local-linear-trend StructTS model ranked first with RMSE 392.95, followed by ARIMA at 444.61. Its changing level and slope adapted to the post-pandemic GDP path without requiring a large system of predictors. The three-factor dynamic factor model fit the historical level of GDP closely but forecast less accurately (RMSE 914.56). Its three components explain 79.50% of standardized monthly macroeconomic variation, but unrestricted factor forecasts can compound small errors over a 13-quarter horizon. The local-level-only model ranked last because a random-walk level does not capture the persistent upward slope in real GDP."), PageBreak()]

    reg_rows=[]
    for idx,label in enumerate(["1948 Q2–1963 Q1","1963 Q2–1990 Q2","1990 Q3–2009 Q1","2009 Q2–2019 Q4"],1):
        def est(suffix): return regimes.loc[regimes.term==f"facRegime{idx}{suffix}","Estimate"].iloc[0]
        reg_rows.append([label,f"{est(''):.3f}",f"{est(':job_lag1'):.3f}",f"{est(':gdp_g'):.3f}"])
    s += [p("Part B — Structural Change in Payroll Growth", "H1A8"),
          p("I estimated quarterly payroll-employment growth on its first lag and contemporaneous real-GDP growth. The balanced source sample is 1948 Q1–2019 Q4; creating the lag makes the regression sample begin in 1948 Q2 (287 observations). The full-sample coefficients are 0.453 for lagged payroll growth and 0.361 for GDP growth, and both are highly significant with HAC standard errors. The model R² is 0.674."),
          pic("04_part_b_breaks.png",6.9*inch),
          p("Figure 4. Bai–Perron break dates imposed at the three-break solution: 1963 Q1, 1990 Q2, and 2009 Q1.","SmallA8"),
          p("A supF test rejects coefficient stability (p < 0.001). The three-break regime estimates are:","H2A8"),
          table([["Regime","Intercept","Lagged job growth","GDP growth"]]+reg_rows,[2.3*inch,1.0*inch,1.45*inch,1.15*inch],aligns={1:"RIGHT",2:"RIGHT",3:"RIGHT"}),
          p("Payroll-growth persistence rises after the first regime, while the contemporaneous GDP coefficient declines from 0.515 to 0.057. The GDP coefficient is not statistically significant in the post-2009 regime (p = 0.688). This suggests that the historical payroll–GDP transmission weakened materially after the Great Recession."), PageBreak()]
    s += [p("Part B — Break Selection and Trade-off", "H1A8"), pic("05_part_b_bic.png",6.7*inch),
          p("Figure 5. BIC across candidate break counts. The minimum BIC occurs at one break.","SmallA8"),
          p("The assignment asks me to use three break dates, so I report and interpret the forced three-break specification. I also show the BIC evidence because it is an important model-selection qualification: BIC favors one break, reflecting its stronger penalty for the extra regime parameters. The supF result establishes instability, but it does not require exactly three breaks. Therefore, I use the three-regime-boundary model for the assignment comparison while treating fine-grained regime conclusions cautiously."),
          p("The economic pattern remains clear across the requested regimes: payroll growth becomes more self-persistent and less tied to contemporaneous GDP growth. Possible explanations include changes in labor-market institutions, industry composition, productivity, and the unusually slow employment recovery following the Great Recession."), PageBreak()]

    mrows=[["Model","Outcome","Indicator","Inc. adj. R²","Joint HAC p","Sig. lead lags"]]
    names={"gdp_g":"GDP growth","pce_g":"PCE growth","job_g":"Job growth","unrate":"Unemployment"}
    inds={"stock_real":"Real stock return","births_g":"Establishment births"}
    for _,r in models.iterrows():
        lags="—" if pd.isna(r["Significant leading lags"]) else str(r["Significant leading lags"])
        mrows.append([r.Model,names[r.Outcome],inds[r.Indicator],f'{r["Incremental Adj R2"]:.3f}',f'{r["Joint HAC p"]:.4f}',lags])
    s += [p("Part C — Replication of Models 1–8", "H1A8"),
          p("Each model includes the contemporaneous indicator, four indicator lags, and four lags of the dependent variable. I report HAC joint tests for the indicator block and incremental adjusted R² relative to an autoregressive baseline."),
          table(mrows,[.65*inch,1.1*inch,1.35*inch,.85*inch,.85*inch,.9*inch],font=6.8,aligns={3:"RIGHT",4:"RIGHT"}), Spacer(1,7), pic("06_part_c_models18.png",6.8*inch),
          p("Figure 6. Incremental adjusted R² and joint HAC evidence for the eight replicated models.","SmallA8"),
          p("Establishment births are the stronger indicator for GDP growth (incremental adjusted R² 0.287) and payroll growth (0.326). Their payroll leading lags 1 and 3 are significant, supporting the report’s interpretation that formation activity can precede hiring. Stock returns have weaker but statistically detectable associations with PCE and payroll growth. For unemployment, negative sums are economically intuitive: stronger returns or establishment formation are associated with lower unemployment."), PageBreak()]

    better=screen[(screen.Outcome=="job_g") & (screen.Indicator=="Initial claims growth")].iloc[0]
    s += [p("Further Inspection — Additional Leading Indicators", "H1A8"),
          p("I screened the Treasury term spread, initial unemployment claims growth, building-permit growth, and consumer sentiment. To preserve genuine leading information, these models use only indicator lags 1–4. I then compared rolling one-quarter-ahead forecasts during 2010 Q1–2019 Q4."),
          pic("07_further_indicators.png",6.9*inch),
          p("Figure 7. Forecast RMSE ratio relative to an autoregressive baseline; values below 1 indicate improvement.","SmallA8"),
          p(f"Only initial claims improved the payroll-growth forecast: its RMSE ratio was {better['Forecast RMSE ratio']:.3f}, a 5.3% reduction from 0.189 to 0.179. However, its joint HAC p-value was 0.211, so I treat it as a useful forecasting candidate rather than strong causal or inferential evidence. None of the additional indicators improved the GDP-growth forecast."),
          p("The comparison also shows why in-sample significance is not sufficient. Building permits and consumer sentiment add explanatory power in several full-sample regressions, yet their rolling forecasts are worse than the autoregressive baseline. My final conclusion therefore separates explanation from prediction: structural-trend methods are strongest for GDP levels here, establishment births are informative for the report replications, and initial claims deserve continued monitoring for payroll forecasts.","CalloutA8"),
          p("Sources: Assignment 8 instructions; W09c_macro.xlsx; FRED series GDPC1, PAYEMS, PCE, UNRATE, CPIAUCSL, T10Y3M, ICSA, PERMIT, and UMCSENT; S&P 500 daily history; GoDaddy–UCLA report; est_births.xlsx.","SmallA8")]
    doc.build(s,onFirstPage=footer,onLaterPages=footer)
    return out

def build_review():
    out=ROOT/"Assignment08_Process_Review.pdf"
    doc=SimpleDocTemplate(str(out),pagesize=letter,rightMargin=.65*inch,leftMargin=.65*inch,topMargin=.6*inch,bottomMargin=.65*inch)
    s=[p("Assignment 8: Process and Decision Review","TitleA8"),p("A separate review of my reasoning, implementation choices, trade-offs, and quality controls","SubTitleA8"),
       p("Purpose","H1A8"),p("I created this document as a transparent record of how I approached the assignment. It is not part of the submission package. It explains how I translated each question into a reproducible analysis, why I made key choices, what limitations remain, and what I checked before finalizing the work."),
       p("Requirement Map","H1A8"),table([
           ["Section","Question","Implementation","Primary output"],
           [p("A","SmallA8"),p("Compare DFM, ARIMA, structural level, and structural trend","SmallA8"),p("Time-ordered GDP test from 2023 Q3 through the latest available quarter","SmallA8"),p("Forecast paths and RMSE table","SmallA8")],
           [p("B","SmallA8"),p("Detect and interpret structural breaks","SmallA8"),p("Full model, Bai–Perron breakpoints, supF test, and a forced three-break regime model","SmallA8"),p("Break plot, BIC, and regime coefficients","SmallA8")],
           [p("C","SmallA8"),p("Replicate Models 1–8","SmallA8"),p("HAC regressions with outcome and indicator lags","SmallA8"),p("Comparable model table","SmallA8")],
           [p("Further","SmallA8"),p("Explore more leading indicators","SmallA8"),p("Lag-only indicator screens plus rolling forecasts","SmallA8"),p("RMSE ratios and inference","SmallA8")],
       ],[.65*inch,1.55*inch,3.05*inch,1.35*inch],font=7.2),PageBreak(),
       p("Data Decisions","H1A8"),
       p("For Part A, I used the monthly macroeconomic workbook through June 2023 so that the three principal components contain only information available before the test period. I standardized the monthly series using training-sample means and standard deviations, extracted three principal components, averaged them to quarters, and fit a VAR with six lags. I paired that factor forecast with an OLS GDP equation."),
       p("I downloaded current public FRED observations for GDP and the Part B/C economic variables. The available GDP test period is 2023 Q3–2026 Q3. I retained the time ordering rather than randomly splitting a time series. Random splitting would leak future regimes and make the reported accuracy too optimistic."),
       p("For Part B, I transformed PAYEMS and GDPC1 into 100 times the log difference. I used quarter-end payroll observations and the published quarterly GDP observations. The common source sample is 1948 Q1–2019 Q4. The lagged payroll term consumes the first observation, so the fitted model begins in 1948 Q2."),
       p("For Part C, I converted daily S&P 500 prices to quarterly average levels and computed returns, then subtracted CPI inflation to obtain real returns. I used the provided establishment-birth workbook and applied the same lag structure across Models 1–8. This uniform specification makes the model comparison interpretable."),
       p("Core Modeling Choices","H1A8"),
       p("I called R's forecast::auto.arima and StructTS implementations from the Python notebook rather than approximating them with unrelated Python defaults. For structural breaks, I called R's strucchange implementation. This preserved the methods used by the reference scripts while keeping one executed Python notebook as the main deliverable."),
       p("I used HAC covariance estimates in the leading-indicator regressions because overlapping lag structures and macroeconomic persistence can leave heteroskedastic or autocorrelated residuals. HAC changes the uncertainty estimates, not the OLS coefficient estimates."),PageBreak(),
       p("Part A Trade-offs","H1A8"),
       p("The DFM compresses many correlated monthly predictors into three factors and then forecasts those factors with a VAR(6). This is attractive when broad macroeconomic comovement contains useful signal. Its weakness is that forecast errors enter twice: first in the factor forecasts and then in the GDP mapping. A six-lag, three-variable VAR is also parameter intensive relative to the quarterly training sample."),
       p("ARIMA is parsimonious and competitive, but it extrapolates GDP from its own history. The local-level structural model is too flexible in the level and too restrictive in the slope, which explains its poor performance for a steadily growing level series. The local-linear-trend model permits both level and slope to evolve, and that balance was best in this test."),
       p("I used RMSE as the ranking measure because the question asks for RMSE and because it penalizes large misses more strongly than MAE. I did not claim that the best model is universally superior; the ranking is conditional on this sample and horizon."),
       p("Part B Trade-offs","H1A8"),
       p("The formal stability test strongly rejects a constant relationship. The three-break solution gives economically interpretable regimes around long-run labor-market changes and the Great Recession. However, BIC favors one break. I preserved both facts instead of hiding the model-selection tension. The assignment comparison uses three breaks, while the BIC result warns against overinterpreting every regime boundary."),
       p("The regime equation allows the intercept, payroll persistence, and GDP transmission to change together. This is more flexible than changing only the intercept, but it estimates twelve coefficients and therefore increases sampling uncertainty. The final regime’s GDP coefficient is small and imprecise."),PageBreak(),
       p("Part C Replication Logic","H1A8"),
       p("I interpreted leading evidence using three complementary quantities: the joint HAC test of the five indicator terms, the incremental adjusted R² over the autoregressive baseline, and the significance of lags 1–4. The contemporaneous term can explain the same quarter but cannot be known early enough to be a pure lead. I therefore distinguish contemporaneous association from genuinely leading lags."),
       p("The establishment-birth models have the largest incremental adjusted R² for GDP and payroll growth. For GDP, the indicator block is jointly significant even though no individual leading lag is significant at 10%; the evidence is distributed across terms. For payroll growth, lags 1 and 3 are significant and the joint test is strong. This pattern is more directly useful as a leading relationship."),
       p("Stock returns add less explanatory power. Their strongest replication result is PCE growth, while the unemployment result is marginal as a joint block. I report these distinctions rather than labeling every statistically significant coefficient as economically important."),
       p("Further Inspection Design","H1A8"),
       p("My additional candidates cover different channels: the term spread for monetary and recession expectations, initial claims for labor-market stress, permits for construction and investment activity, and sentiment for household expectations. I excluded the contemporaneous indicator from the rolling forecast models so the exercise represents information available before the forecasted quarter."),
       p("I used an expanding window and generated one-step-ahead forecasts for 2010 Q1–2019 Q4. The indicator model and autoregressive baseline receive the same history at every origin. This is a fairer test than comparing fitted residuals. Initial claims reduced payroll RMSE by 5.3%, but its joint HAC p-value was 0.211. I therefore describe it as a tentative forecasting improvement, not a settled structural result."),PageBreak(),
       p("Quality-Control Checklist","H1A8"),table([
           ["Check","Result"],
           ["Notebook executes from start to finish","Passed; all code cells retain outputs and no code cell contains an error"],
           ["Train/test separation","Passed; factor standardization and PCA use the training period only"],
           ["Time ordering","Passed; no random train/test split"],
           ["Part A methods","Passed; 3 PCs, VAR(6), auto.arima, StructTS level, StructTS trend"],
           ["Part B sample and transformations","Passed; quarterly 100×log differences, 1948 Q1–2019 Q4 source window"],
           ["Break evidence","Passed; dates, supF test, BIC comparison, and regime coefficients reported"],
           ["Models 1–8","Passed; common lag design, HAC inference, and comparison metrics reported"],
           ["Further inspection","Passed; four indicators and rolling out-of-sample comparisons"],
           ["Language","Passed; first-person singular throughout the student-facing narrative"],
           ["Submission folder","Passed; notebook, summary PDF, and CRISP-DM tracker only"],
       ],[2.25*inch,4.35*inch],font=8),
       p("Remaining Limitations","H1A8"),
       p("Macroeconomic data revisions can alter historical results, and current-vintage FRED data are not the same as real-time vintages available to forecasters. The latest GDP test period is short, so model rankings can be sensitive to a few quarters. The report replications establish predictive association, not causality. The establishment-birth series also has a shorter history than the stock-return series, so their model fit statistics are not based on identical samples."),
       p("Final Decision","H1A8"),
       p("I selected the structural trend model as the preferred Part A specification for this evaluation. I conclude that the payroll-growth equation is not stable over the full postwar period and that GDP’s contemporaneous contribution weakened in the most recent requested regime. I regard establishment births as the strongest replicated business-formation indicator and initial claims as the most promising additional payroll-forecast candidate, subject to further validation.","CalloutA8")]
    doc.build(s,onFirstPage=footer,onLaterPages=footer)
    return out

if __name__ == "__main__":
    print(build_summary())
    print(build_review())
