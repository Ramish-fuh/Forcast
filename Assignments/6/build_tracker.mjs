import fs from "node:fs/promises";
import {FileBlob,SpreadsheetFile} from "@oai/artifact-tool";
const root="/Users/shuramish/Documents/Harvard/Forcast";
const source=`${root}/CRISP-DM_Tracker.xlsx`, output=`${root}/Assignments/6/Sub/SM_CRISP-DM_Tracker_Assignment06.xlsx`, previewDir=`${root}/Assignments/6/work/tracker_preview`;
const workbook=await SpreadsheetFile.importXlsx(await FileBlob.load(source));
const metadata=[["Assignment 6: Macroeconomic Forecasting with VAR and ARIMA"],["October 25, 2026"],["Final"],["Shura Mish"]];
for(const sheet of workbook.worksheets.items) if(sheet.name!=="Read Me") sheet.getRange("B1:B4").values=metadata;
const answers={
"Business Understanding":[
"The assignment forecasts five monthly macroeconomic variables with a level VAR, growth VAR, and individual ARIMA models; interprets impulse responses; and compares July-August 2025 out-of-sample errors.",
"Primary stakeholders are the student and instructor. Economic forecasters and policy or investment analysts are practical stakeholders because the systems connect oil, equities, employment, inflation, and interest rates.",
"The goal is to complete every required forecast and IRF first, identify the best required model using total MSLE, and then test lag sensitivity, stability, residual whiteness, and a training-only lag-selection alternative.",
"The results show whether multivariate dynamics improve short-horizon forecasts and how shocks propagate within each fitted system. They also distinguish predictive evidence from causal economic interpretation.",
"Success requires the exact FRED variables; monthly alignment; prescribed level and growth systems; required p=12 VARs; individual ARIMA forecasts; eight IRFs; level-based Part B errors; lag experiments; clear date handling; retained outputs; and documented limitations."],
"Data Understanding":[
"The analysis uses monthly observations for WTI oil prices, the NASDAQ Composite, nonfarm payroll employment, core CPI, and the effective federal funds rate from February 1986 through August 2025, totaling 475 complete months.",
"All five series are retrieved from FRED using identifiers DCOILWTICO, NASDAQCOM, PAYEMS, CPILFESL, and DFF. Daily observations are averaged within calendar months; monthly source series remain monthly.",
"Monthly aggregation ignores missing daily observations as instructed. After alignment, the common sample has no missing months. Data ranges and head/tail records are printed in the notebook.",
"Limitations include FRED revisions, mixed original frequencies, only two test months, nonstationary levels, possible VAR instability, residual serial correlation, model-order sensitivity, and reduced-form rather than causal impulse responses."],
"Data Preparation":[
"Daily series are converted to monthly means. The five series are aligned on a month-end index and restricted to the complete common sample. No outliers are removed because oil, markets, payrolls, inflation, and rates can experience genuine shocks.",
"Series are joined by month after aggregation. The level system contains all five levels. The growth system contains log differences of oil, NASDAQ, payrolls, and CPI plus the federal funds rate level.",
"Part A trains through November 2024 to forecast December 2024-November 2025, resolving the assignment's conflicting forecast dates without leakage. Part B trains through June 2025 and tests July-August 2025.",
"Log differences approximate continuously compounded monthly growth and improve stationarity. ADF and KPSS results are shown. Growth forecasts are cumulatively exponentiated from the last observed level before scoring.",
"There are no categorical variables. Dynamic structure enters through monthly lags. Required VAR models use 12 lags; Further Inspection evaluates lags 1-18 and validation-selected lag length."],
"Analysis":[
"Required analysis estimates a level VAR with 12 lags, constant, and trend; a growth VAR with 12 lags and constant; and five separate AIC-selected ARIMA models. Both VARs receive four required 36-month non-orthogonal IRFs.",
"The required specifications follow the assignment. Level VAR retains level relationships, growth VAR improves stationarity, ARIMA provides univariate benchmarks, and IRFs describe fitted dynamic propagation. Further Inspection tests lag sensitivity and adequacy.",
"Required VAR lag length is fixed at 12. Individual ARIMA p and q range from zero to three with differencing selected by ADF testing up to order two. Further Inspection evaluates VAR lags 1-18 and separately selects lags on January-June 2025 validation data."],
"Evaluation":[
"Forecast evaluation is chronological. Part B models use information through June 2025 and forecast July-August. Required models share the same actual levels. Training-only validation is used for the defensible exploratory lag choice.",
"Imbalanced classes are not applicable because all outcomes are continuous. Different scales are addressed with squared log errors rather than resampling or class balancing.",
"Each model is evaluated with series-level MSLE, RMSE, and MAE. The primary score is the sum of five series MSLEs. Forecast plots, VAR stability, residual whiteness, and lag-sensitivity evidence supplement the error table.",
"Required growth VAR p=12 performs best with total MSLE 0.011250, followed by level VAR p=12 at 0.011765 and individual ARIMA at 0.014064. The difference is small and based on only two test months.",
"Reliability is supported by fixed dates, explicit transformations, ADF and KPSS tests, level conversion, identical holdout months, training-only ARIMA selection, stability and whiteness diagnostics, and fully retained notebook output. Generalizability remains limited by the short holdout.",
"Required results are triangulated across three forecast families, two VAR systems, eight IRFs, lag 1-18 sensitivity, validation-selected lags, stability checks, and residual whiteness. Exploration does not replace the required growth VAR conclusion."],
"Deployment":[
"Keep the executed notebook, model-summary PDF, and completed tracker in Assignments/6/Sub. Keep Assignment06_Process_Review.pdf in the Assignment 6 parent folder for private review rather than normal submission.",
"The prototype retrieves and caches the five FRED series, prepares level and growth systems, estimates all required models, plots forecasts and IRFs, computes Part B errors, and performs clearly separated lag and diagnostic analysis.",
"Testing is complete when all notebook cells execute, the sample contains 475 months, Part A and B cutoffs are correct, all three MSLE values reconcile, IRFs render, tracker formulas are clean, and PDFs and workbook tabs pass visual review.",
"Final submission consists of Assignment06.ipynb, Assignment06_Model_Summary.pdf, and SM_CRISP-DM_Tracker_Assignment06.xlsx. The FRED API key is not stored in any submitted file." ]};
for(const [name,rows] of Object.entries(answers)){const sheet=workbook.worksheets.getItem(name); const target=sheet.getRangeByIndexes(6,3,rows.length,1); target.values=rows.map(x=>[x]); target.format.wrapText=true; sheet.getRangeByIndexes(6,0,rows.length,4).format.autofitRows();}
workbook.recalculate();
for(const [sheetId,range] of [["Business Understanding","D7:D11"],["Data Understanding","D7:D10"],["Data Preparation","D7:D11"],["Analysis","D7:D9"],["Evaluation","D7:D12"],["Deployment","D7:D10"]]) console.log((await workbook.inspect({kind:"table",sheetId,range,include:"values,formulas",tableMaxRows:12,tableMaxCols:2,maxChars:5000})).ndjson);
console.log((await workbook.inspect({kind:"match",searchTerm:"#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!",options:{useRegex:true,maxResults:300},summary:"final formula error scan"})).ndjson);
await fs.mkdir(previewDir,{recursive:true}); for(const sheet of workbook.worksheets.items){const p=await workbook.render({sheetName:sheet.name,autoCrop:"all",scale:1.25,format:"png"}); await fs.writeFile(`${previewDir}/${sheet.name.replaceAll("/","-")}.png`,new Uint8Array(await p.arrayBuffer()));}
const blob=await SpreadsheetFile.exportXlsx(workbook); await blob.save(output); console.log(output);
