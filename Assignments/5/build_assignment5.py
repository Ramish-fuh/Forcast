from pathlib import Path
import nbformat as nbf

ROOT = Path(__file__).resolve().parent
SUB = ROOT / "Sub"
WORK = ROOT / "work"
SUB.mkdir(exist_ok=True)
WORK.mkdir(exist_ok=True)

nb = nbf.v4.new_notebook()
nb["metadata"] = {
    "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
    "language_info": {"name": "python", "version": "3.12"},
}

cells = []
cells.append(nbf.v4.new_markdown_cell("""# Assignment 5: Predicting Sales and Marketing-Channel Effectiveness

This notebook follows the assignment in two stages.

1. **Required analysis:** reproduce the five suggested dynamic models using the stated daily training and test periods. All test predictions use the actual test-period marketing plans (`sb`, `snb`, and `tv`) as instructed.
2. **Further Inspection:** add stricter fixed-origin forecasts, regularization, advertising carryover, nonlinear response, and a benchmark.

The required results are presented first. Exploratory models do not replace the assignment models."""))

cells.append(nbf.v4.new_code_cell("""from pathlib import Path
import json, warnings, itertools
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import statsmodels.api as sm
import statsmodels.formula.api as smf
from statsmodels.tsa.statespace.sarimax import SARIMAX
from statsmodels.graphics.tsaplots import plot_acf
from sklearn.metrics import mean_squared_error, mean_absolute_error
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.linear_model import Ridge
from sklearn.model_selection import TimeSeriesSplit, GridSearchCV

warnings.filterwarnings('ignore')
sns.set_theme(style='whitegrid', context='notebook')
pd.set_option('display.max_columns', 30)
pd.set_option('display.float_format', lambda x: f'{x:,.4f}')

WORK = Path('../work')
WORK.mkdir(exist_ok=True)
DATA_CANDIDATES = [Path('../TVlift.xlsx'), Path('TVlift.xlsx'), Path('../data/TVlift.xlsx')]
DATA_PATH = next((p for p in DATA_CANDIDATES if p.exists()), None)
if DATA_PATH is None:
    raise FileNotFoundError('Place TVlift.xlsx beside the notebook or one folder above it.')

TRAIN_END = pd.Timestamp('2017-02-28')
TEST_START = pd.Timestamp('2017-03-01')
TEST_END = pd.Timestamp('2017-03-19')
CHANNELS = ['sb', 'snb', 'tv']
CHANNEL_LABELS = {'sb':'Branded paid search', 'snb':'Non-branded paid search', 'tv':'TV advertising'}
print('Data file:', DATA_PATH.resolve())"""))

cells.append(nbf.v4.new_markdown_cell("""## 1. Data understanding and preparation

The workbook contains daily spending for branded paid search, non-branded paid search, and TV, plus daily product sales. Day of week is derived from the date. The assignment's boundaries are used exactly; no random split is appropriate for a time series."""))

cells.append(nbf.v4.new_code_cell("""data = pd.read_excel(DATA_PATH, sheet_name='data')
data['date'] = pd.to_datetime(data['date'])
data = data.sort_values('date').reset_index(drop=True)
data['dow'] = data['date'].dt.day_name()
data['sales_lag1'] = data['sales'].shift(1)

train = data[data['date'] <= TRAIN_END].copy()
test = data[(data['date'] >= TEST_START) & (data['date'] <= TEST_END)].copy()

checks = pd.Series({
    'Rows, full sample': len(data),
    'Rows, train': len(train),
    'Rows, test': len(test),
    'Missing values': int(data[['date','sb','snb','tv','sales']].isna().sum().sum()),
    'Duplicate rows': int(data.duplicated().sum()),
    'Consecutive daily dates': bool((data['date'].diff().dropna() == pd.Timedelta(days=1)).all()),
    'Train starts': train['date'].min().date(),
    'Train ends': train['date'].max().date(),
    'Test starts': test['date'].min().date(),
    'Test ends': test['date'].max().date(),
})
display(checks.to_frame('Value'))
display(data.head())
display(data.tail())"""))

