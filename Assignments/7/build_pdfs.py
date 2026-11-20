from pathlib import Path
import json
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak

ROOT=Path(__file__).resolve().parent
WORK=ROOT/'work'
SUB=ROOT/'Sub'
R=json.loads((WORK/'results.json').read_text())

navy=colors.HexColor('#183F6B'); blue=colors.HexColor('#DCE8F4'); pale=colors.HexColor('#F3F6FA'); gray=colors.HexColor('#606770')
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='TitleN',parent=styles['Title'],fontName='Helvetica',fontSize=21,leading=25,textColor=navy,alignment=TA_CENTER,spaceAfter=10))
styles.add(ParagraphStyle(name='H1N',parent=styles['Heading1'],fontName='Helvetica',fontSize=15,leading=18,textColor=navy,spaceBefore=7,spaceAfter=5))
styles.add(ParagraphStyle(name='H2N',parent=styles['Heading2'],fontName='Helvetica',fontSize=12,leading=15,textColor=navy,spaceBefore=5,spaceAfter=3))
styles.add(ParagraphStyle(name='BodyN',parent=styles['BodyText'],fontName='Helvetica',fontSize=9.3,leading=12.4,spaceAfter=6))
styles.add(ParagraphStyle(name='SmallN',parent=styles['BodyText'],fontName='Helvetica',fontSize=7.5,leading=9.5,textColor=gray,spaceAfter=4))
styles.add(ParagraphStyle(name='CalloutN',parent=styles['BodyText'],fontName='Helvetica',fontSize=10,leading=13,textColor=navy,backColor=blue,borderPadding=7,spaceBefore=5,spaceAfter=6))

def P(text,style='BodyN'): return Paragraph(text,styles[style])
def table(data,widths=None,font=8.3):
    t=Table(data,colWidths=widths,repeatRows=1)
    t.setStyle(TableStyle([
        ('BACKGROUND',(0,0),(-1,0),navy),('TEXTCOLOR',(0,0),(-1,0),colors.white),('FONTNAME',(0,0),(-1,0),'Helvetica-Bold'),
        ('FONTNAME',(0,1),(-1,-1),'Helvetica'),('FONTSIZE',(0,0),(-1,-1),font),('LEADING',(0,0),(-1,-1),font+2),
        ('GRID',(0,0),(-1,-1),.4,colors.HexColor('#9CB4CF')),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,pale]),
        ('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5)
    ]))
    return t

def footer(canvas,doc,label):
    canvas.saveState(); canvas.setFont('Helvetica',7); canvas.setFillColor(colors.HexColor('#777777'))
    canvas.drawString(.65*inch,.43*inch,label); canvas.drawRightString(7.85*inch,.43*inch,f'Page {doc.page}')
    canvas.restoreState()

