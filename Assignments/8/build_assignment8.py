from pathlib import Path
import nbformat as nbf

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'Sub'/'Assignment08.ipynb'
nb=nbf.v4.new_notebook()
nb['metadata']={'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'},'language_info':{'name':'python','version':'3.12'}}
c=[]

c.append(nbf.v4.new_markdown_cell("""# Assignment 8: State Space Models, Structural Change, and Leading Indicators

I complete the three parts in sequence. I forecast real GDP with four models, estimate structural breaks in a job-growth equation, and replicate the eight leading-indicator models from the GoDaddy-UCLA report. I place my additional indicator search under **Further Inspection**."""))

c.append(nbf.v4.new_code_cell("""from pathlib import Path
import json, subprocess, warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from IPython.display import display
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.metrics import mean_squared_error
import statsmodels.api as sm
from statsmodels.tsa.api import VAR

warnings.filterwarnings('ignore')
sns.set_theme(style='whitegrid',context='notebook')
ROOT=Path.cwd().resolve().parent if Path.cwd().name=='Sub' else Path.cwd().resolve()
WORK=ROOT/'work'; RAW=WORK/'raw'; WORK.mkdir(exist_ok=True)
MACRO=ROOT.parent/'7'/'Data and Script 7'/'W09c_macro.xlsx'
BIRTHS=ROOT/'Data & script for Assignment'/'est_births.xlsx'

def fred(series):
    p=RAW/f'{series}.csv'
    d=pd.read_csv(p,parse_dates=['observation_date']).rename(columns={'observation_date':'date',series:'value'})
    d['value']=pd.to_numeric(d['value'],errors='coerce')
    return d.dropna().set_index('date')['value'].sort_index()

def qlast(s):
    z=s.resample('QE').last(); z.index=z.index.to_period('Q'); return z
def qmean(s):
    z=s.resample('QE').mean(); z.index=z.index.to_period('Q'); return z
def log_growth(s): return 100*np.log(s).diff()
def rmse(a,b): return mean_squared_error(a,b)**0.5

gdp=fred('GDPC1'); gdp.index=gdp.index.to_period('Q')
print('Latest real GDP observation:',gdp.index[-1],f'{gdp.iloc[-1]:,.1f}')"""))

c.append(nbf.v4.new_markdown_cell("""# Part A: GDP forecast comparison

I train each model from 1990Q1 through 2023Q2 and test from 2023Q3 through the latest real GDP observation, 2026Q3. I fit PCA only on monthly macroeconomic observations through June 2023. The DFM uses three quarterly factors and a VAR with six lags, a constant, and a trend."""))

c.append(nbf.v4.new_code_cell("""macro=pd.read_excel(MACRO,sheet_name='data')
macro['time']=pd.to_datetime(macro['time']); macro=macro.set_index('time').sort_index()
macro_train=macro.loc['1990-01-01':'2023-06-30']
gdp_train=gdp.loc['1990Q1':'2023Q2']; gdp_test=gdp.loc['2023Q3':]
h=len(gdp_test)

scaler=StandardScaler().fit(macro_train)
z=scaler.transform(macro_train)
pca_all=PCA(n_components=10).fit(z)
pca3=PCA(n_components=3).fit(z)
pcm=pd.DataFrame(pca3.transform(z),index=macro_train.index,columns=['PC1','PC2','PC3'])
pcq=pcm.resample('QE').mean(); pcq.index=pcq.index.to_period('Q')
assert pcq.index.equals(gdp_train.index)

reg=sm.OLS(gdp_train.to_numpy(),sm.add_constant(pcq,has_constant='add').to_numpy()).fit()
var3=VAR(pcq).fit(6,trend='ct')
pcfc=pd.DataFrame(var3.forecast(pcq.values[-6:],steps=h),index=gdp_test.index,columns=pcq.columns)
dfm_fc=pd.Series(reg.predict(sm.add_constant(pcfc,has_constant='add').to_numpy()),index=gdp_test.index,name='DFM: 3 PCs, VAR(6)')

ev=pd.DataFrame({'PC':range(1,11),'Explained variance':pca_all.explained_variance_ratio_})
ev['Cumulative variance']=ev['Explained variance'].cumsum()
display(ev.style.format({'Explained variance':'{:.2%}','Cumulative variance':'{:.2%}'}))
print(f'Three-PC cumulative variance: {ev.loc[2,"Cumulative variance"]:.2%}')
print(f'DFM regression R-squared: {reg.rsquared:.4f} | VAR stable: {var3.is_stable(verbose=False)}')

fig,ax=plt.subplots(figsize=(9,5))
ax.bar(ev.PC,ev['Explained variance'],color='#5B8DB8'); ax.plot(ev.PC,ev['Cumulative variance'],'-o',color='#B84A4A')
ax.axvline(3.5,color='gray',ls='--'); ax.yaxis.set_major_formatter(lambda x,pos:f'{x:.0%}')
ax.set(title='Variance explained by the macroeconomic factors',xlabel='Principal component',ylabel='Share of variance',xticks=ev.PC)
fig.tight_layout(); fig.savefig(WORK/'01_part_a_pca.png',dpi=180,bbox_inches='tight'); plt.show()"""))

