from pathlib import Path
import nbformat as nbf

ROOT=Path(__file__).resolve().parent
SUB=ROOT/'Sub'; SUB.mkdir(exist_ok=True)
nb=nbf.v4.new_notebook()
nb['metadata']['kernelspec']={'display_name':'Python 3','language':'python','name':'python3'}
nb['metadata']['language_info']={'name':'python','version':'3.12'}
c=[]
c.append(nbf.v4.new_markdown_cell("""# Assignment 9: Rolling Models and GARCH

I examine whether long-horizon valuation indicators predict real stock returns and whether their coefficients remain stable through time. I then compare three GARCH specifications for Tesla returns and forecast conditional variance for the next 100 trading days. I complete the assigned models first and place my additional analysis under **Further Inspection**."""))
c.append(nbf.v4.new_code_cell("""from pathlib import Path
import json, subprocess, warnings
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
from IPython.display import display

warnings.filterwarnings('ignore')
ROOT=Path.cwd().parent if Path.cwd().name=='Sub' else Path.cwd(); WORK=ROOT/'work'; WORK.mkdir(exist_ok=True)
plt.style.use('seaborn-v0_8-whitegrid')
COLORS=['#2F75B5','#70AD47','#ED7D31','#7030A0']

def ols_fit(y, X, hac_lags=None):
    y=np.asarray(y,float); X=np.asarray(X,float); n,k=X.shape
    beta=np.linalg.lstsq(X,y,rcond=None)[0]; resid=y-X@beta
    sse=float(resid@resid); sigma2=sse/(n-k); bread=np.linalg.inv(X.T@X)
    if hac_lags is None:
        cov=sigma2*bread
    else:
        meat=np.zeros((k,k))
        xe=X*resid[:,None]; meat=xe.T@xe
        for lag in range(1,hac_lags+1):
            w=1-lag/(hac_lags+1); gamma=xe[lag:].T@xe[:-lag]
            meat += w*(gamma+gamma.T)
        cov=bread@meat@bread
    se=np.sqrt(np.diag(cov)); t=beta/se; p=2*stats.t.sf(np.abs(t),df=n-k)
    tss=float(((y-y.mean())**2).sum()); r2=1-sse/tss; adj=1-(1-r2)*(n-1)/(n-k)
    ll=-n/2*(np.log(2*np.pi)+1+np.log(sse/n)); aic=-2*ll+2*k; bic=-2*ll+np.log(n)*k
    return {'beta':beta,'se':se,'p':p,'resid':resid,'fitted':X@beta,'r2':r2,'adj_r2':adj,
            'rmse':np.sqrt(sse/n),'aic':aic,'bic':bic,'n':n}
"""))

c.append(nbf.v4.new_markdown_cell("""# Part A: Shiller valuation models

The dependent variable is the annualized real return over the following ten years. CAPE, total-return CAPE, and excess CAPE yield are measured at the forecast origin. I use only January 1881 through March 2014, as specified in the assignment. Because adjacent ten-year returns overlap heavily, I supplement the conventional fit measures with Newey-West standard errors using 120 monthly lags."""))
c.append(nbf.v4.new_code_cell("""raw=pd.read_excel(ROOT/'ie_data.xlsx',sheet_name='Data1').dropna().copy()
v=raw['date'].astype(float); years=np.floor(v).astype(int); months=np.rint((v-years)*100).astype(int)
raw['period']=pd.PeriodIndex.from_fields(year=years,month=months,freq='M')
data=raw.set_index('period').loc['1881-01':'2014-03',['return','cape','trcape','ecy']].copy()
print(f'Sample: {data.index.min()} to {data.index.max()} | {len(data):,} months')
display(data.describe().T.round(4))

fig,axs=plt.subplots(1,2,figsize=(12,4.3))
sns.heatmap(data.corr(),annot=True,fmt='.2f',cmap='RdBu_r',center=0,ax=axs[0],square=True)
axs[0].set_title('Correlation map')
axs[1].plot(data.index.to_timestamp(),100*data['return'],color='#17365D',lw=1.3)
axs[1].set(title='Annualized real return over the next 10 years',ylabel='Percent per year',xlabel='Forecast origin')
fig.tight_layout(); fig.savefig(WORK/'01_part_a_overview.png',dpi=180,bbox_inches='tight'); plt.show()"""))