cells.append(nbf.v4.new_code_cell("""fig, axes = plt.subplots(4, 1, figsize=(12, 10), sharex=True)
for ax, col in zip(axes, ['sales','sb','snb','tv']):
    ax.plot(data['date'], data[col], color='#183B66', linewidth=1.2)
    ax.axvspan(TEST_START, TEST_END, color='#F4A261', alpha=.25, label='Test period')
    ax.set_ylabel('Sales' if col == 'sales' else CHANNEL_LABELS[col])
axes[0].legend(loc='upper left')
axes[-1].set_xlabel('Date')
fig.suptitle('Daily sales and marketing spending', fontsize=15, fontweight='bold')
fig.tight_layout()
fig.savefig(WORK/'01_series_overview.png', dpi=180, bbox_inches='tight')
plt.show()

fig, ax = plt.subplots(figsize=(6.6, 5.3))
sns.heatmap(train[['sales','sb','snb','tv']].corr(), annot=True, fmt='.2f', cmap='vlag', center=0, ax=ax)
ax.set_title('Training-period correlations\\n(descriptive, not causal evidence)', fontweight='bold')
fig.tight_layout()
fig.savefig(WORK/'02_correlation_heatmap.png', dpi=180, bbox_inches='tight')
plt.show()"""))

cells.append(nbf.v4.new_markdown_cell("""## 2. Required models

The five models below mirror the instructor's examples.

- **Model 1:** contemporaneous marketing spending.
- **Model 2:** Model 1 plus day-of-week seasonality.
- **Model 3:** Model 1 plus one lag of sales.
- **Model 4:** marketing, one sales lag, and day-of-week seasonality.
- **Model 5:** ARIMAX, with ARMA order selected from `p,q = 0,...,3` by training AIC and the three marketing series as external regressors.

Models 3 and 4 use the preceding observed sales value for the assignment-style rolling one-day-ahead test prediction. This is valid when the model is updated each day. A stricter forecast made entirely from February 28 is included later under **Further Inspection**."""))

cells.append(nbf.v4.new_code_cell("""fit1 = smf.ols('sales ~ sb + snb + tv', data=train).fit()
fit2 = smf.ols('sales ~ sb + snb + tv + C(dow)', data=train).fit()
fit3 = smf.ols('sales ~ sales_lag1 + sb + snb + tv', data=train.dropna()).fit()
fit4 = smf.ols('sales ~ sales_lag1 + sb + snb + tv + C(dow)', data=train.dropna()).fit()

# HAC/Newey-West inference protects the coefficient discussion from residual autocorrelation.
fit1_hac = fit1.get_robustcov_results(cov_type='HAC', maxlags=7)
fit2_hac = fit2.get_robustcov_results(cov_type='HAC', maxlags=7)
fit3_hac = fit3.get_robustcov_results(cov_type='HAC', maxlags=7)
fit4_hac = fit4.get_robustcov_results(cov_type='HAC', maxlags=7)

arma_candidates = []
for p, q in itertools.product(range(4), range(4)):
    try:
        candidate = SARIMAX(train['sales'], exog=train[CHANNELS], order=(p,0,q), trend='c',
                            enforce_stationarity=False, enforce_invertibility=False).fit(disp=False)
        arma_candidates.append({'p':p, 'q':q, 'aic':candidate.aic, 'fit':candidate})
    except Exception:
        pass
arma_table = pd.DataFrame([{k:v for k,v in x.items() if k != 'fit'} for x in arma_candidates]).sort_values('aic')
best = min(arma_candidates, key=lambda x: x['aic'])
fit5 = best['fit']
print(f"Model 5 selected ARIMAX({best['p']},0,{best['q']}) from {len(arma_candidates)} candidates.")
display(arma_table.head(10).reset_index(drop=True))"""))