c.append(nbf.v4.new_markdown_cell("""## ARIMA and structural time-series forecasts

I run `forecast::auto.arima` and `StructTS` from the notebook so the estimates use the same R functions discussed in class. The two structural specifications are a local-level model and a local-linear-trend model."""))

c.append(nbf.v4.new_code_cell("""gdp_path=(RAW/'GDPC1.csv').as_posix()
r_code=f'''library(forecast)
d<-read.csv("{gdp_path}")
y<-ts(d$GDPC1[d$observation_date <= "2023-04-01"],start=c(1947,1),frequency=4)
h<-{h}
fa<-auto.arima(y); fl<-StructTS(y,type="level"); ft<-StructTS(y,type="trend")
cat("ORDER=",paste(arimaorder(fa),collapse=","),"\\n",sep="")
cat("ARIMA=",paste(as.numeric(forecast(fa,h=h)$mean),collapse=","),"\\n",sep="")
cat("LEVEL=",paste(as.numeric(forecast(fl,h=h)$mean),collapse=","),"\\n",sep="")
cat("TREND=",paste(as.numeric(forecast(ft,h=h)$mean),collapse=","),"\\n",sep="")'''
run=subprocess.run(['Rscript','-e',r_code],capture_output=True,text=True,check=True)
parsed=dict(x.split('=',1) for x in run.stdout.splitlines() if '=' in x)
arima_order=tuple(int(x) for x in parsed['ORDER'].split(','))
fc={
 'ARIMA':pd.Series([float(x) for x in parsed['ARIMA'].split(',')],index=gdp_test.index),
 'StructTS level':pd.Series([float(x) for x in parsed['LEVEL'].split(',')],index=gdp_test.index),
 'StructTS trend':pd.Series([float(x) for x in parsed['TREND'].split(',')],index=gdp_test.index),
 'DFM: 3 PCs, VAR(6)':dfm_fc}
parta=pd.concat([gdp_test.rename('Actual')]+[v.rename(k) for k,v in fc.items()],axis=1)
metrics_a=pd.DataFrame({'Model':list(fc),'RMSE':[rmse(gdp_test,x) for x in fc.values()]}).sort_values('RMSE')
print('auto.arima selected:',arima_order)
display(parta.style.format('{:,.1f}'))
display(metrics_a.style.format({'RMSE':'{:,.2f}'}))

fig,ax=plt.subplots(figsize=(11,6))
hist=gdp.loc['2018Q1':'2023Q2']; ax.plot(hist.index.to_timestamp(),hist,color='black',label='Training history')
ax.plot(gdp_test.index.to_timestamp(),gdp_test,'-o',lw=2.5,color='#17375E',label='Actual')
colors=['#D97732','#2A9D8F','#6A4C93','#C94C4C']
for (name,s),col in zip(fc.items(),colors): ax.plot(s.index.to_timestamp(),s,'--o',ms=3,color=col,label=name)
ax.axvline(pd.Period('2023Q2').end_time,color='gray',ls='--'); ax.set(title='Real GDP forecasts from 2023Q3',xlabel='Quarter',ylabel='Billions of chained 2017 dollars')
ax.legend(ncol=2); fig.tight_layout(); fig.savefig(WORK/'02_part_a_forecasts.png',dpi=180,bbox_inches='tight'); plt.show()

fig,ax=plt.subplots(figsize=(8,4.8)); bars=ax.bar(metrics_a.Model,metrics_a.RMSE,color=['#2A9D8F','#5B8DB8','#D97732','#6A4C93'])
ax.bar_label(bars,fmt='{:,.0f}',padding=3); ax.tick_params(axis='x',rotation=15); ax.set(title='Part A test RMSE',ylabel='RMSE')
fig.tight_layout(); fig.savefig(WORK/'03_part_a_rmse.png',dpi=180,bbox_inches='tight'); plt.show()"""))