c.append(nbf.v4.new_markdown_cell("""## A1. Full-sample OLS models

I compare the models using adjusted R-squared, residual RMSE, AIC, and coefficient significance. Model 4 is allowed to use both total-return CAPE and excess CAPE yield."""))
c.append(nbf.v4.new_code_cell("""specs={'Model 1: CAPE':['cape'],'Model 2: TRCAPE':['trcape'],'Model 3: ECY':['ecy'],'Model 4: TRCAPE + ECY':['trcape','ecy']}
full_rows=[]; coef_rows=[]
for name,cols in specs.items():
    X=np.column_stack([np.ones(len(data)),data[cols].to_numpy()]); fit=ols_fit(data['return'],X,hac_lags=120)
    full_rows.append([name,fit['n'],fit['r2'],fit['adj_r2'],fit['rmse'],fit['aic'],fit['bic']])
    for term,b,se,pv in zip(['Intercept']+cols,fit['beta'],fit['se'],fit['p']): coef_rows.append([name,term,b,se,pv])
full=pd.DataFrame(full_rows,columns=['Model','N','R2','Adjusted R2','RMSE','AIC','BIC']).set_index('Model')
coefs=pd.DataFrame(coef_rows,columns=['Model','Term','Coefficient','HAC SE','HAC p'])
display(full.round({'R2':4,'Adjusted R2':4,'RMSE':4,'AIC':1,'BIC':1}))
display(coefs.round({'Coefficient':5,'HAC SE':5,'HAC p':4}))
full.to_csv(WORK/'part_a_full_models.csv'); coefs.to_csv(WORK/'part_a_coefficients.csv',index=False)"""))

c.append(nbf.v4.new_markdown_cell("""## A2. Rolling-window validation

For every month from January 2000 through March 2014, I estimate each model using only the immediately preceding 1,428 months. I then predict that month’s ten-year-forward return. This preserves the assignment’s fixed rolling-window design and avoids using later observations in earlier estimates."""))
c.append(nbf.v4.new_code_cell("""window=1428; test=data.loc['2000-01':'2014-03']; pred_frames=[]; metric_rows=[]; path_rows=[]
for name,cols in specs.items():
    preds=[]
    for per in test.index:
        pos=data.index.get_loc(per); train=data.iloc[pos-window:pos]
        X=np.column_stack([np.ones(len(train)),train[cols].to_numpy()]); fit=ols_fit(train['return'],X)
        x=np.r_[1,data.loc[per,cols].to_numpy(float)]; preds.append(float(x@fit['beta']))
        path_rows.append([per,name,*list(fit['beta'])])
    pred=np.array(preds); err=test['return'].to_numpy()-pred
    pred_frames.append(pd.DataFrame({'period':test.index.astype(str),'actual':test['return'].to_numpy(),'prediction':pred,'model':name}))
    metric_rows.append([name,np.sqrt(np.mean(err**2)),np.mean(pred-test['return'].to_numpy()),np.mean(np.abs(err)),np.corrcoef(pred,test['return'])[0,1]])
preds=pd.concat(pred_frames,ignore_index=True)
rolling=pd.DataFrame(metric_rows,columns=['Model','Rolling RMSE','Bias','MAE','Prediction correlation']).sort_values('Rolling RMSE')
display(rolling.set_index('Model').round(4))
preds.to_csv(WORK/'part_a_rolling_predictions.csv',index=False); rolling.to_csv(WORK/'part_a_rolling_metrics.csv',index=False)

fig,axs=plt.subplots(2,1,figsize=(11,8),gridspec_kw={'height_ratios':[2,1]})
actual=test['return']*100; axs[0].plot(actual.index.to_timestamp(),actual,color='black',lw=2,label='Actual')
for color,(name,g) in zip(COLORS,preds.groupby('model',sort=False)):
    axs[0].plot(pd.PeriodIndex(g.period,freq='M').to_timestamp(),100*g.prediction,lw=1.4,color=color,label=name)
axs[0].set(title='Rolling one-month predictions of 10-year annualized real return',ylabel='Percent per year'); axs[0].legend(ncol=2,fontsize=8)
bars=axs[1].bar(rolling.Model,100*rolling['Rolling RMSE'],color=COLORS)
axs[1].bar_label(bars,fmt='%.2f',padding=3); axs[1].set(ylabel='RMSE (percentage points)',title='Rolling test RMSE'); axs[1].tick_params(axis='x',rotation=12)
fig.tight_layout(); fig.savefig(WORK/'02_part_a_rolling.png',dpi=180,bbox_inches='tight'); plt.show()"""))

c.append(nbf.v4.new_markdown_cell("""## A3. Rolling coefficients

The coefficient paths show whether the valuation-return relationship is stable. A model can fit the full historical sample well and still forecast poorly if its intercept or slopes change during the test period."""))
c.append(nbf.v4.new_code_cell("""# Rebuild a rectangular coefficient-path table for plotting.
paths=[]
for name,cols in specs.items():
    for per in test.index:
        pos=data.index.get_loc(per); train=data.iloc[pos-window:pos]
        fit=ols_fit(train['return'],np.column_stack([np.ones(len(train)),train[cols].to_numpy()]))
        for term,val in zip(['Intercept']+cols,fit['beta']): paths.append([per,name,term,val])
paths=pd.DataFrame(paths,columns=['period','model','term','coefficient'])
fig,axs=plt.subplots(2,2,figsize=(12,7),sharex=True); axs=axs.ravel()
for ax,(name,g) in zip(axs,paths.groupby('model',sort=False)):
    for term,z in g.groupby('term'): ax.plot(z.period.dt.to_timestamp(),z.coefficient,label=term,lw=1.5)
    ax.axhline(0,color='gray',lw=.7); ax.set_title(name); ax.legend(fontsize=8)
fig.suptitle('Rolling coefficient estimates using 1,428-month windows'); fig.tight_layout();
fig.savefig(WORK/'03_part_a_coefficients.png',dpi=180,bbox_inches='tight'); plt.show()"""))

