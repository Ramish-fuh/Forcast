from pathlib import Path
import pandas as pd
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Image,Table,TableStyle,PageBreak

ROOT=Path(__file__).resolve().parent; WORK=ROOT/'work'; SUB=ROOT/'Sub'
NAVY=colors.HexColor('#17365D'); BLUE=colors.HexColor('#2F75B5'); LIGHT=colors.HexColor('#D9EAF7'); GRAY=colors.HexColor('#F2F2F2')
ss=getSampleStyleSheet()
ss.add(ParagraphStyle(name='T',parent=ss['Title'],fontName='Helvetica-Bold',fontSize=20,leading=24,textColor=NAVY,spaceAfter=10))
ss.add(ParagraphStyle(name='ST',parent=ss['Normal'],fontSize=10,leading=13,textColor=colors.HexColor('#555555'),spaceAfter=13))
ss.add(ParagraphStyle(name='H1x',parent=ss['Heading1'],fontName='Helvetica-Bold',fontSize=14,leading=17,textColor=NAVY,spaceBefore=3,spaceAfter=8))
ss.add(ParagraphStyle(name='H2x',parent=ss['Heading2'],fontName='Helvetica-Bold',fontSize=11,leading=14,textColor=BLUE,spaceBefore=4,spaceAfter=5))
ss.add(ParagraphStyle(name='B',parent=ss['BodyText'],fontName='Helvetica',fontSize=9.1,leading=13,spaceAfter=7))
ss.add(ParagraphStyle(name='S',parent=ss['BodyText'],fontName='Helvetica',fontSize=7.5,leading=9.5,spaceAfter=4))
ss.add(ParagraphStyle(name='C',parent=ss['BodyText'],fontName='Helvetica-Bold',fontSize=9.6,leading=13.5,textColor=NAVY,backColor=LIGHT,borderPadding=8,spaceBefore=5,spaceAfter=9))
def p(x,s='B'): return Paragraph(x,ss[s])
def footer(can,doc):
    can.saveState(); can.setStrokeColor(colors.HexColor('#D9D9D9')); can.line(.65*inch,.48*inch,7.85*inch,.48*inch)
    can.setFont('Helvetica',7.5); can.setFillColor(colors.HexColor('#666666')); can.drawString(.65*inch,.3*inch,'Assignment 9'); can.drawRightString(7.85*inch,.3*inch,f'Page {doc.page}'); can.restoreState()
