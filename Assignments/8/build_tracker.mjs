import fs from "node:fs/promises";
import {FileBlob,SpreadsheetFile} from "@oai/artifact-tool";
const root="/Users/shuramish/Documents/Harvard/Forcast";
const source=`${root}/CRISP-DM_Tracker.xlsx`;
const output=`${root}/Assignments/8/Sub/SM_CRISP-DM_Tracker_Assignment08.xlsx`;
const previewDir=`${root}/Assignments/8/work/tracker_preview`;
const workbook=await SpreadsheetFile.importXlsx(await FileBlob.load(source));
const metadata=[["Assignment 8: Structural Change and Leading Indicators"],["November 8, 2026"],["Final"],["Shura Mish"]];
for(const sheet of workbook.worksheets.items) if(sheet.name!=="Read Me") sheet.getRange("B1:B4").values=metadata;
const elementNames={"Business Understanding":"Business Understanding","Data Understanding":"Data Understanding","Data Preparation":"Data Preparation","Analysis":"Modeling","Evaluation":"Evaluation","Deployment":"Deployment"};
for(const [sheetName,elementName] of Object.entries(elementNames)) workbook.worksheets.getItem(sheetName).getRange("B5").values=[[elementName]];
const answers={
"Business Understanding":[
"I compare four real-GDP forecasting methods, test whether the payroll-growth relationship changes over time, replicate eight leading-indicator models, and explore additional indicators for GDP and payroll growth.",
"My primary stakeholders are my instructor and me. Economic forecasters and business analysts are practical stakeholders because the analysis connects macroeconomic forecasts, structural stability, and business-formation indicators.",
"My goals are to rank the four GDP forecasts by test RMSE, identify and interpret three payroll-model break dates, reproduce Models 1–8 from the report, and test additional leading indicators with genuine out-of-sample forecasts.",
"I use the results to select the strongest GDP model for this test period, determine whether one payroll equation is stable over the full sample, and distinguish explanatory association from useful leading information.",
"I consider the work successful when every requested model is reproduced, all dates and transformations align, the notebook retains outputs, the RMSEs and break dates are reported, and the additional-indicator conclusions are supported by rolling forecasts."],
"Data Understanding":[
"For Part A, I use 402 complete monthly observations from January 1990 through June 2023 for 110 macroeconomic indicators, quarterly GDPC1 through 2023Q2 for training, and GDPC1 from 2023Q3 through 2026Q3 for testing.",
"My sources are W09c_macro.xlsx, FRED macroeconomic series, S&P 500 daily history, the GoDaddy–UCLA report, and est_births.xlsx. The assignment and reference R scripts define the requested methods and transformations.",
"I verify the monthly workbook dimensions, omit incomplete months after June 2023 from factor construction, align each quarterly series by date, and use common nonmissing samples for every regression comparison.",
"Current-vintage macroeconomic data may differ from real-time releases, the GDP test contains only 13 quarters, establishment births have a shorter history than stock returns, and leading associations do not establish causality."],
"Data Preparation":[
"I parse all dates, retain the macro workbook through June 2023, standardize the 110 indicators using training-sample statistics, estimate three principal components, and average monthly factor scores to quarters.",
"I transform payroll employment and real GDP into 100 times the quarterly log difference. I balance Part B over 1948Q1–2019Q4; adding lagged payroll growth makes the regression sample begin in 1948Q2.",
"For Part C, I aggregate daily S&P 500 prices to quarterly averages, calculate nominal stock returns, subtract CPI inflation for real returns, calculate establishment-birth growth, and create indicator and outcome lags.",
"Standardization prevents high-scale macro variables from dominating PCA. The first three components retain 79.50% of standardized macroeconomic variation. Log differences make growth rates comparable across series.",
"I encode break regimes from the three estimated dates. The leading-indicator models use numeric lag columns; no categorical predictor requires one-hot encoding beyond the regime-factor interactions."],
"Analysis":[
"I estimate a three-factor DFM with VAR(6), auto.arima, StructTS local level, and StructTS local linear trend for Part A. I estimate the full payroll equation, Bai–Perron breakpoints, a supF test, and a three-break regime model for Part B.",
"I use PCA to compress a broad monthly information set, VAR to forecast the factors, ARIMA as a univariate benchmark, structural time-series models for evolving level and trend, and HAC inference for lagged macroeconomic regressions.",
"For Part C, each report model includes the contemporaneous indicator, four indicator lags, and four outcome lags. My further inspection uses indicator lags 1–4 only and expanding-window one-quarter-ahead forecasts for 2010Q1–2019Q4."],
"Evaluation":[
"I use chronological evaluation. Part A trains through 2023Q2 and tests 2023Q3–2026Q3. My further inspection gives the indicator and autoregressive baseline the same information at every rolling forecast origin.",
"Class imbalance is not applicable because the outcomes are continuous. I compare models on identical dates and units within each exercise and retain a common estimation sample for each paired baseline comparison.",
"My main forecast metric is RMSE. I also inspect forecast paths, explained variance, VAR stability, break-test evidence, BIC, adjusted R², incremental adjusted R², HAC joint tests, and significant leading lags.",
"The StructTS trend model has the lowest Part A RMSE at 392.95, followed by ARIMA at 444.61, the DFM at 914.56, and StructTS level at 1,273.28. The estimated break dates are 1963Q1, 1990Q2, and 2009Q1.",
"I support reliability with date-based splits, training-only standardization and PCA, identical test periods, exact R implementations for auto.arima, StructTS, and strucchange, HAC standard errors, and retained notebook outputs. The short test period remains a limitation.",
"Establishment births add more adjusted explanatory power than stock returns for GDP and payroll growth. Initial claims reduce rolling payroll RMSE by 5.3%, but their joint HAC p-value is 0.211, so I treat the improvement as tentative."],
"Deployment":[
"I keep the executed notebook, concise model-summary PDF, and completed tracker in Assignments/8/Sub. I keep Assignment08_Process_Review.pdf in the Assignment 8 parent folder for my own review.",
"My notebook loads the local inputs, constructs the factors and growth rates, calls the requested R methods, estimates every regression, saves comparison tables, generates all figures, and performs the additional rolling-forecast screen.",
"I consider testing complete when every code cell executes without error, all samples reconcile by date, all four Part A forecasts share the same test quarters, the three breaks reproduce, Models 1–8 match the intended lag design, and the deliverables pass visual and content checks.",
"My submission files are Assignment08.ipynb, Assignment08_Model_Summary.pdf, and SM_CRISP-DM_Tracker_Assignment08.xlsx. I do not store credentials in any deliverable." ]};
for(const [name,rows] of Object.entries(answers)){
  const sheet=workbook.worksheets.getItem(name);
  const target=sheet.getRangeByIndexes(6,3,rows.length,1);
  target.values=rows.map(x=>[x]); target.format.wrapText=true;
  sheet.getRangeByIndexes(6,0,rows.length,4).format.autofitRows();
}
workbook.recalculate();
for(const [sheetId,range] of [["Business Understanding","D7:D11"],["Data Understanding","D7:D10"],["Data Preparation","D7:D11"],["Analysis","D7:D9"],["Evaluation","D7:D12"],["Deployment","D7:D10"]])
  console.log((await workbook.inspect({kind:"table",sheetId,range,include:"values,formulas",tableMaxRows:12,tableMaxCols:2,maxChars:5000})).ndjson);
console.log((await workbook.inspect({kind:"match",searchTerm:"#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!",options:{useRegex:true,maxResults:300},summary:"final formula error scan"})).ndjson);
await fs.mkdir(previewDir,{recursive:true});
for(const sheet of workbook.worksheets.items){
  const preview=await workbook.render({sheetName:sheet.name,autoCrop:"all",scale:1.1,format:"png"});
  await fs.writeFile(`${previewDir}/${sheet.name.replaceAll("/","-")}.png`,new Uint8Array(await preview.arrayBuffer()));
}
const blob=await SpreadsheetFile.exportXlsx(workbook); await blob.save(output); console.log(output);
