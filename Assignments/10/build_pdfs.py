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
ss=getSampleStyleSheet();
ss.add(ParagraphStyle(name='T',parent=ss['Title'],fontName='Helvetica-Bold',fontSize=20,leading=24,textColor=NAVY,spaceAfter=10))
ss.add(ParagraphStyle(name='ST',parent=ss['Normal'],fontSize=10,leading=13,textColor=colors.HexColor('#555555'),spaceAfter=13))
ss.add(ParagraphStyle(name='H1x',parent=ss['Heading1'],fontName='Helvetica-Bold',fontSize=14,leading=17,textColor=NAVY,spaceAfter=8))
ss.add(ParagraphStyle(name='H2x',parent=ss['Heading2'],fontName='Helvetica-Bold',fontSize=11,leading=14,textColor=BLUE,spaceAfter=5))
ss.add(ParagraphStyle(name='B',parent=ss['BodyText'],fontName='Helvetica',fontSize=9.1,leading=13,spaceAfter=7))
ss.add(ParagraphStyle(name='S',parent=ss['BodyText'],fontName='Helvetica',fontSize=7.5,leading=9.5,spaceAfter=4))
ss.add(ParagraphStyle(name='C',parent=ss['BodyText'],fontName='Helvetica-Bold',fontSize=9.6,leading=13.5,textColor=NAVY,backColor=LIGHT,borderPadding=8,spaceAfter=9))
def p(x,s='B'): return Paragraph(x,ss[s])
def footer(can,doc):
    can.saveState(); can.setStrokeColor(colors.HexColor('#D9D9D9')); can.line(.65*inch,.48*inch,7.85*inch,.48*inch)
    can.setFont('Helvetica',7.5); can.setFillColor(colors.HexColor('#666666')); can.drawString(.65*inch,.3*inch,'Assignment 10'); can.drawRightString(7.85*inch,.3*inch,f'Page {doc.page}'); can.restoreState()
