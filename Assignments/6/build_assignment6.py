from pathlib import Path
import nbformat as nbf

ROOT = Path(__file__).resolve().parent
SUB, WORK = ROOT / "Sub", ROOT / "work"
SUB.mkdir(exist_ok=True); WORK.mkdir(exist_ok=True)
nb = nbf.v4.new_notebook()
nb["metadata"] = {"kernelspec":{"display_name":"Python 3","language":"python","name":"python3"},"language_info":{"name":"python","version":"3.12"}}
cells = []
cells.append(nbf.v4.new_markdown_cell("""# Assignment 6: Predicting Macroeconomic Variables with VAR and ARIMA

The notebook completes the assignment in two stages: **required Parts A and B first**, followed by clearly labeled **Further Inspection**.

### Date clarification
The assignment gives a June 2025 training endpoint but requests a December 2024-November 2025 forecast. One forecast origin cannot satisfy both. Therefore Part A trains through **November 2024** for the requested 12-month forecast, while Part B retrains through **June 2025** for the required July-August test. This preserves both instructions without future-data leakage."""))

cells.append(nbf.v4.new_code_cell("""from pathlib import Path
import os, json, warnings, itertools
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from fredapi import Fred
from statsmodels.tsa.api import VAR
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.tsa.stattools import adfuller, kpss
from sklearn.metrics import mean_squared_error, mean_absolute_error
warnings.filterwarnings('ignore')
sns.set_theme(style='whitegrid',context='notebook')
pd.set_option('display.max_columns',30)
WORK=Path('../work'); WORK.mkdir(exist_ok=True)
CACHE=WORK/'fred_monthly.csv'
SERIES={'oil':'DCOILWTICO','stock':'NASDAQCOM','job':'PAYEMS','cpi':'CPILFESL','frr':'DFF'}
LABELS={'oil':'WTI oil price','stock':'NASDAQ Composite','job':'Nonfarm payrolls','cpi':'Core CPI','frr':'Federal funds rate'}
START,END='1986-02-01','2025-08-31'
PART_A_END=pd.Timestamp('2024-11-30'); PART_A_DATES=pd.date_range('2024-12-31',periods=12,freq='ME')
PART_B_END=pd.Timestamp('2025-06-30'); TEST_DATES=pd.date_range('2025-07-31',periods=2,freq='ME')
P_REQUIRED=12
print('Assigned FRED series:',SERIES)"""))

cells.append(nbf.v4.new_markdown_cell("""## 1. FRED retrieval and monthly alignment
Daily observations are converted to calendar-month means; missing daily values are ignored during aggregation, equivalent to `na.rm=True`. No API key is stored in the notebook."""))

cells.append(nbf.v4.new_code_cell("""api_key=os.getenv('FRED_API_KEY')
if api_key:
    fred=Fred(api_key=api_key); raw={}
    for name,fid in SERIES.items():
        s=fred.get_series(fid,observation_start=START,observation_end=END)
        s.index=pd.to_datetime(s.index); raw[name]=s.resample('ME').mean()
    data0=pd.DataFrame(raw).loc[START:END]; data0.to_csv(CACHE,index_label='date'); mode='Fresh FRED API retrieval'
elif CACHE.exists():
    data0=pd.read_csv(CACHE,parse_dates=['date']).set_index('date'); mode='Cached prior FRED API retrieval'
else: raise RuntimeError('Set FRED_API_KEY for the first run.')
data0=data0.dropna(); data0.index=pd.DatetimeIndex(data0.index).to_period('M').to_timestamp('M')
data0=data0.loc['1986-02-28':'2025-08-31']
growth_names=['oil','stock','job','cpi']
data1=pd.DataFrame(index=data0.index)
for x in growth_names: data1[f'{x}_g']=np.log(data0[x]).diff()
data1['frr']=data0['frr']; data1=data1.dropna()
print(mode,'| sample',data0.index.min().date(),'to',data0.index.max().date(),'| rows',len(data0))
display(data0.head()); display(data0.tail())
display(pd.DataFrame({'Missing':data0.isna().sum(),'Min':data0.min(),'Max':data0.max()}))"""))