c.append(nbf.v4.new_markdown_cell("""### Part A interpretation

I compare all four models on the same GDP levels and the same test quarters. The lowest RMSE identifies the best model for this period. I also inspect the forecast paths because a single RMSE can hide systematic underprediction, excessive trend extrapolation, or delayed turning points."""))

c.append(nbf.v4.new_markdown_cell(r"""# Part B: Structural change in job growth

I convert monthly payroll employment to quarter-end levels and calculate quarterly log growth. I calculate GDP growth from quarterly real GDP, add one lag of job growth, and use the balanced 1948Q1-2019Q4 sample. The equation is

\[
JobGrowth_t = \alpha + \beta_1 JobGrowth_{t-1} + \beta_2 GDPGrowth_t + \varepsilon_t.
\]"""))

c.append(nbf.v4.new_code_cell("""pay=fred('PAYEMS'); payq=qlast(pay)
jobg=log_growth(payq).rename('job_g'); gdpg=log_growth(gdp).rename('gdp_g')
partb=pd.concat([jobg,gdpg],axis=1).loc['1948Q1':'2019Q4']
partb['job_lag1']=partb['job_g'].shift(1); partb=partb.dropna()
X=sm.add_constant(partb[['job_lag1','gdp_g']]); full=sm.OLS(partb.job_g,X).fit(cov_type='HAC',cov_kwds={'maxlags':4})
full_table=pd.DataFrame({'Coefficient':full.params,'HAC SE':full.bse,'p-value':full.pvalues})
display(full_table.style.format('{:.4f}'))
print(f'Observations: {len(partb)} | R-squared: {full.rsquared:.4f}')

csv=WORK/'part_b_data.csv'; outcoef=WORK/'part_b_regime_coefficients.csv'; outbic=WORK/'part_b_break_bic.csv'
partb_csv=partb.reset_index(); partb_csv=partb_csv.rename(columns={partb_csv.columns[0]:'quarter'}); partb_csv['quarter']=partb_csv['quarter'].astype(str); partb_csv.to_csv(csv,index=False)
r_break=f'''library(strucchange)
d<-read.csv("{csv.as_posix()}")
bp<-breakpoints(job_g ~ job_lag1 + gdp_g,data=d)
b3<-breakpoints(bp,breaks=3)$breakpoints
fac<-breakfactor(bp,breaks=3,label="Regime")
seg<-lm(job_g ~ 0 + fac + fac:job_lag1 + fac:gdp_g,data=d)
cc<-as.data.frame(coef(summary(seg))); cc$term<-rownames(cc); rownames(cc)<-NULL
write.csv(cc,"{outcoef.as_posix()}",row.names=FALSE)
ss<-summary(bp)
bb<-data.frame(breaks=0:(ncol(ss$RSS)-1),BIC=as.numeric(ss$RSS["BIC",]))
write.csv(bb,"{outbic.as_posix()}",row.names=FALSE)
fs<-Fstats(job_g ~ job_lag1 + gdp_g,data=d,from=0.15)
st<-sctest(fs)
cat("BREAKS=",paste(b3,collapse=","),"\\n",sep="")
cat("STRUCT_P=",st$p.value,"\\n",sep="")'''
rb=subprocess.run(['Rscript','-e',r_break],capture_output=True,text=True,check=True)
rout=dict(x.split('=',1) for x in rb.stdout.splitlines() if '=' in x)
bidx=[int(x) for x in rout['BREAKS'].split(',')]; structural_p=float(rout['STRUCT_P'])
break_dates=[str(partb.index[i-1]) for i in bidx]
regime_coef=pd.read_csv(outcoef); break_bic=pd.read_csv(outbic)
print('Three break dates:',', '.join(break_dates))
print(f'supF structural-stability test p-value: {structural_p:.6g}')
display(regime_coef.style.format({'Estimate':'{:.4f}','Std. Error':'{:.4f}','t value':'{:.2f}','Pr(>|t|)':'{:.4f}'}))

fig,axes=plt.subplots(2,1,figsize=(11,8),sharex=True)
axes[0].plot(partb.index.to_timestamp(),partb.job_g,color='#244A73'); axes[0].set_ylabel('Job growth (%)')
axes[1].plot(partb.index.to_timestamp(),partb.gdp_g,color='#2A9D8F'); axes[1].set_ylabel('GDP growth (%)'); axes[1].set_xlabel('Quarter')
for ax in axes:
 for d in break_dates: ax.axvline(pd.Period(d).end_time,color='#B84A4A',ls='--',lw=1.4)
axes[0].set_title('Job and GDP growth with three estimated structural breaks')
fig.tight_layout(); fig.savefig(WORK/'04_part_b_breaks.png',dpi=180,bbox_inches='tight'); plt.show()

fig,ax=plt.subplots(figsize=(8,4.5)); ax.plot(break_bic.breaks,break_bic.BIC,'-o',color='#244A73')
ax.axvline(3,color='#B84A4A',ls='--'); ax.set(title='Break-model BIC',xlabel='Number of breaks',ylabel='BIC')
fig.tight_layout(); fig.savefig(WORK/'05_part_b_bic.png',dpi=180,bbox_inches='tight'); plt.show()"""))