def build_summary():
    path=SUB/'Assignment07_Model_Summary.pdf'
    doc=SimpleDocTemplate(str(path),pagesize=letter,rightMargin=.62*inch,leftMargin=.62*inch,topMargin=.55*inch,bottomMargin=.62*inch)
    req=[['Model','Test RMSE'],['ARIMA',f"{R['arima']['rmse']:,.2f}"],['DFM: 5 PCs and VAR(4)',f"{R['dfm_required']['rmse']:,.2f}"]]
    forecasts=[['Quarter','Actual','ARIMA','DFM']]
    for x in R['forecast_table']:
        forecasts.append([x['quarter'],f"{x['Actual']:,.1f}",f"{x['ARIMA']:,.1f}",f"{x['DFM (5 PCs, VAR(4))']:,.1f}"])
    s=[P('Assignment 7: Dynamic Factor Model and ARIMA','TitleN'),
       P('Forecasting real GDP from 2023Q3 through 2024Q2','SmallN'),
       P('Data and sample','H1N'),
       P('I used 110 monthly macroeconomic indicators from January 1990 through June 2023. I standardized the indicators and estimated five principal components. I averaged the monthly factor scores within each quarter and aligned them with quarterly real GDP. My GDP training sample ends in 2023Q2, and I reserved the next four quarters for testing.'),
       P('Principal components','H1N'),
       P(f"The first five components explain <b>{R['pca']['five_pc_cumulative_variance']:.1%}</b> of the standardized macroeconomic variation."),
       Image(str(WORK/'01_explained_variance.png'),width=6.55*inch,height=3.64*inch),
       P('The explained-variance result shows that five components retain most of the broad co-movement in the 110 indicators. This compression reduces the number of variables entering the GDP model.'),
       PageBreak(),P('Model construction','TitleN'),
       P('ARIMA','H1N'),P(f"I used forecast::auto.arima on the GDP training sample. It selected ARIMA{tuple(R['arima']['order'])} with drift. The test observations did not influence model selection."),
       P('Dynamic factor model','H1N'),P('I regressed GDP on the five quarterly factors. I then estimated a VAR with four lags, a constant, and a trend for the five factors. I forecast the factors four quarters ahead and passed those forecasts through the GDP regression.'),
       P(f"The factor regression has an in-sample R-squared of <b>{R['dfm_required']['regression_r2']:.4f}</b>. The five-factor VAR is stable."),
       Image(str(WORK/'03_insample_fit.png'),width=6.65*inch,height=3.32*inch),
       P('The high in-sample fit does not guarantee an accurate out-of-sample forecast. The factor paths must also be forecast accurately.'),
       PageBreak(),P('Test-period results','TitleN'),table(req,[3.8*inch,1.6*inch],9),Spacer(1,7),
       Image(str(WORK/'04_forecast_comparison.png'),width=6.7*inch,height=3.69*inch),
       P(f"I find that <b>ARIMA has the lower test RMSE</b>: {R['arima']['rmse']:,.2f}, compared with {R['dfm_required']['rmse']:,.2f} for the five-factor DFM.",'CalloutN'),
       table(forecasts,[1.15*inch,1.45*inch,1.45*inch,1.45*inch],8.5),
       P('ARIMA stays closer to the observed upward GDP path in each test quarter. The DFM forecasts are consistently below the observed levels, so its errors accumulate into a larger RMSE.'),
       PageBreak(),P('Further Inspection','TitleN'),
       P('I evaluated two through ten principal components and VAR lags one through eight. I selected the setting using 2021Q3-2023Q2 as a validation period, then refit it through 2023Q2 before evaluating the final test period.'),
       Image(str(WORK/'06_validation_heatmap.png'),width=6.25*inch,height=4.17*inch),
       P(f"Validation selected <b>{R['validation_selected']['pcs']} components and VAR({R['validation_selected']['var_lag']})</b>. Its final test RMSE is {R['validation_selected']['test_rmse']:,.2f}. This improves on the five-component DFM but remains less accurate than ARIMA."),
       P('Conclusion','H1N'),P('My results favor ARIMA for this four-quarter test period. The macroeconomic factors explain GDP well in sample, but forecast errors in the factors weaken the DFM forecast. I treat the ranking as evidence for this period rather than a permanent conclusion because the test sample contains only four quarters and the underlying data can be revised.'),
       P('Sources: Federal Reserve Bank of St. Louis, GDPC1; W09c_macro.xlsx; Assignment 7 instructions.','SmallN')]
    doc.build(s,onFirstPage=lambda c,d:footer(c,d,'Assignment 7 model summary'),onLaterPages=lambda c,d:footer(c,d,'Assignment 7 model summary'))
    return path