def tbl(data,widths,font=7.5):
    t=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT'); t.setStyle(TableStyle([
        ('BACKGROUND',(0,0),(-1,0),NAVY),('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),
        ('FONTNAME',(0,1),(-1,-1),'Helvetica'),('FONTSIZE',(0,0),(-1,-1),font),('LEADING',(0,0),(-1,-1),font+2.2),
        ('VALIGN',(0,0),(-1,-1),'MIDDLE'),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,GRAY]),('LINEBELOW',(0,-1),(-1,-1),.4,colors.HexColor('#BFBFBF')),
        ('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4)])); return t
def pic(name,width=7*inch,maxh=4.35*inch):
    path=WORK/name
    with PILImage.open(path) as im: w,h=im.size
    height=width*h/w
    if height>maxh: height=maxh; width=height*w/h
    return Image(str(path),width=width,height=height)

def summary():
    full=pd.read_csv(WORK/'part_a_full_models.csv'); roll=pd.read_csv(WORK/'part_a_rolling_metrics.csv')
    gm=pd.read_csv(WORK/'part_b_garch_metrics.csv'); ext=pd.read_csv(WORK/'part_b_garch_extended_metrics.csv')
    fc=pd.read_csv(WORK/'part_b_selected_100_day_variance.csv')
    out=SUB/'Assignment09_Model_Summary.pdf'; doc=SimpleDocTemplate(str(out),pagesize=letter,leftMargin=.55*inch,rightMargin=.55*inch,topMargin=.55*inch,bottomMargin=.62*inch)
    s=[p('Assignment 9: Rolling Models and GARCH','T'),p('Dynamic Modeling and Forecasting in Big Data','ST'),
       p('Executive Summary','H1x'),p('I estimated four long-horizon stock-return models with Shiller valuation data, validated them with fixed rolling windows, and compared three GARCH specifications for Tesla returns. I also evaluated a heavy-tailed GARCH extension.'),
       p('The combined total-return CAPE and excess CAPE yield model is the strongest valuation model in both the full sample and rolling test. For Tesla, the GARCH-in-mean specification has the lowest AIC among the assigned models, while the no-mean GARCH has the lowest BIC. A Student-t extension produces a large information-criterion improvement, confirming the importance of heavy tails.','C'),
       p('Part A - Data and model design','H1x'),pic('01_part_a_overview.png',6.9*inch),p('Figure 1. Correlations and the annualized real return over the following ten years. The estimation window is January 1881 through March 2014.','S'),
       p('The dependent variable is future ten-year annualized real return. The predictors are known at the forecast origin, so the regression has an out-of-sample interpretation even in the historical fit. Adjacent return observations overlap for up to 120 months; I therefore use Newey-West inference as a robustness measure.'),PageBreak()]
    fr=[['Model','Adjusted R²','RMSE','AIC']]+[[r.Model,f'{r["Adjusted R2"]:.3f}',f'{100*r.RMSE:.2f} pp',f'{r.AIC:.1f}'] for _,r in full.iterrows()]
    rr=[['Model','Rolling RMSE','Bias','Correlation']]+[[r.Model,f'{100*r["Rolling RMSE"]:.2f} pp',f'{100*r.Bias:.2f} pp',f'{r["Prediction correlation"]:.3f}'] for _,r in roll.iterrows()]
    s += [p('Part A - OLS and rolling validation','H1x'),p('Full-sample comparison','H2x'),tbl(fr,[3.25*inch,1*inch,1*inch,1*inch]),Spacer(1,8),
          p('Rolling comparison','H2x'),tbl(rr,[3.25*inch,1.05*inch,1.05*inch,1.05*inch]),Spacer(1,8),pic('02_part_a_rolling.png',6.8*inch,maxh=3.65*inch),
          p('Figure 2. Rolling predictions and RMSEs for January 2000 through March 2014. Each estimate uses only the preceding 1,428 months.','S'),
          p('Model 4 has the best full-sample adjusted R², 0.364, and the smallest full-sample RMSE. It also has the lowest rolling RMSE, 3.76 percentage points. ECY alone ranks second at 3.85 points. CAPE alone performs worst at 4.77 points. The agreement between the full-sample and rolling rankings strengthens the conclusion that ECY contains information beyond valuation ratios alone.'),PageBreak(),
          p('Part A - Time-varying coefficients','H1x'),pic('03_part_a_coefficients.png',6.9*inch),p('Figure 3. Rolling intercepts and slopes from 1,428-month windows.','S'),
          p('The coefficients change through the test period, which explains why a fixed historical regression can develop forecast bias. All four rolling models underpredict the realized return on average, but Model 4 has the smallest RMSE because combining TRCAPE and ECY captures both valuation and yield information. The coefficient paths also caution against interpreting a single full-sample slope as permanent.'),PageBreak()]
    gr=[['Assigned model','Log likelihood','AIC','BIC','Persistence']]+[[r.model,f'{r.loglik:,.1f}',f'{r.AIC:.4f}',f'{r.BIC:.4f}',f'{r.persistence:.4f}'] for _,r in gm.iterrows()]
    s += [p('Part B - Tesla GARCH models','H1x'),tbl(gr,[2.65*inch,1.05*inch,.75*inch,.75*inch,.85*inch]),Spacer(1,8),pic('04_part_b_garch.png',6.9*inch,maxh=4.1*inch),
          p('Figure 4. Tesla daily returns and the next 100 trading-day conditional-variance paths.','S'),
          p('All three assigned models converge and have persistence near 0.99, so volatility shocks decay slowly. The GARCH-in-mean model has the best AIC and highest likelihood. BIC selects the no-mean model because it applies a stronger penalty to the extra ARMA and in-mean parameters. Because the assignment focuses on prediction, I use the AIC-selected GARCH-in-mean model for the requested 100-day variance forecast.'),PageBreak()]
    sample=pd.concat([fc.head(5),fc.tail(5)])
    vr=[['Horizon','Mean return','Sigma','Conditional variance']]+[[int(r.horizon),f'{r.mean_return:.5f}',f'{r.sigma:.5f}',f'{r.conditional_variance:.5f}'] for _,r in sample.iterrows()]
    s += [p('Part B - Conditional variance forecast','H1x'),p('The notebook contains all 100 forecast rows. The table below displays the first and last five horizons.'),tbl(vr,[1*inch,1.45*inch,1.15*inch,1.65*inch]),Spacer(1,10),
          p('Model diagnostics','H2x'),p('Ljung-Box tests on standardized residuals and squared standardized residuals do not reject remaining serial correlation at the 5% level for any assigned model. This indicates that the ARMA-GARCH structures adequately remove the main mean and volatility dependence in the fitted sample.'),
          p('Further Inspection','H1x'),pic('05_further_garch.png',6.6*inch,maxh=3.1*inch),p('Figure 5. AIC comparison including the Student-t innovation extension.','S'),
          p(f'The Student-t specification lowers AIC from approximately 5.30 to {ext.AIC.min():.4f}. The result is economically plausible because Tesla returns contain large tail observations that a normal distribution understates. I retain the normal models as the assignment answer and present Student-t as the preferred extension for future volatility work.','C'),
          p('Sources: Assignment 9 instructions; Robert Shiller data workbook; Yahoo Finance Tesla adjusted prices; supplied rolling-regression and GARCH reference scripts.','S')]
    doc.build(s,onFirstPage=footer,onLaterPages=footer); return out

def review():
    out=ROOT/'Assignment09_Process_Review.pdf'; doc=SimpleDocTemplate(str(out),pagesize=letter,leftMargin=.65*inch,rightMargin=.65*inch,topMargin=.6*inch,bottomMargin=.65*inch)
    s=[p('Assignment 9: Process and Decision Review','T'),p('Reasoning, implementation choices, trade-offs, and quality controls','ST'),
       p('Purpose','H1x'),p('I use this document to record how I translated the assignment into a reproducible analysis. It remains outside the submission folder.'),
       p('Requirement map','H1x'),tbl([['Section','Requirement','Implementation'],['A1','Four full-sample OLS models','January 1881-March 2014; CAPE, TRCAPE, ECY, and combined model'],['A2','Rolling OLS and RMSE','1,428-month moving window; 171 predictions from January 2000-March 2014'],['B','Three Tesla GARCH models','Normal GARCH, ARMA-GARCH, and GARCH-in-mean; 100-day variance forecast'],['Further','Additional model','Student-t ARMA-GARCH and residual diagnostics']],[.65*inch,2.1*inch,3.85*inch]),
       p('Data decisions','H1x'),p('I restricted the Shiller workbook to the assignment endpoint even though it contains later predictor observations. This prevents the analysis from silently changing the requested historical experiment. I parsed the year-month field into an ordered monthly index and verified exactly 1,599 full-sample observations, including 1,428 initial training months and 171 rolling test months.'),
       p('I downloaded Tesla adjusted daily prices from its first available trading day and calculated percentage log returns. Adjusted prices incorporate split adjustments, which is essential for Tesla’s history. The cached price file makes the notebook reproducible without requiring a fresh download every time.'),PageBreak(),
       p('Part A reasoning','H1x'),p('The four OLS specifications match the assignment. I compare adjusted R² and RMSE because the combined model has an extra predictor. I also report AIC and BIC. Since the dependent variable is a ten-year forward return observed monthly, neighboring observations overlap extensively and ordinary standard errors are too optimistic. I therefore calculate Newey-West standard errors with 120 lags as an inferential supplement.'),
       p('For rolling validation, the prediction for each test month uses the immediately preceding 1,428 observations. The target month is excluded from estimation. This fixed window allows the coefficients to evolve while keeping the information set and training length consistent.'),
       p('Model 4 wins both comparisons. Its rolling RMSE is 3.76 percentage points, compared with 3.85 for ECY, 4.17 for TRCAPE, and 4.77 for CAPE. The rolling paths reveal underprediction across the models, so I report bias in addition to RMSE.'),
       p('Part B reasoning','H1x'),p('I fit the three assigned specifications with normal innovations and compare their maximized likelihoods and information criteria. AIC favors GARCH-in-mean, while BIC favors the no-mean model. This disagreement reflects the different complexity penalties, not a calculation error.'),
       p('For the assignment’s forecast display, I use the AIC winner because the task emphasizes forecasting and AIC is oriented toward expected predictive fit. I retain the BIC result as a qualification. All models converge, exhibit high but subunit persistence, and pass Ljung-Box checks for standardized and squared standardized residuals.'),PageBreak(),
       p('Further Inspection','H1x'),p('Normal innovations are often unrealistic for individual-stock returns. I therefore fit an ARMA-GARCH model with Student-t innovations. Its much lower AIC and BIC indicate that the extra tail parameter is justified. I present this separately so it does not replace the three requested models.'),
       p('Trade-offs and limitations','H1x'),p('The Shiller return target overlaps by construction, so the effective amount of independent information is smaller than 1,599 monthly rows suggest. Rolling forecasts evaluate historical relationships, but revised source data can change results. The Tesla GARCH exercise uses the latest available sample, so future downloads may yield different parameters and forecast levels. Conditional variance is not the same as realized future variance; it is a model-based expectation.'),
       p('Quality controls','H1x'),tbl([['Check','Result'],['Assignment periods','Verified: 1881-01 to 2014-03; rolling test 2000-01 to 2014-03'],['No lookahead','Verified: each rolling target is excluded from its training window'],['GARCH convergence','All three assigned fits and the extension converge'],['Residual diagnostics','No 5% Ljung-Box rejection for residuals or squared residuals'],['Forecast completeness','All 100 variance horizons retained in the notebook and CSV'],['Notebook execution','Every code cell executes and retains output'],['Language','First-person singular; no student name or date in PDFs']],[2.2*inch,4.4*inch]),
       p('Final conclusion','H1x'),p('I select the combined TRCAPE and ECY model for Part A because it is strongest both in sample and in rolling validation. For Part B, I use the GARCH-in-mean model as the AIC-selected assigned forecast and explicitly report that BIC prefers the simpler no-mean model. For further work, I prefer Student-t innovations because they represent Tesla’s heavy tails substantially better.','C')]
    doc.build(s,onFirstPage=footer,onLaterPages=footer); return out
if __name__=='__main__': print(summary()); print(review())