c.append(nbf.v4.new_markdown_cell("""### Part B interpretation

I use the break dates to divide the sample into four regimes. I compare each regime's intercept, job-growth persistence, and contemporaneous GDP-growth coefficient. Changes in these estimates show whether the level and transmission parameters remain stable across the full sample."""))

c.append(nbf.v4.new_markdown_cell("""# Part C: Leading indicators

I replicate Models 1–8 from the report. Models 1–4 use real S&P 500 returns. Models 5–8 use establishment-birth growth. Each model includes the indicator at lags 0–4 and four lags of the dependent variable. I report HAC-adjusted inference, the joint significance of the indicator terms, and the increase in adjusted R-squared over the autoregressive baseline."""))

c.append(nbf.v4.new_code_cell("""spx=pd.read_csv(RAW/'SPX_daily.csv',parse_dates=['date']).set_index('date').adjusted
spxq=qmean(spx); spxret=log_growth(spxq).rename('stock_nominal')
cpiq=qlast(fred('CPIAUCSL')); infl=log_growth(cpiq).rename('inflation')
stock_real=(spxret-infl).rename('stock_real')
pceg=log_growth(qlast(fred('PCE'))).rename('pce_g')
unrate=qmean(fred('UNRATE')).rename('unrate')

bw=pd.read_excel(BIRTHS,sheet_name='BLS Data Series',skiprows=15)
bw=bw[['Year','Qtr1','Qtr2','Qtr3','Qtr4']]
bl=bw.melt(id_vars='Year',var_name='q',value_name='births').dropna()
bl['quarter']=pd.PeriodIndex(bl.Year.astype(int).astype(str)+'Q'+bl.q.str.extract(r'(\\d)').iloc[:,0],freq='Q')
births=bl.set_index('quarter').births.astype(float).sort_index(); birthg=log_growth(births).rename('births_g')

lead=pd.concat([gdpg,jobg,pceg,unrate,stock_real,birthg],axis=1)

def ardl_result(data,y,x,label,l0=True):
    d=pd.DataFrame({y:data[y]})
    start=0 if l0 else 1
    xcols=[]
    for j in range(start,5): d[f'{x}_L{j}']=data[x].shift(j); xcols.append(f'{x}_L{j}')
    ycols=[]
    for j in range(1,5): d[f'{y}_L{j}']=data[y].shift(j); ycols.append(f'{y}_L{j}')
    d=d.dropna(); fit=sm.OLS(d[y],sm.add_constant(d[xcols+ycols])).fit(cov_type='HAC',cov_kwds={'maxlags':4})
    base=sm.OLS(d[y],sm.add_constant(d[ycols])).fit(cov_type='HAC',cov_kwds={'maxlags':4})
    R=np.zeros((len(xcols),len(fit.params)))
    for i,col in enumerate(xcols): R[i,list(fit.params.index).index(col)]=1
    wp=float(fit.wald_test(R,scalar=True).pvalue)
    sig=[str(j) for j in range(1,5) if f'{x}_L{j}' in fit.pvalues and fit.pvalues[f'{x}_L{j}']<.10]
    return {'Model':label,'Outcome':y,'Indicator':x,'N':int(fit.nobs),'R2':fit.rsquared,'Adj R2':fit.rsquared_adj,
            'Incremental Adj R2':fit.rsquared_adj-base.rsquared_adj,'Joint HAC p':wp,'Significant leading lags':','.join(sig) or 'None',
            'Sum indicator coefficients':fit.params[xcols].sum()},fit

specs=[('gdp_g','stock_real','Model 1'),('pce_g','stock_real','Model 2'),('job_g','stock_real','Model 3'),('unrate','stock_real','Model 4'),
       ('gdp_g','births_g','Model 5'),('pce_g','births_g','Model 6'),('job_g','births_g','Model 7'),('unrate','births_g','Model 8')]
rows=[]; fits={}
for y,x,label in specs:
    row,fit=ardl_result(lead,y,x,label); rows.append(row); fits[label]=fit
models18=pd.DataFrame(rows)
display(models18.style.format({'R2':'{:.3f}','Adj R2':'{:.3f}','Incremental Adj R2':'{:+.3f}','Joint HAC p':'{:.4f}','Sum indicator coefficients':'{:+.3f}'}))

fig,ax=plt.subplots(figsize=(10,5.5)); plot=models18.pivot(index='Outcome',columns='Indicator',values='Incremental Adj R2')
sns.heatmap(plot,annot=True,fmt='+.3f',center=0,cmap='RdYlBu',ax=ax); ax.set_title('Incremental adjusted R-squared in Models 1-8')
fig.tight_layout(); fig.savefig(WORK/'06_part_c_models18.png',dpi=180,bbox_inches='tight'); plt.show()"""))