cells.append(nbf.v4.new_code_cell("""fig,axes=plt.subplots(5,1,figsize=(12,12),sharex=True)
for ax,x in zip(axes,data0.columns): ax.plot(data0.index,data0[x],color='#193B67',lw=1.2); ax.set_ylabel(LABELS[x])
axes[-1].set_xlabel('Month'); fig.suptitle('Assigned monthly macroeconomic series',fontsize=15,fontweight='bold')
fig.tight_layout(); fig.savefig(WORK/'01_level_series.png',dpi=180,bbox_inches='tight'); plt.show()
fig,axes=plt.subplots(5,1,figsize=(12,12),sharex=True)
for ax,x in zip(axes,data1.columns): ax.plot(data1.index,data1[x],color='#2A9D8F',lw=1); ax.axhline(0,color='black',lw=.5); ax.set_ylabel(x)
axes[-1].set_xlabel('Month'); fig.suptitle('Growth system: log differences and federal funds rate level',fontsize=15,fontweight='bold')
fig.tight_layout(); fig.savefig(WORK/'02_growth_series.png',dpi=180,bbox_inches='tight'); plt.show()"""))

cells.append(nbf.v4.new_markdown_cell("""## 2. Stationarity evidence
ADF and KPSS tests show why the first four variables are modeled in log differences. The federal funds rate remains in levels exactly as instructed."""))

cells.append(nbf.v4.new_code_cell("""def statrow(s,label):
    s=pd.Series(s).dropna(); ap=adfuller(s,autolag='AIC')[1]
    try: kp=kpss(s,regression='c',nlags='auto')[1]
    except: kp=np.nan
    return {'Series':label,'ADF p-value':ap,'KPSS p-value':kp,'ADF stationary':ap<.05,'KPSS stationary':kp>.05}
stationarity=[]
for x in growth_names:
    stationarity += [statrow(data0[x],f'{x} level'),statrow(data1[f'{x}_g'],f'{x} log growth')]
stationarity.append(statrow(data0.frr,'frr level (required)')); stationarity=pd.DataFrame(stationarity)
display(stationarity.style.format({'ADF p-value':'{:.4f}','KPSS p-value':'{:.4f}'}))"""))

cells.append(nbf.v4.new_markdown_cell("""# Part A. Required VAR level, VAR growth, and ARIMA forecasts
The level VAR uses 12 lags with constant and trend. The growth VAR uses 12 lags with a constant. Growth forecasts are compounded back to levels. Individual ARIMA orders are selected by training AIC."""))

cells.append(nbf.v4.new_code_cell("""def level_var(d,p=12): return VAR(d).fit(p,trend='ct')
def growth_var(d,p=12): return VAR(d).fit(p,trend='c')
def to_levels(g,last,dates):
    out=pd.DataFrame(index=dates,columns=data0.columns,dtype=float)
    for x in growth_names: out[x]=last[x]*np.exp(np.cumsum(g[f'{x}_g'].to_numpy()))
    out['frr']=g.frr.to_numpy(); return out
def choose_arima(s):
    s=pd.Series(s).astype(float); d=0; z=s.copy()
    while d<2 and adfuller(z.dropna(),autolag='AIC')[1]>=.05: d+=1; z=z.diff().dropna()
    cand=[]
    for p,q in itertools.product(range(4),range(4)):
        try:
            trend='ct' if d==0 else ('t' if d==1 else 'n')
            fit=ARIMA(s,order=(p,d,q),trend=trend,enforce_stationarity=False,enforce_invertibility=False).fit()
            cand.append((fit.aic,p,d,q,fit))
        except: pass
    return min(cand,key=lambda z:z[0])
def individual_arima(d,steps,dates):
    fc={}; orders={}; fits={}
    for x in d.columns:
        _,p,di,q,fit=choose_arima(d[x]); fc[x]=np.asarray(fit.forecast(steps)); orders[x]=(p,di,q); fits[x]=fit
    return pd.DataFrame(fc,index=dates),orders,fits
def var_forecasts(ld,gd,p,dates):
    vl=level_var(ld,p); vg=growth_var(gd,p)
    fl=pd.DataFrame(vl.forecast(ld.values[-p:],len(dates)),index=dates,columns=ld.columns)
    gr=pd.DataFrame(vg.forecast(gd.values[-p:],len(dates)),index=dates,columns=gd.columns)
    return vl,vg,fl,to_levels(gr,ld.iloc[-1],dates)

la=data0.loc[:PART_A_END]; ga=data1.loc[:PART_A_END]
vla,vga,fla,fga=var_forecasts(la,ga,12,PART_A_DATES)
faa,orders_a,arima_a=individual_arima(la,12,PART_A_DATES)
print('Part A origin:',la.index.max().date(),'| ARIMA orders:',orders_a)
print('Level VAR stable:',vla.is_stable(False),'| Growth VAR stable:',vga.is_stable(False))"""))

