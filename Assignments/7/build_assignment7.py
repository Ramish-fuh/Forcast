from pathlib import Path
import nbformat as nbf

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "Sub" / "Assignment07.ipynb"

nb = nbf.v4.new_notebook()
nb["metadata"] = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python", "version": "3.12"},
}

cells = []
cells.append(nbf.v4.new_markdown_cell("""# Assignment 7: Dynamic Factor Model and ARIMA

I compare two four-quarter forecasts of real GDP: an individual ARIMA model and a dynamic factor model based on five principal components. I use data through 2023Q2 for estimation and reserve 2023Q3-2024Q2 for testing.

The macroeconomic workbook contains July and August 2023, but those two months do not form a complete quarter. I therefore end the macroeconomic training sample in June 2023."""))

cells.append(nbf.v4.new_code_cell("""from pathlib import Path
import json, warnings, itertools, subprocess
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
from statsmodels.tsa.arima.model import ARIMA
from statsmodels.stats.diagnostic import acorr_ljungbox

warnings.filterwarnings('ignore')
sns.set_theme(style='whitegrid', context='notebook')
ROOT = Path.cwd().resolve().parent if Path.cwd().name == 'Sub' else Path.cwd().resolve()
DATA = ROOT / 'Data and Script 7' / 'W09c_macro.xlsx'
GDP_CACHE = ROOT / 'work' / 'GDPC1.csv'
WORK = ROOT / 'work'
WORK.mkdir(exist_ok=True)
print('Assignment folder:', ROOT)
print('Macro data:', DATA.name, '| GDP cache:', GDP_CACHE.name)"""))

cells.append(nbf.v4.new_markdown_cell("""## 1. Data preparation

I use the 110 monthly indicators in the `data` worksheet. I end the monthly sample in June 2023, standardize each indicator, and estimate principal components from that training sample. I convert the monthly factor scores to quarterly means so they align with real GDP."""))

cells.append(nbf.v4.new_code_cell("""macro = pd.read_excel(DATA, sheet_name='data')
macro['time'] = pd.to_datetime(macro['time'])
macro = macro.set_index('time').sort_index()
macro_train = macro.loc['1990-01-01':'2023-06-30'].copy()

gdp = pd.read_csv(GDP_CACHE, parse_dates=['observation_date']).rename(columns={'observation_date':'date'})
gdp['quarter'] = gdp['date'].dt.to_period('Q')
gdp = gdp.set_index('quarter')['GDPC1'].astype(float)
gdp_train = gdp.loc['1990Q1':'2023Q2']
gdp_test = gdp.loc['2023Q3':'2024Q2']

print(f'Monthly macro sample: {macro_train.index.min().date()} to {macro_train.index.max().date()}')
print(f'Months: {len(macro_train):,} | indicators: {macro_train.shape[1]} | missing values: {int(macro_train.isna().sum().sum())}')
print(f'GDP train: {gdp_train.index[0]} to {gdp_train.index[-1]} ({len(gdp_train)} quarters)')
print(f'GDP test: {gdp_test.index[0]} to {gdp_test.index[-1]} ({len(gdp_test)} quarters)')
display(gdp_test.rename('Actual GDPC1').to_frame())"""))

cells.append(nbf.v4.new_markdown_cell("""## 2. Five principal components

I standardize the indicators because their units and scales differ. The explained-variance plot shows how much information each component retains. The five factor series summarize the common movements that enter my GDP model."""))