def tbl(data,widths,font=7.5):
    t=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT'); t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),NAVY),('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),('FONTNAME',(0,1),(-1,-1),'Helvetica'),('FONTSIZE',(0,0),(-1,-1),font),('LEADING',(0,0),(-1,-1),font+2.2),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,GRAY]),('LINEBELOW',(0,-1),(-1,-1),.4,colors.HexColor('#BFBFBF')),('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4)])); return t
def pic(name,width=7*inch,maxh=4.4*inch):
    path=WORK/name
    with PILImage.open(path) as im:w,h=im.size
    height=width*h/w
    if height>maxh:height=maxh;width=height*w/h
    return Image(str(path),width=width,height=height)

def summary():
    tests=pd.read_csv(WORK/'stationarity_tests.csv'); co=pd.read_csv(WORK/'ecm_coefficients.csv'); jo=pd.read_csv(WORK/'johansen_trace.csv'); fm=pd.read_csv(WORK/'forecast_metrics.csv')
    out=SUB/'Assignment10_Model_Summary.pdf'; doc=SimpleDocTemplate(str(out),pagesize=letter,leftMargin=.55*inch,rightMargin=.55*inch,topMargin=.55*inch,bottomMargin=.62*inch)
    s=[p('Assignment 10: Cointegration and Error Correction','T'),p('Dynamic Modeling and Forecasting in Big Data','ST'),p('Executive Summary','H1x'),
       p('I test whether the 30-year mortgage rate and 10-year Treasury rate share a stable long-run relationship. I use monthly observations from April 1971 through October 2026, unit-root tests, and a two-equation error correction model.'),
       p('Both rate levels are nonstationary, but their first differences and the mortgage-Treasury spread are stationary under ADF and DF-GLS. The mortgage-rate equation has a negative and highly significant adjustment coefficient. The Treasury-rate equation does not. The results support one cointegrating relationship in which mortgage rates perform the measurable adjustment.','C'),
       pic('01_rates_and_spread.png',6.9*inch),p('Figure 1. Month-end rates and the error-correction term, defined as the mortgage rate minus the Treasury rate.','S'),PageBreak(),
       p('Required Analysis - Unit-root tests','H1x')]
    rows=[['Series','Test','Statistic','5% critical','Reject unit root?']]+[[r.series,r.test,f'{r.statistic:.3f}',f'{r.critical_5pct:.3f}','Yes' if r.reject_5pct else 'No'] for _,r in tests.iterrows()]
    s += [tbl(rows,[1.35*inch,1*inch,1*inch,1*inch,1.2*inch]),Spacer(1,8),pic('02_stationarity_tests.png',6.7*inch,maxh=3.5*inch),
          p('Figure 2. Negative distances indicate rejection of the unit-root null at 5%.','S'),
          p('I fail to reject a unit root for m30 and t10 in levels. I reject a unit root for both first differences, so each rate is integrated of order one. I also reject a unit root for ec under both tests. Because the two I(1) rates have a stationary linear combination, the evidence supports cointegration with the assignment vector (1, -1).'),PageBreak(),
          p('Required Analysis - VECM','H1x'),pic('03_vecm_results.png',6.8*inch,maxh=3.7*inch)]
    ec=co[co.term=='ec_lag']; erows=[['Equation','Loading','Standard error','p-value']]+[[r.equation,f'{r.estimate:.4f}',f'{r.std_error:.4f}',f'{r.p_value:.4f}'] for _,r in ec.iterrows()]
    s += [tbl(erows,[2*inch,1*inch,1.2*inch,1*inch]),Spacer(1,7),
          p('Combined AIC selects two lags of short-run rate changes. The mortgage-rate loading is -0.0745 with p < 0.001. When the spread is one percentage point above equilibrium, the next monthly mortgage-rate change is approximately 0.075 percentage points lower, holding short-run dynamics fixed. The Treasury-rate loading is 0.0178 with p = 0.500, so it is not statistically significant.'),
          p('This answers the assignment question directly: the error-correction term is significant in the mortgage-rate equation but not in the Treasury-rate equation. Mortgage rates adjust toward the long-run relationship; the Treasury rate is weakly exogenous in this specification.','C'),PageBreak(),
          p('Further Inspection','H1x'),p('Johansen rank test','H2x')]
    jrows=[['Null','Trace statistic','5% critical','Decision']]+[[r.hypothesis,f'{r.trace_stat:.3f}',f'{r.critical_5:.2f}','Reject' if r.trace_stat>r.critical_5 else 'Do not reject'] for _,r in jo.iterrows()]
    frows=[['Series','Model','RMSE']]+[[r.series,r.model,f'{r.RMSE:.4f}'] for _,r in fm.iterrows()]
    s += [tbl(jrows,[1.2*inch,1.3*inch,1.1*inch,1.4*inch]),p('The trace test rejects zero cointegrating relationships but does not reject at most one, supporting cointegration rank one.'),
          p('Aggregation sensitivity and forecasting','H2x'),pic('04_further_inspection.png',6.8*inch,maxh=3.6*inch),p('Figure 4. Forecast comparison and expanding one-step mortgage-rate predictions.','S'),tbl(frows,[1.5*inch,1.7*inch,1*inch]),
          p('Monthly-average data preserve the stationary-spread and mortgage-adjustment conclusions. However, the ECM does not beat a random walk in the post-2014 one-step forecast comparison. Cointegration provides a long-run equilibrium mechanism, but it does not guarantee better short-horizon forecasts in every evaluation period.','C'),
          p('Sources: Assignment 10 instructions and Federal Reserve Economic Data series MORTGAGE30US and DGS10.','S')]
    doc.build(s,onFirstPage=footer,onLaterPages=footer);return out

def review():
    out=ROOT/'Assignment10_Process_Review.pdf';doc=SimpleDocTemplate(str(out),pagesize=letter,leftMargin=.65*inch,rightMargin=.65*inch,topMargin=.6*inch,bottomMargin=.65*inch)
    s=[p('Assignment 10: Process and Decision Review','T'),p('Reasoning, model choices, trade-offs, and quality controls','ST'),p('Requirement map','H1x'),tbl([['Requirement','Implementation'],['FRED data','MORTGAGE30US and DGS10 cached locally'],['Monthly conversion','Month-end observations; common sample begins April 1971'],['Error correction','ec = m30 - t10'],['Stationarity','ADF and DF-GLS on both levels, the spread, and first differences'],['VECM','Two equations; AIC-selected lags; significance of lagged spread'],['Further Inspection','Johansen rank, monthly-average sensitivity, rolling forecast comparison']],[2.05*inch,4.5*inch]),
       p('Data and timing decisions','H1x'),p('I use the last available observation in each completed month, matching the usual to.monthly workflow. I exclude the current partial month so the final observation has the same information structure as earlier months. The common sample contains 667 months from April 1971 through October 2026.'),
       p('Test specification','H1x'),p('I include a trend in the level tests because long interest-rate histories can exhibit persistent movement. I use an intercept for the spread and first differences. I report the statistic, 5% critical value, and decision for every ADF and DF-GLS test instead of relying only on a p-value label.'),PageBreak(),
       p('VECM design','H1x'),p('I estimate both adjustment equations. Each includes the lagged spread and two lags of both rate changes, with the lag count selected from one through twelve by combined AIC. Estimating both equations is necessary because significance can differ across variables. A negative mortgage loading means an unusually wide spread predicts downward mortgage-rate adjustment.'),
       p('Interpretation','H1x'),p('The mortgage loading is negative and significant, while the Treasury loading is insignificant. This does not mean Treasury rates never change. It means the lagged mortgage-Treasury disequilibrium adds measurable adjustment information to mortgage-rate changes after controlling for short-run dynamics, but not to Treasury-rate changes.'),
       p('Additional work','H1x'),p('The Johansen test supports rank one without imposing the assignment vector. Monthly averages reproduce the core conclusion, showing that it is not an artifact of month-end sampling. The expanding forecast comparison is deliberately out of sample and shows the random walk narrowly outperforming the ECM. I retain that negative forecast result because explanatory validity and predictive superiority are different questions.'),
       p('Trade-offs and limitations','H1x'),p('FRED series have different original frequencies: the mortgage rate is weekly and the Treasury yield is daily. Monthly conversion discards within-month detail. Current-vintage data may include revisions. Structural shifts in monetary policy, mortgage-market structure, and risk premiums can change the equilibrium spread. A linear VECM also assumes symmetric and constant adjustment.'),PageBreak(),
       p('Quality controls','H1x'),tbl([['Check','Result'],['Sample start','April 1971 verified'],['Incomplete month','Excluded'],['Required variables','m30, t10, and ec all tested with ADF and DF-GLS'],['Integration order','Both levels I(1); both first differences stationary'],['VECM loading','Both equations estimated and significance reported'],['Additional analysis','Johansen, aggregation sensitivity, and forecasts clearly separated'],['Notebook','All cells execute with retained outputs'],['Submission','Notebook, summary PDF, and tracker only']],[2.15*inch,4.45*inch]),
       p('Final conclusion','H1x'),p('I conclude that mortgage and Treasury rates are cointegrated. The mortgage rate corrects deviations from the long-run spread, while the Treasury rate does not show significant error-correction loading. The result is robust to monthly aggregation, but recent one-step forecasts do not outperform a random walk.','C')]
    doc.build(s,onFirstPage=footer,onLaterPages=footer);return out
if __name__=='__main__':print(summary());print(review())