cells.append(nbf.v4.new_code_cell("""# Assignment-style predictions: actual marketing plans and, for Models 3-4, prior observed sales.
pred_required = pd.DataFrame({'date': test['date'].values, 'actual': test['sales'].values})
pred_required['Model 1'] = fit1.predict(test).values
pred_required['Model 2'] = fit2.predict(test).values
pred_required['Model 3'] = fit3.predict(test).values
pred_required['Model 4'] = fit4.predict(test).values
pred_required['Model 5'] = np.asarray(fit5.get_forecast(steps=len(test), exog=test[CHANNELS]).predicted_mean)

# Common training window begins after the first lag so all models are compared on identical dates.
common_train = train.iloc[1:].copy()
train_actual = common_train['sales'].to_numpy()
train_preds = {
    'Model 1': fit1.predict(common_train).to_numpy(),
    'Model 2': fit2.predict(common_train).to_numpy(),
    'Model 3': fit3.predict(common_train).to_numpy(),
    'Model 4': fit4.predict(common_train).to_numpy(),
    'Model 5': np.asarray(fit5.fittedvalues.iloc[1:]),
}

def metrics(actual, predicted):
    actual, predicted = np.asarray(actual), np.asarray(predicted)
    return {
        'RMSE': float(np.sqrt(mean_squared_error(actual, predicted))),
        'MAE': float(mean_absolute_error(actual, predicted)),
        'Bias': float(np.mean(predicted-actual)),
    }

required_rows = []
for name in train_preds:
    trm = metrics(train_actual, train_preds[name])
    tem = metrics(test['sales'], pred_required[name])
    required_rows.append({'Model':name, 'Train RMSE':trm['RMSE'], 'Train MAE':trm['MAE'],
                          'Test RMSE':tem['RMSE'], 'Test MAE':tem['MAE'], 'Test bias':tem['Bias']})
required_metrics = pd.DataFrame(required_rows).sort_values('Test RMSE').reset_index(drop=True)
display(required_metrics.style.format({c:'{:,.2f}' for c in required_metrics.columns if c!='Model'}))"""))

cells.append(nbf.v4.new_code_cell("""fig, ax = plt.subplots(figsize=(12, 6))
ax.plot(pred_required['date'], pred_required['actual'], '-o', color='black', linewidth=2.5, label='Actual')
colors = ['#264653','#2A9D8F','#E9C46A','#E76F51','#6A4C93']
for name, color in zip([f'Model {i}' for i in range(1,6)], colors):
    ax.plot(pred_required['date'], pred_required[name], '-o', linewidth=1.6, markersize=4, label=name, color=color)
ax.set_title('Required models: test-period predictions', fontweight='bold')
ax.set_ylabel('Daily sales')
ax.set_xlabel('Date')
ax.legend(ncol=3, frameon=True)
fig.autofmt_xdate()
fig.tight_layout()
fig.savefig(WORK/'03_required_forecasts.png', dpi=180, bbox_inches='tight')
plt.show()

plot_df = required_metrics.melt(id_vars='Model', value_vars=['Train RMSE','Test RMSE'],
                                var_name='Sample', value_name='RMSE')
fig, ax = plt.subplots(figsize=(9, 5))
sns.barplot(data=plot_df, x='Model', y='RMSE', hue='Sample', palette=['#457B9D','#E76F51'], ax=ax)
ax.set_title('Required-model performance', fontweight='bold')
ax.set_ylabel('RMSE (daily sales)')
for container in ax.containers:
    ax.bar_label(container, fmt='%.0f', padding=2, fontsize=8)
fig.tight_layout()
fig.savefig(WORK/'04_required_rmse.png', dpi=180, bbox_inches='tight')
plt.show()"""))

cells.append(nbf.v4.new_markdown_cell("""## 3. Which marketing channel is most effective?

Raw coefficients cannot be compared by size alone because channel spending has different scales. The table therefore reports three complementary measures from Model 4:

- marginal sales associated with an additional $1,000 of spending, holding the other included variables equal;
- a standardized coefficient, which places the channels on comparable standard-deviation scales;
- HAC p-values and confidence intervals, which address residual serial correlation.

These are predictive associations, not randomized causal effects. Correlated channel budgets can make individual coefficients unstable."""))