cells.append(nbf.v4.new_code_cell("""scaler5 = StandardScaler().fit(macro_train)
z5 = scaler5.transform(macro_train)
pca_all = PCA(n_components=10).fit(z5)
pca5 = PCA(n_components=5).fit(z5)
pc_month = pd.DataFrame(pca5.transform(z5), index=macro_train.index, columns=[f'PC{i}' for i in range(1,6)])
pc_q = pc_month.resample('QE').mean()
pc_q.index = pc_q.index.to_period('Q')
assert pc_q.index.equals(gdp_train.index)

ev = pd.DataFrame({'PC':np.arange(1,11),'Explained variance':pca_all.explained_variance_ratio_})
ev['Cumulative variance'] = ev['Explained variance'].cumsum()
display(ev.head(10).style.format({'Explained variance':'{:.2%}','Cumulative variance':'{:.2%}'}))

fig, ax = plt.subplots(figsize=(9,5))
ax.bar(ev.PC, ev['Explained variance'], color='#5B8DB8', label='Individual')
ax.plot(ev.PC, ev['Cumulative variance'], color='#B84A4A', marker='o', label='Cumulative')
ax.axvline(5.5, color='gray', ls='--', lw=1)
ax.set(xticks=ev.PC, xlabel='Principal component', ylabel='Share of variance', title='Variance explained by the first 10 principal components')
ax.yaxis.set_major_formatter(lambda x, pos: f'{x:.0%}')
ax.legend(); fig.tight_layout(); fig.savefig(WORK/'01_explained_variance.png', dpi=180, bbox_inches='tight'); plt.show()

fig, axes = plt.subplots(5,1,figsize=(11,10),sharex=True)
for ax, col in zip(axes, pc_q.columns):
    ax.plot(pc_q.index.to_timestamp(), pc_q[col], color='#244A73', lw=1.2); ax.axhline(0,color='black',lw=.5); ax.set_ylabel(col)
axes[-1].set_xlabel('Quarter'); fig.suptitle('Quarterly principal-component scores',fontweight='bold')
fig.tight_layout(); fig.savefig(WORK/'02_pc_series.png', dpi=180, bbox_inches='tight'); plt.show()"""))

cells.append(nbf.v4.new_markdown_cell("""## 3. ARIMA forecast

I run `forecast::auto.arima` from my Python notebook and use only the GDP training sample for model selection. The test observations do not influence the selected order or coefficients."""))

cells.append(nbf.v4.new_code_cell("""r_code = f'''library(forecast)
d <- read.csv("{GDP_CACHE.as_posix()}")
y <- ts(d$GDPC1[d$observation_date <= "2023-04-01"], start=c(1990,1), frequency=4)
fit <- auto.arima(y)
ord <- arimaorder(fit)
fc <- forecast(fit, h=4)$mean
cat("ORDER=", paste(ord, collapse=","), "\\n", sep="")
cat("AIC=", AIC(fit), "\\n", sep="")
cat("FORECAST=", paste(as.numeric(fc), collapse=","), "\\n", sep="")
cat("MODEL=", paste(capture.output(fit)[1], collapse=" "), "\\n", sep="")'''
run = subprocess.run(['Rscript','-e',r_code], text=True, capture_output=True, check=True)
parsed = dict(line.split('=',1) for line in run.stdout.splitlines() if '=' in line)
arima_order = tuple(int(x) for x in parsed['ORDER'].split(','))
arima_aic = float(parsed['AIC'])
arima_fc = pd.Series([float(x) for x in parsed['FORECAST'].split(',')], index=gdp_test.index, name='ARIMA')
print(parsed['MODEL'])
print('Selected order:', arima_order, '| AIC:', round(arima_aic,2))
display(arima_fc.to_frame().style.format('{:,.1f}'))"""))

cells.append(nbf.v4.new_markdown_cell("""## 4. Dynamic factor forecast

I regress real GDP on the five quarterly factor scores. I then model the five factors jointly with a four-lag VAR containing a constant and trend. The VAR produces four future factor observations, which I pass through the GDP regression to obtain the dynamic factor forecast."""))