c.append(nbf.v4.new_markdown_cell("""# Part B: Tesla GARCH models

I use daily log returns in percentage points from Tesla’s first available trading day through the latest available observation. The three assigned specifications use normal innovations: GARCH(1,1) without a mean, GARCH(1,1) with an ARMA(1,1) mean, and GARCH-in-mean with an ARMA(1,1) mean. I compare likelihood, AIC, BIC, persistence, and standardized-residual diagnostics."""))
c.append(nbf.v4.new_code_cell("""subprocess.run(['Rscript',str(ROOT/'run_garch.R')],check=True)
gm=pd.read_csv(WORK/'part_b_garch_metrics.csv'); gc=pd.read_csv(WORK/'part_b_garch_coefficients.csv')
gf=pd.read_csv(WORK/'part_b_garch_forecasts.csv'); gd=pd.read_csv(WORK/'part_b_garch_diagnostics.csv')
display(gm.set_index('model').round({'loglik':2,'AIC':4,'BIC':4,'persistence':4}))
display(gd.set_index('model').round(4))

prices=pd.read_csv(WORK/'raw/TSLA_daily.csv',parse_dates=['date']).set_index('date').adjusted
ret=100*np.log(prices).diff().dropna()
fig,axs=plt.subplots(2,1,figsize=(11,7))
axs[0].plot(ret,color='#2F75B5',lw=.55); axs[0].set(title='Tesla daily log returns',ylabel='Percent')
for name,g in gf.groupby('model',sort=False): axs[1].plot(g.horizon,g.conditional_variance,lw=1.7,label=name)
axs[1].set(title='Forecast conditional variance: next 100 trading days',xlabel='Forecast horizon',ylabel='Variance'); axs[1].legend(fontsize=8)
fig.tight_layout(); fig.savefig(WORK/'04_part_b_garch.png',dpi=180,bbox_inches='tight'); plt.show()

best='GARCH-M(1,1) + ARMA(1,1)'
best_fc=gf[gf.model==best][['horizon','mean_return','sigma','conditional_variance']].copy()
print(f'100-day conditional variance forecast from the AIC-selected assigned model: {best}')
display(best_fc.round(6))
best_fc.to_csv(WORK/'part_b_selected_100_day_variance.csv',index=False)"""))

c.append(nbf.v4.new_markdown_cell("""# Further Inspection

Daily equity returns commonly have heavier tails than a normal distribution. I therefore re-estimate the ARMA(1,1)-GARCH(1,1) model with Student-t innovations. I treat this as an extension rather than a replacement for the three assigned models. Lower AIC and BIC indicate whether the additional tail parameter is justified."""))
c.append(nbf.v4.new_code_cell("""extended=pd.read_csv(WORK/'part_b_garch_extended_metrics.csv').sort_values('AIC')
display(extended.set_index('model').round({'loglik':2,'AIC':4,'BIC':4,'persistence':4}))

fig,ax=plt.subplots(figsize=(10,4.5)); z=extended.sort_values('AIC',ascending=False)
bars=ax.barh(z.model,z.AIC,color=['#A5A5A5','#70AD47','#ED7D31','#2F75B5'])
ax.bar_label(bars,fmt='%.3f',padding=3); ax.set(title='Assigned models and heavy-tailed extension',xlabel='AIC per observation (lower is better)')
fig.tight_layout(); fig.savefig(WORK/'05_further_garch.png',dpi=180,bbox_inches='tight'); plt.show()

results={'part_a_best_full':full['Adjusted R2'].idxmax(),'part_a_best_rolling':rolling.iloc[0].Model,
         'part_a_best_rolling_rmse':float(rolling.iloc[0]['Rolling RMSE']),
         'part_b_aic_best':gm.loc[gm.AIC.idxmin(),'model'],'part_b_bic_best':gm.loc[gm.BIC.idxmin(),'model'],
         'part_b_student_t_aic':float(extended.iloc[0].AIC)}
(WORK/'results.json').write_text(json.dumps(results,indent=2)); results"""))

c.append(nbf.v4.new_markdown_cell("""# Conclusions

I distinguish full-sample explanation from rolling forecast accuracy. The full-sample winner is the model with the strongest adjusted fit, while the rolling winner is the model with the smallest test RMSE. For Tesla, AIC and BIC need not select the same assigned specification because BIC penalizes extra mean parameters more strongly. The Student-t extension tests whether modeling heavy tails produces a material improvement beyond the required normal-GARCH models."""))
nb['cells']=c
nbf.write(nb,SUB/'Assignment09.ipynb')
print(SUB/'Assignment09.ipynb')