c.append(nbf.v4.new_markdown_cell("""### Part C interpretation

I interpret an indicator as having leading information when its lagged terms are jointly informative or individual lags are significant after HAC adjustment. I distinguish this from a contemporaneous association at lag zero. I also compare the augmented model with its autoregressive baseline so statistical significance is not the only criterion."""))

c.append(nbf.v4.new_markdown_cell("""# Further Inspection: Additional leading indicators

I examine four public indicators with plausible lead times: the 10-year/3-month Treasury spread, initial unemployment claims growth, building-permit growth, and consumer sentiment. I use indicator lags 1–4 only, so the forecast comparison measures genuinely available leading information rather than a contemporaneous relationship. I evaluate rolling one-quarter forecasts over 2010Q1–2019Q4 to avoid selecting on the pandemic period."""))

c.append(nbf.v4.new_code_cell("""term=qmean(fred('T10Y3M')).rename('Term spread')
claims_g=log_growth(qmean(fred('ICSA'))).rename('Initial claims growth')
permit_g=log_growth(qlast(fred('PERMIT'))).rename('Building permit growth')
sent=qmean(fred('UMCSENT')).rename('Consumer sentiment')
extra=pd.concat([gdpg,jobg,term,claims_g,permit_g,sent],axis=1).loc[:'2019Q4']

def rolling_ratio(data,y,x,start='2010Q1'):
    d=pd.DataFrame({y:data[y]})
    xcols=[]; ycols=[]
    for j in range(1,5): d[f'{x}_L{j}']=data[x].shift(j); xcols.append(f'{x}_L{j}')
    for j in range(1,5): d[f'{y}_L{j}']=data[y].shift(j); ycols.append(f'{y}_L{j}')
    d=d.dropna(); preds0=[]; preds1=[]; actual=[]
    for q in d.loc[start:].index:
        train=d.loc[d.index<q]
        if len(train)<40: continue
        f0=sm.OLS(train[y],sm.add_constant(train[ycols])).fit()
        f1=sm.OLS(train[y],sm.add_constant(train[xcols+ycols])).fit()
        row=d.loc[[q]]; preds0.append(float(f0.predict(sm.add_constant(row[ycols],has_constant='add')).iloc[0]))
        preds1.append(float(f1.predict(sm.add_constant(row[xcols+ycols],has_constant='add')).iloc[0])); actual.append(float(row[y].iloc[0]))
    return rmse(actual,preds1)/rmse(actual,preds0),rmse(actual,preds0),rmse(actual,preds1),len(actual)

screen=[]
for y in ['gdp_g','job_g']:
 for x in ['Term spread','Initial claims growth','Building permit growth','Consumer sentiment']:
    row,_=ardl_result(extra,y,x,f'{y}: {x}',l0=False)
    ratio,b0,b1,n=rolling_ratio(extra,y,x)
    screen.append({'Outcome':y,'Indicator':x,'Joint HAC p':row['Joint HAC p'],'Incremental Adj R2':row['Incremental Adj R2'],
                   'Forecast RMSE ratio':ratio,'Baseline RMSE':b0,'Indicator RMSE':b1,'Forecast quarters':n,'Significant lags':row['Significant leading lags']})
screen=pd.DataFrame(screen).sort_values(['Outcome','Forecast RMSE ratio'])
display(screen.style.format({'Joint HAC p':'{:.4f}','Incremental Adj R2':'{:+.3f}','Forecast RMSE ratio':'{:.3f}','Baseline RMSE':'{:.3f}','Indicator RMSE':'{:.3f}'}))

fig,axes=plt.subplots(1,2,figsize=(13,5))
for ax,y in zip(axes,['gdp_g','job_g']):
    z=screen[screen.Outcome==y].set_index('Indicator')['Forecast RMSE ratio'].sort_values()
    cols=['#2A9D8F' if v<1 else '#C94C4C' for v in z]
    ax.barh(z.index,z.values,color=cols); ax.axvline(1,color='black',ls='--'); ax.set_title(f'{y}: augmented / baseline RMSE'); ax.set_xlabel('RMSE ratio')
fig.tight_layout(); fig.savefig(WORK/'07_further_indicators.png',dpi=180,bbox_inches='tight'); plt.show()"""))