cells.append(nbf.v4.new_code_cell("""X = sm.add_constant(pc_q, has_constant='add')
dfm_reg = sm.OLS(gdp_train.to_numpy(), X.to_numpy()).fit()
dfm_fitted = pd.Series(dfm_reg.fittedvalues, index=gdp_train.index, name='DFM fitted')

var5 = VAR(pc_q).fit(4, trend='ct')
pc_fc_values = var5.forecast(pc_q.values[-4:], steps=4)
pc_fc = pd.DataFrame(pc_fc_values, index=gdp_test.index, columns=pc_q.columns)
dfm_fc = pd.Series(dfm_reg.predict(sm.add_constant(pc_fc, has_constant='add').to_numpy()), index=gdp_test.index, name='DFM (5 PCs, VAR(4))')

coef = pd.DataFrame({'Term':['Intercept']+list(pc_q.columns),'Coefficient':dfm_reg.params})
print(f'In-sample R-squared: {dfm_reg.rsquared:.4f} | Adjusted R-squared: {dfm_reg.rsquared_adj:.4f}')
print('VAR stable:', var5.is_stable(verbose=False))
display(coef.style.format({'Coefficient':'{:,.3f}'}))

fig, ax = plt.subplots(figsize=(11,5.5))
ax.plot(gdp_train.index.to_timestamp(), gdp_train, color='black', lw=1.5, label='Actual GDP')
ax.plot(dfm_fitted.index.to_timestamp(), dfm_fitted, color='#3A8D8A', lw=1.2, label='Five-factor fitted GDP')
ax.set(title='In-sample GDP and five-factor fitted values', xlabel='Quarter', ylabel='Billions of chained 2017 dollars')
ax.legend(); fig.tight_layout(); fig.savefig(WORK/'03_insample_fit.png',dpi=180,bbox_inches='tight'); plt.show()"""))

cells.append(nbf.v4.new_markdown_cell("""## 5. Test-period comparison

I calculate RMSE over the same four quarters for both models. A lower RMSE indicates that the forecasts are closer to the observed GDP levels on this test period."""))

cells.append(nbf.v4.new_code_cell("""forecast_table = pd.concat([gdp_test.rename('Actual'), arima_fc, dfm_fc], axis=1)
rmse_arima = mean_squared_error(gdp_test, arima_fc)**0.5
rmse_dfm = mean_squared_error(gdp_test, dfm_fc)**0.5
metrics = pd.DataFrame({'Model':['ARIMA', 'DFM: 5 PCs and VAR(4)'], 'RMSE':[rmse_arima,rmse_dfm]}).sort_values('RMSE')
winner = metrics.iloc[0]['Model']
display(forecast_table.style.format('{:,.1f}'))
display(metrics.style.format({'RMSE':'{:,.2f}'}))
print(f'Lower test RMSE: {winner}')

fig, ax = plt.subplots(figsize=(10,5.5))
hist = gdp.loc['2018Q1':'2023Q2']
ax.plot(hist.index.to_timestamp(), hist, color='black', lw=1.6, label='Training history')
ax.plot(gdp_test.index.to_timestamp(), gdp_test, '-o', color='#1D3557', lw=2.3, label='Actual')
ax.plot(arima_fc.index.to_timestamp(), arima_fc, '--o', color='#D97732', lw=2, label='ARIMA')
ax.plot(dfm_fc.index.to_timestamp(), dfm_fc, '--o', color='#2A9D8F', lw=2, label='DFM')
ax.axvline(pd.Period('2023Q2').end_time, color='gray', ls='--')
ax.set(title='Real GDP forecasts: 2023Q3-2024Q2', xlabel='Quarter', ylabel='Billions of chained 2017 dollars')
ax.legend(); fig.tight_layout(); fig.savefig(WORK/'04_forecast_comparison.png',dpi=180,bbox_inches='tight'); plt.show()

fig, ax = plt.subplots(figsize=(7,4.5))
bars=ax.bar(metrics.Model, metrics.RMSE, color=['#2A9D8F','#D97732'])
ax.bar_label(bars, fmt='{:,.1f}', padding=3); ax.set(title='Four-quarter test RMSE', ylabel='RMSE')
ax.tick_params(axis='x',rotation=10); fig.tight_layout(); fig.savefig(WORK/'05_rmse.png',dpi=180,bbox_inches='tight'); plt.show()"""))

