import fs from "node:fs/promises";
import {FileBlob,SpreadsheetFile} from "@oai/artifact-tool";
const root="/Users/shuramish/Documents/Harvard/Forcast";
const source=`${root}/CRISP-DM_Tracker.xlsx`;
const output=`${root}/Assignments/7/Sub/SM_CRISP-DM_Tracker_Assignment07.xlsx`;
const previewDir=`${root}/Assignments/7/work/tracker_preview`;
const workbook=await SpreadsheetFile.importXlsx(await FileBlob.load(source));
const metadata=[["Assignment 7: Dynamic Factor Model and ARIMA"],["October 29, 2026"],["Final"],["Shura Mish"]];
for(const sheet of workbook.worksheets.items) if(sheet.name!=="Read Me") sheet.getRange("B1:B4").values=metadata;
const elementNames={"Business Understanding":"Business Understanding","Data Understanding":"Data Understanding","Data Preparation":"Data Preparation","Analysis":"Modeling","Evaluation":"Evaluation","Deployment":"Deployment"};
for(const [sheetName,elementName] of Object.entries(elementNames)) workbook.worksheets.getItem(sheetName).getRange("B5").values=[[elementName]];
const answers={
"Business Understanding":[
"I forecast real GDP for 2023Q3-2024Q2 with two models: an ARIMA model based on GDP history and a dynamic factor model based on five principal components from 110 macroeconomic indicators.",
"My primary stakeholders are my instructor and me. Economic forecasters are practical stakeholders because the comparison tests whether a broad monthly information set improves a short-horizon GDP forecast.",
"My goal is to estimate both models on data through 2023Q2, calculate their four-quarter test RMSEs, explain the difference, and examine factor counts and VAR lags without selecting from the final test outcomes.",
"I use the results to determine which model forecasts this test period more accurately and to understand whether errors arise from GDP dynamics or from forecasting the macroeconomic factors.",
"I consider the work successful when I align the dates correctly, use five principal components and VAR(4) for the factor model, produce four-quarter forecasts, calculate comparable RMSEs, retain all notebook outputs, and explain the result and its limitations."],
"Data Understanding":[
"I use 402 complete monthly observations from January 1990 through June 2023 for 110 macroeconomic indicators. I align them with 134 quarterly GDPC1 observations from 1990Q1 through 2023Q2 and reserve four GDP quarters for testing.",
"The macroeconomic indicators come from W09c_macro.xlsx. Real GDP comes from the FRED GDPC1 series. The workbook also provides variable descriptions and previously calculated component loadings for reference.",
"The 110 indicators contain no missing values in my training window. The workbook includes July and August 2023, which I exclude because they do not form a complete quarter. I confirm all date ranges and dimensions in the notebook.",
"The test contains only four quarters, FRED observations can be revised, PCA signs can reverse without changing the model, factor forecasts can compound error, and an excellent in-sample GDP fit may not produce an accurate out-of-sample forecast."],
"Data Preparation":[
"I convert the timestamp column to monthly dates, retain observations through June 2023, and exclude the incomplete July-August 2023 quarter. I select GDP quarters by date rather than positional row numbers.",
"I standardize all 110 monthly indicators, estimate principal components, average the monthly factor scores within complete quarters, and join the quarterly factors to GDP from 1990Q1 through 2023Q2.",
"My GDP test period is 2023Q3-2024Q2. I keep those four GDP values outside model estimation and model selection. The factor VAR produces four forecasts corresponding to the same quarters.",
"Standardization prevents high-scale variables from dominating PCA. Five components retain 89.1% of standardized macroeconomic variance. Quarterly averaging aligns the monthly information with quarterly GDP.",
"There are no categorical variables. Time dependence enters through ARIMA orders and VAR lags. My main DFM uses four VAR lags; my Further Inspection evaluates lags one through eight and factor counts two through ten."],
"Analysis":[
"I estimate an AIC-selected ARIMA model for GDP and a five-factor DFM. The DFM combines PCA, an OLS regression of GDP on quarterly factors, and a VAR(4) with a constant and trend to forecast the factors.",
"ARIMA provides a univariate benchmark that uses GDP persistence. PCA compresses 110 indicators into a manageable set of common factors. VAR models the joint factor dynamics, and OLS maps the factor forecasts into GDP levels.",
"I run forecast::auto.arima on the GDP training sample from my Python notebook. It selects ARIMA(0,1,1) with drift. I keep five components and VAR(4) for the main DFM, then evaluate two to ten components and VAR lags one to eight on an earlier validation period."],
"Evaluation":[
"I use chronological evaluation. Both main models train through 2023Q2 and forecast 2023Q3-2024Q2. My additional DFM setting is selected on 2021Q3-2023Q2 and evaluated once on the final four-quarter test.",
"Class imbalance is not applicable because GDP is continuous. Both models forecast the same GDP series in the same units over the same quarters, so no resampling or scale adjustment is needed for their RMSE comparison.",
"I use four-quarter RMSE as my main measure. I also inspect the forecast paths, PCA explained variance, the GDP regression fit, VAR stability, and residual autocorrelation to understand why the errors differ.",
"ARIMA has the lower main-model RMSE at 281.16. The five-factor DFM RMSE is 946.97. The DFM forecasts remain below the observed GDP path in all four test quarters.",
"I support reliability with date-based splits, training-only standardization and PCA, identical test quarters, retained forecasts, a stable factor VAR, and a separate validation period for additional model selection. Generalization remains limited by the four-quarter test.",
"I compare ARIMA with the five-factor DFM and a validation-selected seven-factor VAR(4) DFM. The alternative DFM improves to RMSE 783.80 but does not beat ARIMA, which supports the main conclusion for this test period."],
"Deployment":[
"I keep the executed notebook, model-summary PDF, and completed tracker in Assignments/7/Sub. I keep Assignment07_Process_Review.pdf in the Assignment 7 parent folder for my own review.",
"My notebook reads the macro workbook and cached GDPC1 observations, prepares the quarterly factors, estimates ARIMA and DFM forecasts, calculates RMSE, plots the comparisons, and performs a separate validation experiment.",
"I consider testing complete when every notebook cell executes without error, the monthly and quarterly samples reconcile, the four forecasts match the test dates, both RMSE values reproduce, and the notebook, PDFs, and tracker pass visual and content checks.",
"My submission files are Assignment07.ipynb, Assignment07_Model_Summary.pdf, and SM_CRISP-DM_Tracker_Assignment07.xlsx. I do not store credentials in any deliverable." ]};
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
  const p=await workbook.render({sheetName:sheet.name,autoCrop:"all",scale:1.25,format:"png"});
  await fs.writeFile(`${previewDir}/${sheet.name.replaceAll("/","-")}.png`,new Uint8Array(await p.arrayBuffer()));
}
const blob=await SpreadsheetFile.exportXlsx(workbook); await blob.save(output); console.log(output);