cells.append(nbf.v4.new_code_cell("""actual_a=data0.reindex(PART_A_DATES)
fig,axes=plt.subplots(5,1,figsize=(12,15),sharex=True)
for ax,x in zip(axes,data0.columns):
    ax.plot(data0.loc['2022-01-31':PART_A_END].index,data0.loc['2022-01-31':PART_A_END,x],color='black',label='History')
    ax.plot(fla.index,fla[x],'-o',ms=3,color='#E76F51',label='VAR level')
    ax.plot(fga.index,fga[x],'-o',ms=3,color='#2A9D8F',label='VAR growth -> level')
    ax.plot(faa.index,faa[x],'-o',ms=3,color='#6A4C93',label='Individual ARIMA')
    ax.plot(actual_a.index,actual_a[x],'-o',ms=3,color='#457B9D',lw=2,label='Available actual')
    ax.axvline(PART_A_END,color='gray',ls='--'); ax.set_ylabel(LABELS[x])
axes[0].legend(ncol=3,fontsize=8); axes[-1].set_xlabel('Month')
fig.suptitle('Part A: December 2024-November 2025 forecasts',fontsize=15,fontweight='bold')
fig.tight_layout(); fig.savefig(WORK/'03_part_a_forecasts.png',dpi=180,bbox_inches='tight'); plt.show()
display(pd.concat({'VAR level':fla,'VAR growth -> level':fga,'ARIMA':faa},axis=1).round(3))"""))

cells.append(nbf.v4.new_markdown_cell("""### Forecast comparison
- The **level VAR** extrapolates relationships among trending levels and includes an explicit trend. It may generate persistent or unstable paths when levels are nonstationary.
- The **growth VAR** models monthly changes and compounds them to levels, usually producing more conservative paths.
- **Individual ARIMA** ignores cross-variable feedback and can win when multivariate relationships are weak or unstable.

Part B evaluates accuracy on a common holdout rather than choosing from visual appearance."""))

cells.append(nbf.v4.new_markdown_cell("""## Part A impulse response functions
Both VAR systems use non-orthogonal 36-month IRFs and 1,000 Monte Carlo replications. Compare direction and persistence, not vertical magnitude, because the two systems use different units."""))

cells.append(nbf.v4.new_code_cell("""pairs0=[('oil','cpi'),('cpi','frr'),('frr','job'),('frr','stock')]
pairs1=[('oil_g','cpi_g'),('cpi_g','frr'),('frr','job_g'),('frr','stock_g')]
def irfplot(fit,pairs,title,path):
    ir=fit.irf(36); lo,hi=ir.errband_mc(orth=False,repl=1000,signif=.05,seed=2026); names=fit.names
    fig,axes=plt.subplots(2,2,figsize=(11,7),sharex=True)
    for ax,(imp,res) in zip(axes.flat,pairs):
        i,j=names.index(res),names.index(imp); h=np.arange(37)
        ax.plot(h,ir.irfs[:,i,j],color='#193B67',lw=2); ax.fill_between(h,lo[:,i,j],hi[:,i,j],color='#8FB3D9',alpha=.35)
        ax.axhline(0,color='black',lw=.7); ax.set_title(f'{imp} shock -> {res} response'); ax.set_xlabel('Months')
    fig.suptitle(title,fontsize=14,fontweight='bold'); fig.tight_layout(); fig.savefig(path,dpi=180,bbox_inches='tight'); plt.show()
irfplot(vla,pairs0,'Level VAR: non-orthogonal impulse responses',WORK/'04_irf_level.png')
irfplot(vga,pairs1,'Growth VAR: non-orthogonal impulse responses',WORK/'05_irf_growth.png')"""))

cells.append(nbf.v4.new_markdown_cell("""### IRF interpretation
- **Oil -> core CPI:** an indirect inflation response may be delayed because core CPI excludes food and energy.
- **Core CPI -> federal funds rate:** a positive response is consistent with policy tightening after inflation news.
- **Federal funds rate -> payrolls:** a negative response is consistent with tighter policy slowing employment.
- **Federal funds rate -> NASDAQ:** a negative response is consistent with higher discount rates and weaker expected growth.

An effect is statistically distinguishable from zero only where its confidence band excludes zero. These are model-based dynamic associations, not structural causal effects."""))

cells.append(nbf.v4.new_markdown_cell("""# Part B. July-August 2025 test errors
The models are retrained through June 2025. Growth forecasts are converted to levels before scoring. Overall performance is the sum of the five series-specific mean squared log errors (MSLE), preventing large-unit variables from dominating solely because of scale."""))