def build_review():
    path=ROOT/'Assignment07_Process_Review.pdf'
    doc=SimpleDocTemplate(str(path),pagesize=letter,rightMargin=.7*inch,leftMargin=.7*inch,topMargin=.58*inch,bottomMargin=.65*inch)
    requirements=[['Question','My implementation'],
                  ['Training period','1990Q1-2023Q2'],['Test period','2023Q3-2024Q2'],['ARIMA','Training-only AIC search; four-quarter forecast'],
                  ['PCA','Five components from 110 standardized monthly indicators'],['GDP model','OLS of GDP level on five quarterly factor scores'],
                  ['Factor dynamics','VAR(4) with constant and trend'],['Comparison','Common four-quarter RMSE'],['Extension','Validation-selected factors and lag']]
    checks=[['Check','Result'],['Macro endpoint is June 2023','Passed'],['No incomplete 2023Q3 macro average','Passed'],['GDP dates selected explicitly','Passed'],
            ['PCA fitted on training observations','Passed'],['Five PCs used in main DFM','Passed'],['VAR(4), constant and trend','Passed'],['Four-quarter forecasts','Passed'],
            ['Common actual test observations','Passed'],['Notebook outputs retained','Passed'],['Further Inspection separated','Passed'],['No API key stored','Passed']]
    s=[P('Assignment 7 Process Review','TitleN'),P('My modeling decisions, checks, and tradeoffs','SmallN'),
       P('Purpose','H1N'),P('I use this memo to document how I interpreted the assignment, constructed the models, and checked the final files. I keep it outside the submission folder.'),
       P('Assignment map','H1N'),table(requirements,[2.0*inch,4.5*inch],8.3),
       PageBreak(),P('1. Data preparation','TitleN'),
       P('Monthly macroeconomic data','H1N'),P('The workbook contains 404 monthly rows through August 2023. July and August do not form a complete 2023Q3. I excluded them and retained 402 complete months through June 2023.'),
       P('GDP dates','H1N'),P('I selected GDP by quarter labels rather than positional row numbers. This protects the test window from changes in the length of the FRED series.'),
       P('Standardization and PCA','H1N'),P('I standardized all 110 indicators before PCA because their units differ. I fitted the scaler and PCA on the training sample. The first five components explain 89.1% of standardized variance.'),
       P('Quarterly alignment','H1N'),P('I averaged monthly factor scores within each complete quarter. This produces 134 quarterly observations from 1990Q1 through 2023Q2, matching the GDP training sample exactly.'),
       P('2. Model design','H1N'),P('ARIMA','H2N'),P(f"I ran forecast::auto.arima on the GDP training sample from within my Python notebook. It selected ARIMA{tuple(R['arima']['order'])} with drift."),
       P('Five-factor DFM','H2N'),P('I estimated an OLS relationship between GDP and five quarterly factors. I modeled those factors jointly using VAR(4) with a constant and trend, forecast four factor observations, and used the regression to predict GDP.'),
       PageBreak(),P('3. Results and interpretation','TitleN'),table([['Model','RMSE'],['ARIMA',f"{R['arima']['rmse']:,.2f}"],['DFM: 5 PCs and VAR(4)',f"{R['dfm_required']['rmse']:,.2f}"],['Validation DFM',f"{R['validation_selected']['test_rmse']:,.2f}"]],[4.5*inch,1.5*inch],9),
       Image(str(WORK/'05_rmse.png'),width=5.9*inch,height=3.79*inch),
       P('ARIMA has the lower RMSE in the main comparison. The DFM has an excellent in-sample fit, but its factor forecasts imply GDP levels below the actual path. This shows why I compare models out of sample rather than choosing from in-sample R-squared.'),
       P('RMSE tradeoff','H1N'),P('RMSE keeps the GDP errors in billions of chained 2017 dollars and penalizes large errors more heavily. Because both models forecast the same variable over the same dates, the comparison is direct.'),
       P('Limits','H1N'),P('Four observations provide a narrow test. The result can also change after FRED revisions. I therefore describe ARIMA as better for this test period rather than universally better.'),
       PageBreak(),P('4. Further Inspection','TitleN'),
       P('Validation design','H1N'),P('I used 2021Q3-2023Q2 to select the factor count and VAR lag. I did not use 2023Q3-2024Q2 for model selection. This preserves the final test as an out-of-sample evaluation.'),
       Image(str(WORK/'06_validation_heatmap.png'),width=6.25*inch,height=4.17*inch),
       P(f"The validation exercise selected {R['validation_selected']['pcs']} components and VAR({R['validation_selected']['var_lag']}). Its final RMSE of {R['validation_selected']['test_rmse']:,.2f} improves on the five-component DFM but does not beat ARIMA."),
       P('Tradeoff','H1N'),P('Additional factors can capture more information, but they also increase the dimension of the VAR. Longer lags add dynamics but consume degrees of freedom. Validation balances these choices without optimizing directly on the final test observations.'),
       PageBreak(),P('5. Quality-control checklist','TitleN'),table(checks,[5.45*inch,1.0*inch],8.2),
       P('Review order','H1N'),P('I review the executed notebook for calculations and retained outputs, the model summary for the concise narrative, and the tracker for CRISP-DM documentation. I keep this memo in the Assignment 7 parent folder.'),
       P('Sources: Assignment07_MEB20260829-1.pdf, H07a_pca.R, H07b_dfactor.R, W09c_macro.xlsx, and FRED GDPC1.','SmallN')]
    doc.build(s,onFirstPage=lambda c,d:footer(c,d,'Assignment 7 process review - not a submission file'),onLaterPages=lambda c,d:footer(c,d,'Assignment 7 process review - not a submission file'))
    return path

if __name__=='__main__':
    print(build_summary())
    print(build_review())