cells.append(nbf.v4.new_markdown_cell("""### Interpretation

I compare the models on a common four-quarter horizon. ARIMA uses only GDP's own history. The dynamic factor model uses common movements across 110 macroeconomic indicators, so it can improve the forecast when those indicators contain information about GDP that its own past does not capture. The RMSE difference applies to this short test period and does not establish a permanent ranking."""))

cells.append(nbf.v4.new_markdown_cell("""# Further Inspection

I examine principal-component counts from two through ten and VAR lags from one through eight. I select the setting using an earlier validation period, 2021Q3-2023Q2, rather than using the final four test observations. I then refit the selected setting through 2023Q2 and evaluate it once on 2023Q3-2024Q2."""))

cells.append(nbf.v4.new_code_cell("""val_start = pd.Period('2021Q3')
preval_end = pd.Period('2021Q2')
macro_preval = macro.loc[:preval_end.end_time].copy()
macro_val = macro.loc[val_start.start_time:'2023-06-30'].copy()
gdp_preval = gdp.loc[:preval_end]
gdp_val = gdp.loc[val_start:'2023Q2']

rows=[]
for k in range(2,11):
    sc=StandardScaler().fit(macro_preval)
    pc=PCA(n_components=k).fit(sc.transform(macro_preval))
    pre_m=pd.DataFrame(pc.transform(sc.transform(macro_preval)),index=macro_preval.index,columns=[f'PC{i}' for i in range(1,k+1)])
    val_m=pd.DataFrame(pc.transform(sc.transform(macro_val)),index=macro_val.index,columns=pre_m.columns)
    pre_q=pre_m.resample('QE').mean(); pre_q.index=pre_q.index.to_period('Q')
    val_q=val_m.resample('QE').mean(); val_q.index=val_q.index.to_period('Q')
    reg=sm.OLS(gdp_preval.to_numpy(),sm.add_constant(pre_q,has_constant='add').to_numpy()).fit()
    for lag in range(1,9):
        try:
            vf=VAR(pre_q).fit(lag,trend='ct')
            f=pd.DataFrame(vf.forecast(pre_q.values[-lag:],steps=len(gdp_val)),index=gdp_val.index,columns=pre_q.columns)
            pred=reg.predict(sm.add_constant(f,has_constant='add').to_numpy())
            rows.append((k,lag,mean_squared_error(gdp_val,pred)**0.5,vf.is_stable(verbose=False)))
        except Exception:
            pass
validation=pd.DataFrame(rows,columns=['PCs','VAR lag','Validation RMSE','Stable'])
best=validation.sort_values('Validation RMSE').iloc[0]
print('Validation-selected PCs:',int(best.PCs),'| VAR lag:',int(best['VAR lag']),'| validation RMSE:',round(best['Validation RMSE'],2),'| stable:',bool(best.Stable))
display(validation.sort_values('Validation RMSE').head(12).style.format({'Validation RMSE':'{:,.2f}'}))

pivot=validation.pivot(index='PCs',columns='VAR lag',values='Validation RMSE')
fig,ax=plt.subplots(figsize=(9,6)); sns.heatmap(pivot,annot=True,fmt='.0f',cmap='YlGnBu_r',ax=ax)
ax.set_title('Validation RMSE by factor count and VAR lag'); fig.tight_layout(); fig.savefig(WORK/'06_validation_heatmap.png',dpi=180,bbox_inches='tight'); plt.show()"""))

