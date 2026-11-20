import fs from "node:fs/promises";
import {FileBlob,SpreadsheetFile} from "@oai/artifact-tool";
const root="/Users/shuramish/Documents/Harvard/Forcast";
const output=`${root}/Assignments/10/Sub/SM_CRISP-DM_Tracker_Assignment10.xlsx`;
const previewDir=`${root}/Assignments/10/work/tracker_preview`;
const wb=await SpreadsheetFile.importXlsx(await FileBlob.load(`${root}/CRISP-DM_Tracker.xlsx`));
const metadata=[["Assignment 10: Cointegration and Error Correction"],["November 15, 2026"],["Final"],["Shura Mish"]];
for(const sh of wb.worksheets.items) if(sh.name!=="Read Me") sh.getRange("B1:B4").values=metadata;
const names={"Business Understanding":"Business Understanding","Data Understanding":"Data Understanding","Data Preparation":"Data Preparation","Analysis":"Modeling","Evaluation":"Evaluation","Deployment":"Deployment"};
for(const [sh,n] of Object.entries(names)) wb.worksheets.getItem(sh).getRange("B5").values=[[n]];
const a={
"Business Understanding":[
"I test whether the 30-year mortgage rate and 10-year Treasury rate share a stable long-run relationship and determine which rate adjusts when their spread departs from equilibrium.",
"My primary stakeholders are my instructor and me. Mortgage analysts, lenders, and interest-rate forecasters are practical stakeholders because the spread links benchmark yields to consumer borrowing costs.",
"My goals are to create monthly series beginning in April 1971, calculate m30 minus t10, classify m30, t10, and the spread with ADF and DF-GLS, and test the error-correction loading in both VECM equations.",
"I use the results to distinguish long-run equilibrium from short-run movement and to determine whether mortgage rates, Treasury rates, or both correct deviations from the equilibrium spread.",
"I consider the work successful when every required test and equation is reported, lag selection is transparent, all notebook outputs reproduce, and additional analysis is clearly separated from the assignment answer."],
"Data Understanding":[
"I use 667 complete monthly observations from April 1971 through October 2026. The source series are FRED MORTGAGE30US and DGS10; the first is weekly and the second is daily before monthly conversion.",
"Federal Reserve Economic Data supplies both interest-rate series. Assignment10.pdf defines the required monthly start, spread, tests, and VECM question.",
"I verify dates, missing values, original frequencies, the common monthly window, and the exclusion of the incomplete current month. I inspect the rates and spread graphically before testing.",
"Monthly conversion discards within-month detail, current-vintage data can be revised, and monetary-policy or mortgage-market structural changes can alter the equilibrium spread and adjustment speed."],
"Data Preparation":[
"I convert each nonmissing FRED series to month-end frequency, merge the common observations, begin in April 1971, and exclude November 2026 because it is incomplete.",
"I calculate ec as m30 minus t10, calculate first differences for both rates, and create lagged spread and lagged rate-change variables for both VECM equations.",
"I select one through twelve lags using combined AIC and retain two lags of short-run changes. For forecast evaluation, I select lag length using data through December 2014 and then use expanding one-step predictions.",
"I retain rates in percentage points so the loading has a direct interpretation. A one-point excess spread maps into the next month's predicted rate adjustment.",
"No categorical variables require encoding. Deterministic terms differ by test: trends for levels and constants for the spread and first differences."],
"Analysis":[
"I run ADF and DF-GLS tests on m30, t10, ec, and both first differences. I estimate Delta m30 and Delta t10 equations with the lagged spread and two lags of both changes.",
"The unit-root tests establish integration order and spread stationarity. The VECM estimates short-run dynamics and the speed at which each rate responds to disequilibrium.",
"My Further Inspection adds a Johansen trace test, repeats the analysis with monthly averages, and compares expanding ECM forecasts with random-walk benchmarks beginning in January 2015."],
"Evaluation":[
"I use the full completed-month sample for inference and a chronological post-2014 period for forecast evaluation. No future target value enters the expanding forecast estimation window.",
"Class imbalance is not applicable because the variables are continuous. All stationarity tests use the same aligned monthly series and both VECM equations use the same observations and predictors.",
"I compare test statistics with 5% critical values, report loading estimates and p-values, use trace statistics for rank, and compare forecast RMSE against a random walk.",
"Both tests fail to reject a unit root for m30 and t10 levels but reject for their first differences and the spread. This supports two I(1) rates with a stationary cointegrating combination.",
"The mortgage loading is -0.0745 with p below 0.001. The Treasury loading is 0.0178 with p 0.500. Mortgage rates adjust toward equilibrium; Treasury rates do not show significant error correction.",
"Johansen evidence supports rank one and monthly averages preserve the conclusion. The ECM does not beat the random walk in recent one-step forecasts, so I separate economic interpretation from forecasting performance."],
"Deployment":[
"I keep the executed notebook, summary PDF, and completed tracker in Assignments/10/Sub. I keep Assignment10_Process_Review.pdf in the Assignment 10 parent folder for my own review.",
"My notebook calls the reproducible R analysis, displays every required test and model result, creates all figures, and retains the additional robustness and forecast outputs.",
"I consider testing complete when the date range reconciles, every ADF and DF-GLS decision is reported, both adjustment equations reproduce, the Johansen rank is consistent, and all deliverables pass visual checks.",
"My submission files are Assignment10.ipynb, Assignment10_Model_Summary.pdf, and SM_CRISP-DM_Tracker_Assignment10.xlsx. I do not store credentials in any deliverable." ]};
for(const [name,rows] of Object.entries(a)){const sh=wb.worksheets.getItem(name);const r=sh.getRangeByIndexes(6,3,rows.length,1);r.values=rows.map(x=>[x]);r.format.wrapText=true;sh.getRangeByIndexes(6,0,rows.length,4).format.autofitRows();}
wb.recalculate();
for(const [sheetId,range] of [["Business Understanding","D7:D11"],["Data Understanding","D7:D10"],["Data Preparation","D7:D11"],["Analysis","D7:D9"],["Evaluation","D7:D12"],["Deployment","D7:D10"]]) console.log((await wb.inspect({kind:"table",sheetId,range,include:"values,formulas",tableMaxRows:12,tableMaxCols:2,maxChars:4500})).ndjson);
console.log((await wb.inspect({kind:"match",searchTerm:"#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!",options:{useRegex:true,maxResults:300},summary:"final formula error scan"})).ndjson);
await fs.mkdir(previewDir,{recursive:true});for(const sh of wb.worksheets.items){const img=await wb.render({sheetName:sh.name,autoCrop:"all",scale:1.1,format:"png"});await fs.writeFile(`${previewDir}/${sh.name.replaceAll("/","-")}.png`,new Uint8Array(await img.arrayBuffer()));}
const blob=await SpreadsheetFile.exportXlsx(wb);await blob.save(output);console.log(output);