cells.append(nbf.v4.new_code_cell("""lb=data0.loc[:PART_B_END]; gb=data1.loc[:PART_B_END]; actual_b=data0.reindex(TEST_DATES)
vlb,vgb,flb,fgb=var_forecasts(lb,gb,12,TEST_DATES); fab,orders_b,arima_b=individual_arima(lb,2,TEST_DATES)
def scores(actual,fc):
    rows=[]
    for x in actual.columns:
        a=actual[x].to_numpy(float); f=np.maximum(fc[x].to_numpy(float),1e-9)
        rows.append({'Series':x,'MSLE':np.mean((np.log(f)-np.log(a))**2),'RMSE':np.sqrt(mean_squared_error(a,f)),'MAE':mean_absolute_error(a,f)})
    d=pd.DataFrame(rows); return d,float(d.MSLE.sum())
forecasts_b={'VAR level p=12':flb,'VAR growth p=12':fgb,'Individual ARIMA':fab}; details={}; rows=[]
for model,fc in forecasts_b.items():
    detail,total=scores(actual_b,fc); details[model]=detail; rows.append({'Model':model,'Total MSLE':total,'Mean series MSLE':total/5})
required_scores=pd.DataFrame(rows).sort_values('Total MSLE').reset_index(drop=True)
display(required_scores.style.format({'Total MSLE':'{:.6f}','Mean series MSLE':'{:.6f}'}))
display(pd.concat(details,names=['Model']).reset_index(level=0).style.format({'MSLE':'{:.6f}','RMSE':'{:,.3f}','MAE':'{:,.3f}'}))
print('Part B ARIMA orders:',orders_b)"""))

cells.append(nbf.v4.new_code_cell("""fig,axes=plt.subplots(5,1,figsize=(11,14),sharex=True)
for ax,x in zip(axes,data0.columns):
    ax.plot(data0.loc['2024-07-31':PART_B_END].index,data0.loc['2024-07-31':PART_B_END,x],color='black',label='Training history')
    for m,col in zip(forecasts_b,['#E76F51','#2A9D8F','#6A4C93']): ax.plot(TEST_DATES,forecasts_b[m][x],'-o',label=m,color=col)
    ax.plot(TEST_DATES,actual_b[x],'-o',color='#457B9D',lw=2.5,label='Actual'); ax.set_ylabel(LABELS[x])
axes[0].legend(ncol=2,fontsize=8); axes[-1].set_xlabel('Month'); fig.suptitle('Part B: July-August 2025 test forecasts',fontsize=15,fontweight='bold')
fig.tight_layout(); fig.savefig(WORK/'06_part_b_forecasts.png',dpi=180,bbox_inches='tight'); plt.show()
fig,ax=plt.subplots(figsize=(8,4.8)); sns.barplot(data=required_scores,x='Model',y='Total MSLE',ax=ax,palette=['#2A9D8F','#6A4C93','#E76F51'])
ax.set_title('Required models: total July-August 2025 MSLE',fontweight='bold')
for z in ax.containers: ax.bar_label(z,fmt='%.4f',padding=3)
fig.tight_layout(); fig.savefig(WORK/'07_required_msle.png',dpi=180,bbox_inches='tight'); plt.show()"""))

cells.append(nbf.v4.new_markdown_cell("""# Further Inspection
The required work is complete above. Lag 1-18 sensitivity is shown two ways: direct test-set tuning, as requested, and a more defensible training-only validation choice. Test-selected lags are explicitly labeled optimistic because July-August outcomes influence the choice."""))

cells.append(nbf.v4.new_code_cell("""sens=[]
for p in range(1,19):
    try:
        vl,vg,fl,fg=var_forecasts(lb,gb,p,TEST_DATES); _,sl=scores(actual_b,fl); _,sg=scores(actual_b,fg)
        sens += [{'System':'VAR level','Lag':p,'Test total MSLE':sl,'Stable':vl.is_stable(False)}, {'System':'VAR growth','Lag':p,'Test total MSLE':sg,'Stable':vg.is_stable(False)}]
    except: pass
lag_sensitivity=pd.DataFrame(sens)
display(lag_sensitivity.sort_values(['System','Test total MSLE']).groupby('System').head(6))
fig,ax=plt.subplots(figsize=(9,5)); sns.lineplot(data=lag_sensitivity,x='Lag',y='Test total MSLE',hue='System',marker='o',ax=ax)
ax.set_title('Lag sensitivity on the two-month test set\\n(descriptive; not an unbiased selection rule)',fontweight='bold'); ax.set_xticks(range(1,19))
fig.tight_layout(); fig.savefig(WORK/'08_lag_sensitivity.png',dpi=180,bbox_inches='tight'); plt.show()"""))