cells.append(nbf.v4.new_code_cell("""best_k, best_lag = int(best.PCs), int(best['VAR lag'])
sc=StandardScaler().fit(macro_train); pc=PCA(n_components=best_k).fit(sc.transform(macro_train))
bm=pd.DataFrame(pc.transform(sc.transform(macro_train)),index=macro_train.index,columns=[f'PC{i}' for i in range(1,best_k+1)])
bq=bm.resample('QE').mean(); bq.index=bq.index.to_period('Q')
breg=sm.OLS(gdp_train.to_numpy(),sm.add_constant(bq,has_constant='add').to_numpy()).fit()
bvar=VAR(bq).fit(best_lag,trend='ct')
bpc=pd.DataFrame(bvar.forecast(bq.values[-best_lag:],steps=4),index=gdp_test.index,columns=bq.columns)
bfc=pd.Series(breg.predict(sm.add_constant(bpc,has_constant='add').to_numpy()),index=gdp_test.index,name=f'Validation DFM ({best_k} PCs, lag {best_lag})')
best_rmse=mean_squared_error(gdp_test,bfc)**0.5
comparison=pd.DataFrame({'Model':['ARIMA','DFM: 5 PCs and VAR(4)',f'Validation DFM: {best_k} PCs and VAR({best_lag})'],
                         'Test RMSE':[rmse_arima,rmse_dfm,best_rmse]}).sort_values('Test RMSE')
display(comparison.style.format({'Test RMSE':'{:,.2f}'}))
print('Validation-selected VAR stable:',bvar.is_stable(verbose=False))

resid=pd.Series(dfm_reg.resid,index=gdp_train.index)
lb=acorr_ljungbox(resid,lags=[4,8],return_df=True)
print('Five-factor regression residual Ljung-Box test:')
display(lb.style.format('{:.4f}'))

fig,ax=plt.subplots(figsize=(10,5.5))
ax.plot(gdp_test.index.to_timestamp(),gdp_test,'-o',color='#1D3557',lw=2.5,label='Actual')
ax.plot(arima_fc.index.to_timestamp(),arima_fc,'--o',color='#D97732',label='ARIMA')
ax.plot(dfm_fc.index.to_timestamp(),dfm_fc,'--o',color='#2A9D8F',label='DFM: 5 PCs, VAR(4)')
ax.plot(bfc.index.to_timestamp(),bfc,'--o',color='#6A4C93',label=f'Validation DFM: {best_k} PCs, VAR({best_lag})')
ax.set(title='Required models and validation-selected DFM',xlabel='Quarter',ylabel='Billions of chained 2017 dollars')
ax.legend(); fig.tight_layout(); fig.savefig(WORK/'07_further_inspection.png',dpi=180,bbox_inches='tight'); plt.show()"""))

cells.append(nbf.v4.new_markdown_cell("""## Conclusion

I use the required ARIMA and five-factor DFM results as my main comparison. My validation experiment shows whether a different factor count and VAR lag improve the final test RMSE without selecting directly on the test period. I interpret all rankings cautiously because the test sample contains only four quarters and FRED data can be revised."""))

cells.append(nbf.v4.new_code_cell("""results={
 'sample':{'macro_start':str(macro_train.index.min().date()),'macro_end':str(macro_train.index.max().date()),'monthly_rows':len(macro_train),'indicators':macro_train.shape[1],
           'gdp_train_start':str(gdp_train.index[0]),'gdp_train_end':str(gdp_train.index[-1]),'test_start':str(gdp_test.index[0]),'test_end':str(gdp_test.index[-1])},
 'pca':{'five_pc_cumulative_variance':float(pca_all.explained_variance_ratio_[:5].sum())},
 'arima':{'order':list(arima_order),'aic':float(arima_aic),'rmse':float(rmse_arima)},
 'dfm_required':{'pcs':5,'var_lag':4,'rmse':float(rmse_dfm),'regression_r2':float(dfm_reg.rsquared),'var_stable':bool(var5.is_stable(verbose=False))},
 'validation_selected':{'pcs':best_k,'var_lag':best_lag,'validation_rmse':float(best['Validation RMSE']),'test_rmse':float(best_rmse),'var_stable':bool(bvar.is_stable(verbose=False))},
 'winner_required':str(winner),
 'forecast_table':forecast_table.reset_index().astype({'quarter':str}).to_dict('records'),
 'comparison':comparison.to_dict('records')
}
(WORK/'results.json').write_text(json.dumps(results,indent=2))
forecast_table.to_csv(WORK/'required_forecasts.csv')
validation.to_csv(WORK/'validation_grid.csv',index=False)
print(json.dumps(results,indent=2))"""))

nb["cells"] = cells
OUT.parent.mkdir(parents=True, exist_ok=True)
nbf.write(nb, OUT)
print(OUT)
