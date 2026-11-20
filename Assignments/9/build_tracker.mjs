import fs from "node:fs/promises";
import {FileBlob,SpreadsheetFile} from "@oai/artifact-tool";
const root="/Users/shuramish/Documents/Harvard/Forcast";
const output=`${root}/Assignments/9/Sub/SM_CRISP-DM_Tracker_Assignment09.xlsx`;
const previewDir=`${root}/Assignments/9/work/tracker_preview`;
const workbook=await SpreadsheetFile.importXlsx(await FileBlob.load(`${root}/CRISP-DM_Tracker.xlsx`));
const metadata=[["Assignment 9: Rolling Models and GARCH"],["November 8, 2026"],["Final"],["Shura Mish"]];
for(const sheet of workbook.worksheets.items) if(sheet.name!=="Read Me") sheet.getRange("B1:B4").values=metadata;
const names={"Business Understanding":"Business Understanding","Data Understanding":"Data Understanding","Data Preparation":"Data Preparation","Analysis":"Modeling","Evaluation":"Evaluation","Deployment":"Deployment"};
for(const [sheet,name] of Object.entries(names)) workbook.worksheets.getItem(sheet).getRange("B5").values=[[name]];
const answers={
"Business Understanding":[
"I evaluate whether valuation indicators predict long-horizon U.S. real stock returns and whether rolling coefficients improve historical predictions. I also compare three Tesla GARCH models and forecast conditional variance for 100 trading days.",
"My primary stakeholders are my instructor and me. Investment analysts and risk managers are practical stakeholders because the assignment separates expected-return modeling from volatility forecasting.",
"My goals are to compare four full-sample return models, produce 171 rolling predictions using 1,428-month windows, select the smallest-RMSE model, compare three assigned GARCH specifications, and retain all 100 variance forecasts.",
"I use Part A to identify the strongest valuation specification and examine coefficient instability. I use Part B to select a volatility model while distinguishing AIC, BIC, diagnostics, and distributional assumptions.",
"I consider the work successful when all requested samples and models reproduce, every rolling estimate avoids lookahead, all GARCH fits converge, the 100-day variance table is complete, and the executed notebook and reports pass content and visual checks."],
"Data Understanding":[
"The Part A sample contains 1,599 monthly observations from January 1881 through March 2014. The first 1,428 observations form the initial rolling window, and January 2000 through March 2014 supplies 171 test targets.",
"Shiller's ie_data.xlsx supplies future ten-year annualized real return, CAPE, total-return CAPE, and excess CAPE yield. Yahoo Finance supplies 4,116 Tesla adjusted daily prices from June 2010 through the latest available trading day.",
"I verify the Shiller variables, dates, missing values, sample counts, and correlations. I verify Tesla date order, adjusted-price positivity, return construction, large tail observations, and the absence of missing returns after differencing.",
"The Shiller return target overlaps for 120 months, so nominal row count overstates independent information. Tesla observations and GARCH results depend on the latest data vintage, and conditional variance forecasts are model expectations rather than realized future variance."],
"Data Preparation":[
"I parse Shiller's numeric year-month field into a monthly index, retain January 1881 through March 2014, and keep return, CAPE, TRCAPE, and ECY in their supplied units.",
"For each rolling target, I select the immediately preceding 1,428 rows and exclude the target observation. I store actual values, predictions, errors, model labels, and coefficient paths for comparison.",
"I convert Tesla adjusted prices into 100 times the daily log return. Adjusted prices prevent stock splits from appearing as economic returns. The first missing difference is removed before GARCH estimation.",
"I do not standardize the OLS predictors because their coefficients are interpretable in their original units. I use Newey-West covariance with 120 lags to address overlapping ten-year returns in the full-sample inference.",
"No categorical variables require encoding. Model labels organize comparisons, while the GARCH-in-mean switch and innovation distribution are specification choices rather than data categories."],
"Analysis":[
"I estimate CAPE, TRCAPE, ECY, and combined TRCAPE-plus-ECY OLS models. I then re-estimate every model in 171 fixed rolling windows and calculate RMSE, MAE, bias, prediction correlation, and coefficient paths.",
"I fit GARCH(1,1) without a mean, GARCH(1,1) with an ARMA(1,1) mean, and GARCH-in-mean with an ARMA(1,1) mean. I compare likelihood, AIC, BIC, persistence, convergence, and Ljung-Box diagnostics.",
"My Further Inspection replaces normal innovations with Student-t innovations in the ARMA-GARCH model. This tests whether explicitly modeling heavy tails improves fit without changing the assigned three-model comparison."],
"Evaluation":[
"I use the assignment's chronological design. Full-sample OLS covers January 1881-March 2014. Rolling validation predicts January 2000-March 2014 using only the prior 1,428 months at each origin.",
"Class imbalance is not applicable because returns and conditional variances are continuous. I compare all Part A models on identical targets and all assigned GARCH models on the same Tesla return sample.",
"I use adjusted R-squared and residual RMSE for full-sample OLS, rolling RMSE as the main Part A test metric, and likelihood, AIC, BIC, persistence, convergence, and residual tests for GARCH evaluation.",
"The combined TRCAPE and ECY model is best in sample with adjusted R-squared 0.364 and best in rolling validation with RMSE 3.76 percentage points. ECY ranks second at 3.85 points.",
"The GARCH-in-mean model has the lowest assigned-model AIC, while the no-mean model has the lowest BIC. All assigned models converge and show no 5% Ljung-Box rejection for standardized or squared standardized residuals.",
"The Student-t extension lowers AIC from about 5.30 to 5.16 and also improves BIC. I therefore retain GARCH-in-mean as the AIC-selected assignment forecast while identifying Student-t innovations as the preferred extension."],
"Deployment":[
"I keep the executed notebook, summary PDF, and completed tracker in Assignments/9/Sub. I keep Assignment09_Process_Review.pdf in the Assignment 9 parent folder for my own review.",
"My notebook reads the local Shiller workbook and cached Tesla prices, estimates the OLS and rolling models, calls the R GARCH implementation, displays all 100 variance forecasts, creates the figures, and saves auditable result tables.",
"I consider testing complete when every notebook cell executes, all period counts reconcile, every rolling target excludes itself from estimation, all GARCH fits converge, all 100 forecast horizons exist, and the PDFs and tracker pass visual checks.",
"My submission files are Assignment09.ipynb, Assignment09_Model_Summary.pdf, and SM_CRISP-DM_Tracker_Assignment09.xlsx. I do not store credentials in any deliverable." ]};
for(const [name,rows] of Object.entries(answers)){
  const sh=workbook.worksheets.getItem(name); const target=sh.getRangeByIndexes(6,3,rows.length,1);
  target.values=rows.map(x=>[x]); target.format.wrapText=true; sh.getRangeByIndexes(6,0,rows.length,4).format.autofitRows();
}
workbook.recalculate();
for(const [sheetId,range] of [["Business Understanding","D7:D11"],["Data Understanding","D7:D10"],["Data Preparation","D7:D11"],["Analysis","D7:D9"],["Evaluation","D7:D12"],["Deployment","D7:D10"]]) console.log((await workbook.inspect({kind:"table",sheetId,range,include:"values,formulas",tableMaxRows:12,tableMaxCols:2,maxChars:4500})).ndjson);
console.log((await workbook.inspect({kind:"match",searchTerm:"#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!",options:{useRegex:true,maxResults:300},summary:"final formula error scan"})).ndjson);
await fs.mkdir(previewDir,{recursive:true});
for(const sh of workbook.worksheets.items){const img=await workbook.render({sheetName:sh.name,autoCrop:"all",scale:1.1,format:"png"}); await fs.writeFile(`${previewDir}/${sh.name.replaceAll("/","-")}.png`,new Uint8Array(await img.arrayBuffer()));}
const blob=await SpreadsheetFile.exportXlsx(workbook); await blob.save(output); console.log(output);