cells.append(nbf.v4.new_code_cell("""def robust_frame(fit, robust):
    names = fit.model.exog_names
    return pd.DataFrame({'term':names, 'coef':robust.params, 'se':robust.bse,
                         'p':robust.pvalues, 'ci_low':robust.conf_int()[:,0],
                         'ci_high':robust.conf_int()[:,1]}).set_index('term')

robust4 = robust_frame(fit4, fit4_hac)
channel_rows = []
for c in CHANNELS:
    row = robust4.loc[c]
    channel_rows.append({
        'Channel': CHANNEL_LABELS[c],
        'Coefficient': row['coef'],
        'Sales per $1,000': row['coef']*1000,
        'Standardized beta': row['coef']*train[c].std()/train['sales'].std(),
        'HAC p-value': row['p'],
        '95% CI low': row['ci_low'],
        '95% CI high': row['ci_high'],
    })
channel_effects = pd.DataFrame(channel_rows).sort_values('Standardized beta', ascending=False)
display(channel_effects.style.format({
    'Coefficient':'{:.5f}', 'Sales per $1,000':'{:,.1f}', 'Standardized beta':'{:.3f}',
    'HAC p-value':'{:.4f}', '95% CI low':'{:.5f}', '95% CI high':'{:.5f}'}))

fig, ax = plt.subplots(figsize=(8.5, 4.8))
y = np.arange(len(CHANNELS))
ordered = channel_effects.sort_values('Standardized beta')
ax.barh(ordered['Channel'], ordered['Standardized beta'], color=['#E9C46A','#2A9D8F','#264653'])
ax.axvline(0, color='black', linewidth=.8)
ax.set_xlabel('Standardized coefficient in required Model 4')
ax.set_title('Comparable channel effect sizes', fontweight='bold')
fig.tight_layout()
fig.savefig(WORK/'05_channel_effects.png', dpi=180, bbox_inches='tight')
plt.show()"""))

cells.append(nbf.v4.new_code_cell("""# Stability across the four regression specifications and ARIMAX.
effect_models = [('Model 1',fit1,fit1_hac),('Model 2',fit2,fit2_hac),
                 ('Model 3',fit3,fit3_hac),('Model 4',fit4,fit4_hac)]
stability = []
for name, fit, rob in effect_models:
    rf = robust_frame(fit, rob)
    for c in CHANNELS:
        stability.append({'Model':name,'Channel':CHANNEL_LABELS[c],
                          'Coefficient':rf.loc[c,'coef'],'HAC p-value':rf.loc[c,'p']})
stability = pd.DataFrame(stability)
display(stability.pivot(index='Channel', columns='Model', values='Coefficient').style.format('{:.5f}'))
display(stability.pivot(index='Channel', columns='Model', values='HAC p-value').style.format('{:.4f}'))

# Budget-plan scenario using required Model 4; this is a model-based association, not causal ROI.
base = fit4.predict(test)
scenario_rows = []
for c in CHANNELS:
    scenario = test.copy()
    scenario[c] *= 1.10
    alt = fit4.predict(scenario)
    scenario_rows.append({'Channel':CHANNEL_LABELS[c],
                          'Additional planned spend':float((scenario[c]-test[c]).sum()),
                          'Predicted additional sales':float((alt-base).sum()),
                          'Predicted sales per additional $1,000':float((alt-base).sum()/((scenario[c]-test[c]).sum()/1000))})
scenario_results = pd.DataFrame(scenario_rows)
display(scenario_results.style.format({c:'{:,.2f}' for c in scenario_results.columns if c!='Channel'}))"""))

cells.append(nbf.v4.new_markdown_cell("""# Further Inspection

The required work is complete above. This section tests whether the conclusions change under stricter or richer specifications.

1. **Recursive Model 4:** a genuine 19-day fixed-origin forecast. After February 28, lagged sales use the model's previous prediction rather than an observed test sale.
2. **Regularized distributed-lag model:** Ridge regression uses current, 1-day, and 7-day marketing spending, lagged sales, and day of week. Its penalty is selected with training-only time-series cross-validation.
3. **Adstock-log model:** advertising carryover and diminishing returns are modeled with `log(1 + adstock)`. Channel decay rates are selected from training data by BIC.
4. **Seasonal-naive benchmark:** predicts sales from seven days earlier, recursively after the forecast origin.

All exploratory test forecasts continue to use the known marketing plans, but never use actual test-period sales as a lag."""))