c.append(nbf.v4.new_markdown_cell("""## Conclusion

I base my Part A conclusion on the common test-period RMSEs. I base my Part B conclusion on the three estimated break dates and the regime-specific coefficients. In Part C, I separate contemporaneous correlations from leading relationships and use rolling forecasts to check whether additional indicators improve predictions outside the estimation sample."""))

c.append(nbf.v4.new_code_cell("""best_a=metrics_a.iloc[0]
results={
 'part_a':{'test_start':str(gdp_test.index[0]),'test_end':str(gdp_test.index[-1]),'quarters':h,'arima_order':list(arima_order),
           'three_pc_variance':float(ev.loc[2,'Cumulative variance']),'dfm_r2':float(reg.rsquared),'var_stable':bool(var3.is_stable(verbose=False)),
           'rmse':{r.Model:float(r.RMSE) for _,r in metrics_a.iterrows()},'best_model':str(best_a.Model)},
 'part_b':{'balanced_start':'1948Q1','regression_start':str(partb.index[0]),'sample_end':str(partb.index[-1]),'n':len(partb),'break_dates':break_dates,'structural_test_p':float(structural_p),
           'full_r2':float(full.rsquared),'full_coefficients':full_table.reset_index().rename(columns={'index':'term'}).to_dict('records')},
 'part_c':{'models_1_8':models18.to_dict('records'),'additional_indicators':screen.to_dict('records')}
}
(WORK/'results.json').write_text(json.dumps(results,indent=2))
parta.to_csv(WORK/'part_a_forecasts.csv'); metrics_a.to_csv(WORK/'part_a_metrics.csv',index=False)
models18.to_csv(WORK/'part_c_models_1_8.csv',index=False); screen.to_csv(WORK/'part_c_indicator_screen.csv',index=False)
print(json.dumps(results,indent=2))"""))

nb['cells']=c
OUT.parent.mkdir(parents=True,exist_ok=True)
nbf.write(nb,OUT)
print(OUT)
