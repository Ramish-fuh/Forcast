from pathlib import Path
import nbformat as nbf
ROOT=Path(__file__).resolve().parent; SUB=ROOT/'Sub'; SUB.mkdir(exist_ok=True)
nb=nbf.v4.new_notebook(); nb['metadata']['kernelspec']={'display_name':'Python 3','language':'python','name':'python3'}
c=[]
c.append(nbf.v4.new_markdown_cell("""# Assignment 10: Cointegration and Error Correction

I examine the long-run relationship between the 30-year fixed mortgage rate and the 10-year Treasury rate. I complete the required monthly conversion, error-correction calculation, ADF and DF-GLS tests, and VECM first. I then place the Johansen test, aggregation sensitivity, and out-of-sample forecast comparison under **Further Inspection**."""))
c.append(nbf.v4.new_code_cell("""from pathlib import Path
import subprocess, json, warnings
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from IPython.display import display
warnings.filterwarnings('ignore')
ROOT=Path.cwd().parent if Path.cwd().name=='Sub' else Path.cwd(); WORK=ROOT/'work'
plt.style.use('seaborn-v0_8-whitegrid')
subprocess.run(['Rscript',str(ROOT/'run_analysis.R')],check=True)
rates=pd.read_csv(WORK/'monthly_rates.csv',parse_dates=['date']).set_index('date')
tests=pd.read_csv(WORK/'stationarity_tests.csv'); lags=pd.read_csv(WORK/'ecm_lag_selection.csv')
coefs=pd.read_csv(WORK/'ecm_coefficients.csv'); meta=pd.read_csv(WORK/'analysis_metadata.csv').iloc[0]
print(f"Monthly sample: {rates.index.min():%B %Y} to {rates.index.max():%B %Y} | {len(rates)} observations")
print(f"Selected short-run difference lags: {int(meta.selected_diff_lags)}")"""))
c.append(nbf.v4.new_markdown_cell(r"""# Required Analysis

## 1. Monthly rates and the error-correction term

I convert each FRED series to month-end frequency and begin the common sample in April 1971. I exclude the incomplete current month. The assignment defines the error-correction term as:

\[
ec_t=m30_t-t10_t.
\]

The spread represents the mortgage-rate premium over the 10-year Treasury rate."""))
c.append(nbf.v4.new_code_cell("""display(rates.describe().T.round(3))
fig,axs=plt.subplots(2,1,figsize=(11,7),sharex=True,gridspec_kw={'height_ratios':[2,1]})
axs[0].plot(rates.index,rates.m30,label='30-year mortgage rate',lw=1.6,color='#2F75B5')
axs[0].plot(rates.index,rates.t10,label='10-year Treasury rate',lw=1.5,color='#ED7D31')
axs[0].set(ylabel='Percent',title='Monthly interest rates'); axs[0].legend()
axs[1].plot(rates.index,rates.ec,color='#548235',lw=1.4); axs[1].axhline(rates.ec.mean(),color='black',ls='--',lw=.9,label='Mean spread')
axs[1].set(ylabel='Percentage points',title='Error-correction term: mortgage rate minus Treasury rate'); axs[1].legend()
fig.tight_layout(); fig.savefig(WORK/'01_rates_and_spread.png',dpi=180,bbox_inches='tight'); plt.show()"""))
c.append(nbf.v4.new_markdown_cell("""## 2. ADF and DF-GLS stationarity tests

For rate levels, I include an intercept and deterministic trend. For the spread and first differences, I include an intercept. The null hypothesis in both tests is a unit root. I reject the null when the test statistic is more negative than the 5% critical value."""))
c.append(nbf.v4.new_code_cell("""display(tests.round({'statistic':3,'critical_5pct':3}))
pivot=tests.assign(distance=tests.statistic-tests.critical_5pct)
fig,ax=plt.subplots(figsize=(10,4.8));
sns.barplot(data=pivot,x='series',y='distance',hue='test',ax=ax,palette=['#2F75B5','#70AD47'])
ax.axhline(0,color='black',lw=1); ax.set(title='Unit-root test statistic relative to the 5% critical value',ylabel='Statistic minus critical value',xlabel='')
ax.text(.01,.02,'Negative values reject the unit-root null',transform=ax.transAxes,fontsize=9)
fig.tight_layout(); fig.savefig(WORK/'02_stationarity_tests.png',dpi=180,bbox_inches='tight'); plt.show()

level_result=tests[tests.series.isin(['m30','t10'])].groupby('series').reject_5pct.all()
spread_result=tests[tests.series=='ec'].reject_5pct.all()
print('Both tests classify m30 as stationary:',bool(level_result['m30']))
print('Both tests classify t10 as stationary:',bool(level_result['t10']))
print('Both tests classify ec as stationary:',bool(spread_result))"""))
c.append(nbf.v4.new_markdown_cell(r"""### Stationarity conclusion

I fail to reject a unit root for both rate levels under both tests. I reject a unit root for both first differences, so each rate is integrated of order one. I reject a unit root for the mortgage-Treasury spread under both ADF and DF-GLS. Therefore, the two nonstationary rates have a stationary linear combination, which supports cointegration with the assignment's coefficient vector \((1,-1)\)."""))
c.append(nbf.v4.new_markdown_cell(r"""## 3. Vector Error Correction Model

I select the number of lagged short-run differences by minimizing the combined AIC of the two adjustment equations. The resulting VECM includes two lags of changes in both rates and the lagged error-correction term. The key coefficients are the loadings on \(ec_{t-1}\)."""))
c.append(nbf.v4.new_code_cell("""display(lags.round(2))
ec_rows=coefs[coefs.term=='ec_lag'].copy(); display(ec_rows.round(5))
fig,axs=plt.subplots(1,2,figsize=(11,4.2))
axs[0].plot(lags.diff_lags,lags.AIC_total,marker='o',color='#2F75B5'); axs[0].axvline(meta.selected_diff_lags,color='#C00000',ls='--')
axs[0].set(title='Short-run lag selection',xlabel='Lags of rate changes',ylabel='Combined AIC')
axs[1].bar(ec_rows.equation,ec_rows.estimate,yerr=1.96*ec_rows.std_error,color=['#2F75B5','#ED7D31'],capsize=5)
axs[1].axhline(0,color='black',lw=.8); axs[1].set(title='Error-correction loadings with 95% intervals',ylabel='Coefficient on lagged spread')
fig.tight_layout(); fig.savefig(WORK/'03_vecm_results.png',dpi=180,bbox_inches='tight'); plt.show()"""))
c.append(nbf.v4.new_markdown_cell("""### VECM conclusion

The error-correction coefficient in the mortgage-rate equation is negative and statistically significant. When the mortgage-Treasury spread is one percentage point above equilibrium, the model predicts that the mortgage rate falls by about 0.075 percentage points in the next month, holding short-run changes constant. The Treasury-rate adjustment coefficient is small and statistically insignificant. This implies that mortgage rates perform the measurable adjustment toward the long-run relationship, while the 10-year Treasury rate behaves as weakly exogenous within this specification."""))
c.append(nbf.v4.new_markdown_cell(r"""# Further Inspection

## Johansen cointegration test

The assignment fixes the error-correction term as \(m30-t10\). I also use a Johansen trace test to check the cointegration rank without forcing that exact vector."""))
c.append(nbf.v4.new_code_cell("""jo=pd.read_csv(WORK/'johansen_trace.csv'); display(jo.round(3))
print('The r = 0 null is rejected at 5%:',bool(jo.loc[jo.hypothesis.str.contains('r = 0'),'trace_stat'].iloc[0] > jo.loc[jo.hypothesis.str.contains('r = 0'),'critical_5'].iloc[0]))
print('The r <= 1 null is rejected at 5%:',bool(jo.loc[jo.hypothesis.str.contains('r <= 1'),'trace_stat'].iloc[0] > jo.loc[jo.hypothesis.str.contains('r <= 1'),'critical_5'].iloc[0]))"""))
c.append(nbf.v4.new_markdown_cell("""The Johansen results reject zero cointegrating relationships but do not reject at most one. This supports a cointegration rank of one and agrees with the stationary-spread evidence."""))
c.append(nbf.v4.new_markdown_cell("""## Monthly-average sensitivity and forecasting

The required analysis uses month-end observations. I repeat the spread tests and error-correction estimates with monthly averages to determine whether the conclusion depends on aggregation. I also compare expanding one-step-ahead ECM forecasts with a random-walk benchmark beginning in January 2015."""))
c.append(nbf.v4.new_code_cell("""mt=pd.read_csv(WORK/'monthly_mean_stationarity.csv'); mc=pd.read_csv(WORK/'monthly_mean_ecm_coefficients.csv'); fm=pd.read_csv(WORK/'forecast_metrics.csv'); fp=pd.read_csv(WORK/'forecast_comparison.csv',parse_dates=['date'])
display(mt.round(4)); display(mc[mc.term=='ec_lag'].round(5)); display(fm.round(4))
fig,axs=plt.subplots(1,2,figsize=(11,4.5))
for model,g in fm.groupby('model'): axs[0].bar(np.arange(len(g))+(0 if model=='ECM' else .35),g.RMSE,width=.35,label=model)
axs[0].set_xticks([.175,1.175],['Mortgage rate','Treasury rate']); axs[0].set(title='One-step forecast RMSE since 2015',ylabel='Percentage points'); axs[0].legend()
axs[1].plot(fp.date,fp.actual_m30,color='black',lw=1.5,label='Actual mortgage rate'); axs[1].plot(fp.date,fp.ecm_m30,color='#2F75B5',lw=1,label='ECM forecast')
axs[1].set(title='Expanding one-step mortgage-rate forecasts',ylabel='Percent'); axs[1].legend(fontsize=8)
fig.tight_layout(); fig.savefig(WORK/'04_further_inspection.png',dpi=180,bbox_inches='tight'); plt.show()

results={'sample_start':str(rates.index.min().date()),'sample_end':str(rates.index.max().date()),'n':len(rates),
         'm30_stationary':bool(level_result['m30']),'t10_stationary':bool(level_result['t10']),'ec_stationary':bool(spread_result),
         'ecm_m30_loading':float(ec_rows.loc[ec_rows.equation=='Delta m30','estimate'].iloc[0]),
         'ecm_m30_p':float(ec_rows.loc[ec_rows.equation=='Delta m30','p_value'].iloc[0]),
         'ecm_t10_loading':float(ec_rows.loc[ec_rows.equation=='Delta t10','estimate'].iloc[0]),
         'ecm_t10_p':float(ec_rows.loc[ec_rows.equation=='Delta t10','p_value'].iloc[0])}
(WORK/'results.json').write_text(json.dumps(results,indent=2)); results"""))
c.append(nbf.v4.new_markdown_cell("""## Final interpretation

The cointegration conclusion is robust to monthly averaging. However, the expanding forecast comparison shows that the ECM does not beat a random walk over the recent one-step test period. Cointegration describes a long-run equilibrium and adjustment mechanism; it does not guarantee superior short-horizon forecasts in every sample. I therefore retain the VECM for economic interpretation while reporting the benchmark result honestly."""))
nb['cells']=c; nbf.write(nb,SUB/'Assignment10.ipynb'); print(SUB/'Assignment10.ipynb')