cells.append(nbf.v4.new_code_cell("""def recursive_formula_forecast(fit, test_frame, initial_sales):
    preds, previous = [], float(initial_sales)
    for idx in test_frame.index:
        one = test_frame.loc[[idx]].copy()
        one['sales_lag1'] = previous
        pred = float(fit.predict(one).iloc[0])
        preds.append(pred)
        previous = pred
    return np.array(preds)

recursive_m4 = recursive_formula_forecast(fit4, test, train['sales'].iloc[-1])

# Strict recursive seven-day benchmark.
known = {d:float(y) for d,y in zip(train['date'],train['sales'])}
seasonal_naive = []
for d in test['date']:
    pred = known[d-pd.Timedelta(days=7)]
    seasonal_naive.append(pred)
    known[d] = pred
seasonal_naive = np.array(seasonal_naive)

# Ridge distributed-lag model.
ridge_data = data.copy()
for c in CHANNELS:
    ridge_data[f'{c}_lag1'] = ridge_data[c].shift(1)
    ridge_data[f'{c}_lag7'] = ridge_data[c].shift(7)
ridge_data['sales_lag1'] = ridge_data['sales'].shift(1)
ridge_train = ridge_data[ridge_data['date'] <= TRAIN_END].dropna().copy()
num_features = ['sales_lag1'] + CHANNELS + [f'{c}_lag1' for c in CHANNELS] + [f'{c}_lag7' for c in CHANNELS]
cat_features = ['dow']
prep = ColumnTransformer([('num',StandardScaler(),num_features),
                          ('dow',OneHotEncoder(handle_unknown='ignore'),cat_features)])
ridge_pipe = Pipeline([('prep',prep),('ridge',Ridge())])
search = GridSearchCV(ridge_pipe, {'ridge__alpha':np.logspace(-3,4,20)},
                      cv=TimeSeriesSplit(n_splits=6), scoring='neg_root_mean_squared_error')
search.fit(ridge_train[num_features+cat_features], ridge_train['sales'])
ridge_fit = search.best_estimator_

ridge_predictions, previous = [], float(train['sales'].iloc[-1])
for idx in test.index:
    one = ridge_data.loc[[idx], num_features+cat_features].copy()
    one['sales_lag1'] = previous
    pred = float(ridge_fit.predict(one)[0])
    ridge_predictions.append(pred)
    previous = pred
ridge_predictions = np.array(ridge_predictions)
print(f'Ridge selected alpha: {search.best_params_["ridge__alpha"]:.4g}')"""))

cells.append(nbf.v4.new_code_cell("""# Adstock-log specification with training-only BIC selection.
def adstock(series, decay):
    out = np.zeros(len(series), dtype=float)
    for i, value in enumerate(series.to_numpy(dtype=float)):
        out[i] = value + (decay*out[i-1] if i else 0)
    return out

decay_grid = [0.0, 0.25, 0.50, 0.75]
adstock_candidates = []
for decays in itertools.product(decay_grid, repeat=3):
    temp = data.copy()
    for c, decay in zip(CHANNELS, decays):
        temp[f'logad_{c}'] = np.log1p(adstock(temp[c], decay))
    temp['sales_lag1'] = temp['sales'].shift(1)
    temp_train = temp[temp['date'] <= TRAIN_END].dropna()
    f = smf.ols('sales ~ sales_lag1 + logad_sb + logad_snb + logad_tv + C(dow)', data=temp_train).fit()
    adstock_candidates.append({'decays':decays,'bic':f.bic,'fit':f,'frame':temp})
best_ad = min(adstock_candidates, key=lambda x:x['bic'])
ad_fit, ad_frame = best_ad['fit'], best_ad['frame']
ad_test = ad_frame[(ad_frame['date']>=TEST_START)&(ad_frame['date']<=TEST_END)].copy()
ad_predictions = recursive_formula_forecast(ad_fit, ad_test, train['sales'].iloc[-1])
print('Selected adstock decays:', dict(zip(CHANNEL_LABELS.values(),best_ad['decays'])))

further_predictions = pd.DataFrame({
    'date':test['date'].values, 'actual':test['sales'].values,
    'Model 4 recursive':recursive_m4,
    'Ridge distributed lag':ridge_predictions,
    'Adstock-log recursive':ad_predictions,
    'Seasonal naive':seasonal_naive,
})
further_rows = []
for name in further_predictions.columns[2:]:
    m = metrics(test['sales'], further_predictions[name])
    further_rows.append({'Model':name,'Test RMSE':m['RMSE'],'Test MAE':m['MAE'],'Test bias':m['Bias']})
further_metrics = pd.DataFrame(further_rows).sort_values('Test RMSE').reset_index(drop=True)
display(further_metrics.style.format({c:'{:,.2f}' for c in further_metrics.columns if c!='Model'}))

fig, ax = plt.subplots(figsize=(12,6))
ax.plot(further_predictions['date'], further_predictions['actual'], '-o', color='black', linewidth=2.5, label='Actual')
for name, color in zip(further_predictions.columns[2:], ['#E76F51','#2A9D8F','#6A4C93','#8D99AE']):
    ax.plot(further_predictions['date'], further_predictions[name], '-o', label=name, color=color, linewidth=1.6, markersize=4)
ax.set_title('Further Inspection: strict fixed-origin forecasts', fontweight='bold')
ax.set_ylabel('Daily sales'); ax.set_xlabel('Date'); ax.legend(ncol=2)
fig.autofmt_xdate(); fig.tight_layout()
fig.savefig(WORK/'06_further_forecasts.png', dpi=180, bbox_inches='tight')
plt.show()"""))