cells.append(nbf.v4.new_code_cell("""# Select lag using Jan-Jun 2025 validation, then evaluate July-August once.
vt_end=pd.Timestamp('2024-12-31'); vd=pd.date_range('2025-01-31',periods=6,freq='ME')
lv=data0.loc[:vt_end]; gv=data1.loc[:vt_end]; av=data0.reindex(vd); validation=[]
for p in range(1,19):
    try:
        vl,vg,fl,fg=var_forecasts(lv,gv,p,vd); _,sl=scores(av,fl); _,sg=scores(av,fg)
        validation += [{'System':'VAR level','Lag':p,'Validation MSLE':sl},{'System':'VAR growth','Lag':p,'Validation MSLE':sg}]
    except: pass
validation=pd.DataFrame(validation); chosen=validation.loc[validation.groupby('System')['Validation MSLE'].idxmin()]
tuned=[]
for _,r in chosen.iterrows():
    p=int(r.Lag); vl,vg,fl,fg=var_forecasts(lb,gb,p,TEST_DATES); fc=fl if r.System=='VAR level' else fg; _,ts=scores(actual_b,fc)
    tuned.append({'Model':f'{r.System} p={p}','Validation MSLE':r['Validation MSLE'],'Test total MSLE':ts,'Stable':(vl if r.System=='VAR level' else vg).is_stable(False)})
tuned_scores=pd.DataFrame(tuned).sort_values('Test total MSLE'); display(chosen); display(tuned_scores)
wl=vlb.test_whiteness(nlags=24,signif=.05,adjusted=True); wg=vgb.test_whiteness(nlags=24,signif=.05,adjusted=True)
diagnostics=pd.DataFrame([{'System':'VAR level p=12','Stable':vlb.is_stable(False),'Whiteness p-value':wl.pvalue,'Residuals white':wl.pvalue>.05},{'System':'VAR growth p=12','Stable':vgb.is_stable(False),'Whiteness p-value':wg.pvalue,'Residuals white':wg.pvalue>.05}])
display(diagnostics.style.format({'Whiteness p-value':'{:.4f}'}))"""))

cells.append(nbf.v4.new_markdown_cell("""## Conclusions and boundaries
- The lowest required total MSLE identifies the best model for July-August 2025.
- A lag chosen directly from the two test months is descriptive, not an unbiased generalization estimate.
- Validation-selected lags are more defensible because test outcomes do not select them.
- Level VAR forecasts and IRFs require caution when variables are nonstationary or the system is unstable.
- Non-orthogonal IRFs are dynamic model associations, not structural causal effects.
- Two test months are too few for a permanent model ranking."""))

cells.append(nbf.v4.new_code_cell("""best_required=required_scores.iloc[0].to_dict()
results={'sample_start':str(data0.index.min().date()),'sample_end':str(data0.index.max().date()),'rows':len(data0),'part_a_origin':str(PART_A_END.date()),'part_b_train_end':str(PART_B_END.date()),'required_scores':required_scores.to_dict('records'),'best_required':best_required,'arima_orders_a':{k:list(v) for k,v in orders_a.items()},'arima_orders_b':{k:list(v) for k,v in orders_b.items()},'level_var_stable':bool(vlb.is_stable(False)),'growth_var_stable':bool(vgb.is_stable(False)),'diagnostics':diagnostics.to_dict('records'),'lag_sensitivity':lag_sensitivity.to_dict('records'),'validation_selected':tuned_scores.to_dict('records'),'stationarity':stationarity.to_dict('records')}
with open(WORK/'results.json','w') as f: json.dump(results,f,indent=2,default=str)
fla.to_csv(WORK/'part_a_var_level.csv'); fga.to_csv(WORK/'part_a_var_growth.csv'); faa.to_csv(WORK/'part_a_arima.csv'); actual_b.to_csv(WORK/'part_b_actual.csv')
print('Best required model:',best_required['Model'],'| Total MSLE',f"{best_required['Total MSLE']:.6f}")
print('Saved exact results to',WORK.resolve())"""))

nb["cells"] = cells
out=SUB/"Assignment06.ipynb"; nbf.write(nb,out); print(out)