cells.append(nbf.v4.new_markdown_cell("""## 5. Diagnostics and conclusions

Residual diagnostics help determine whether the required models leave predictable time-series structure. The final conclusions below distinguish forecast evidence from causal claims and keep the short 19-day test period in view."""))

cells.append(nbf.v4.new_code_cell("""fig, axes = plt.subplots(2,2,figsize=(11,7))
axes[0,0].plot(fit4.resid, color='#264653'); axes[0,0].axhline(0,color='black',lw=.8)
axes[0,0].set_title('Model 4 residuals')
sns.histplot(fit4.resid, kde=True, ax=axes[0,1], color='#2A9D8F'); axes[0,1].set_title('Residual distribution')
sm.qqplot(fit4.resid, line='45', ax=axes[1,0]); axes[1,0].set_title('Normal Q-Q plot')
plot_acf(fit4.resid, lags=28, ax=axes[1,1], zero=False); axes[1,1].set_title('Residual autocorrelation')
fig.tight_layout(); fig.savefig(WORK/'07_diagnostics.png', dpi=180, bbox_inches='tight'); plt.show()

best_required = required_metrics.iloc[0]
best_further = further_metrics.iloc[0]
print(f"Best required model: {best_required['Model']} (test RMSE {best_required['Test RMSE']:.2f}).")
print(f"Best strict fixed-origin exploratory model: {best_further['Model']} (test RMSE {best_further['Test RMSE']:.2f}).")
print('Channel evidence table:')
display(channel_effects)

# Save exact results for the PDFs and tracker.
outputs = {
    'required_metrics': required_metrics.to_dict('records'),
    'further_metrics': further_metrics.to_dict('records'),
    'channel_effects': channel_effects.to_dict('records'),
    'scenario_results': scenario_results.to_dict('records'),
    'best_required': best_required.to_dict(),
    'best_further': best_further.to_dict(),
    'arimax_order':[int(best['p']),0,int(best['q'])],
    'arimax_candidates': arma_table.to_dict('records'),
    'ridge_alpha':float(search.best_params_['ridge__alpha']),
    'adstock_decays':dict(zip(CHANNELS,[float(x) for x in best_ad['decays']])),
    'train_rows':len(train), 'test_rows':len(test),
}
with open(WORK/'results.json','w') as f:
    json.dump(outputs,f,indent=2,default=str)
pred_required.to_csv(WORK/'required_predictions.csv',index=False)
further_predictions.to_csv(WORK/'further_predictions.csv',index=False)
print('Saved reproducible result tables and figures to', WORK.resolve())"""))

cells.append(nbf.v4.new_markdown_cell("""### Interpretation guardrails

- “Control for” means a variable is included in the regression while estimating the partial association of another variable. It does not mean the other marketing budgets were replaced with constants during model fitting.
- The required forecasts use all three actual test-period marketing plans together, as instructed.
- A positive, significant coefficient is evidence of a conditional association. It is not proof that spending caused the sales change because budgets were not randomly assigned.
- The 19-day holdout is useful but short. Model rankings should therefore be treated as evidence for this period, not a permanent law.
- Scenario calculations change one planned channel while leaving the other included inputs unchanged. They are model-based planning estimates, not guaranteed incremental sales."""))

nb["cells"] = cells
out = SUB / "Assignment05.ipynb"
nbf.write(nb, out)
print(out)
