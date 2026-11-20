import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const root = "/Users/shuramish/Documents/Harvard/Forcast";
const source = `${root}/CRISP-DM_Tracker.xlsx`;
const output = `${root}/Assignments/5/Sub/SM_CRISP-DM_Tracker_Assignment05.xlsx`;
const previewDir = `${root}/Assignments/5/work/tracker_preview`;

const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(source));
const metadata = [
  ["Assignment 5: Sales Forecasting and Marketing Effectiveness"],
  ["October 16, 2026"],
  ["Final"],
  ["Shura Mish"],
];
for (const sheet of workbook.worksheets.items) {
  if (sheet.name !== "Read Me") sheet.getRange("B1:B4").values = metadata;
}

const answers = {
  "Business Understanding": [
    "The assignment predicts daily product sales and evaluates whether branded paid search, non-branded paid search, and TV advertising are effective channels. The required work compares five prescribed static and dynamic models before any extensions.",
    "The primary stakeholders are the student and instructor. A marketing manager or budget planner is the practical stakeholder because the model can compare expected sales under planned channel spending.",
    "The goal is to follow the instructor's five-model workflow, identify the most accurate test-period forecast, and determine which channel has the strongest stable conditional association with sales. Further Inspection tests whether richer specifications change the conclusion.",
    "The results support model selection, forecast evaluation, and marketing-plan scenarios. They identify non-branded paid search as the best-supported predictive channel while distinguishing predictive association from causal return on investment.",
    "Success requires the exact train/test dates; all three assigned channels; Models 1-5; actual test-period marketing plans; comparable training and test metrics; channel significance and magnitude; clear leakage assumptions; retained notebook outputs; a summary PDF; and a completed tracker.",
  ],
  "Data Understanding": [
    "The supplied workbook contains 353 consecutive daily observations from April 1, 2016 through March 19, 2017. Variables are date, branded paid-search spend, non-branded paid-search spend, TV spend, and product sales.",
    "The source is the course-provided TVlift.xlsx workbook. Its Description tab defines sb as branded paid search, snb as non-branded paid search, tv as TV advertising, and sales as consumer purchases.",
    "The data contain no missing values, duplicate rows, or date gaps. TV is sparse: it is nonzero on 103 training days and three test days. Channel spending is correlated, especially non-branded search and TV, so isolated coefficient interpretation requires caution.",
    "Limitations include observational rather than randomized spending, a short 19-day test period, sparse TV activity, possible omitted promotions, correlated budgets, unknown spending currency, and the possibility that channel response changes after this campaign window.",
  ],
  "Data Preparation": [
    "The source values are retained in their supplied units. The date is parsed, observations are sorted, day-of-week is derived, and a one-day sales lag is created for the dynamic models. No outliers are removed because large campaign and sales days may be genuine.",
    "The single daily data table is used directly, so no external join is required. Derived day-of-week and lag fields remain aligned by the sorted calendar date.",
    "Training is April 1, 2016 through February 28, 2017 with 334 rows. Testing is March 1-19, 2017 with 19 rows. Required forecasts use actual test-period sb, snb, and tv values, as explicitly permitted by the assignment.",
    "No transformation is imposed on the required five models because the goal is to reproduce the instructor's structures. Standardized coefficients are calculated afterward for channel comparison. Further Inspection separately evaluates regularization and log-adstock transformations.",
    "Day of week is categorical. Models 3-4 include prior-day sales. Further Inspection adds one-day and seven-day channel lags, recursive sales lags, and log-adstock channel features.",
  ],
  "Analysis": [
    "Required Models 1-4 are OLS regressions that progressively add day-of-week seasonality and lagged sales. Model 5 is ARIMAX with all three marketing channels. Further Inspection adds recursive Model 4, Ridge distributed lags, an adstock-log model, and a recursive seasonal-naive benchmark.",
    "The five required methods reproduce the instructor's guidance and separate marketing association, weekly seasonality, sales persistence, and autoregressive errors. HAC standard errors support channel inference. Exploratory methods test fixed-origin validity, multicollinearity, carryover, nonlinear response, and benchmark value.",
    "ARIMAX searches p and q from zero through three by training AIC and selects ARIMAX(3,0,3). Ridge alpha is selected with six-fold time-series cross-validation. Adstock decay combinations of 0, 0.25, 0.50, and 0.75 are compared by training BIC; zero is selected for all channels.",
  ],
  "Evaluation": [
    "A chronological holdout is used. Training metrics are evaluated on a common April 2-February 28 window so lagged and non-lagged models use identical target dates. Model choices use training data only. A seasonal-naive forecast provides a simple benchmark.",
    "Imbalanced classes do not apply because sales is continuous. Sparse TV spending is handled as a data limitation rather than a class-balancing problem; no synthetic spending observations are created.",
    "Models are compared using train RMSE and MAE plus test RMSE, MAE, and bias. Forecast charts show the same 19 actual days. Channel effectiveness uses coefficient direction, HAC p-values and confidence intervals, standardized beta, cross-model stability, and budget scenarios.",
    "Model 5 is the best required forecast with test RMSE 306.88 and MAE 232.73. Models 1-4 have test RMSEs of 317.00, 352.61, 366.81, and 418.68. Non-branded search has standardized beta 0.489 and HAC p=0.0008 in Model 4; branded search and TV are not significant.",
    "Reliability is supported by fixed date boundaries, exact row checks, common evaluation dates, training-only order selection, explicit rolling versus recursive assumptions, HAC inference, time-series cross-validation, benchmarks, retained outputs, and an error-free executed notebook.",
    "Conclusions are triangulated across five required models, coefficient stability, standardized magnitude, a planning scenario, recursive forecasts, Ridge distributed lags, adstock-log modeling, and a seasonal-naive benchmark. No exploratory model beats required Model 5.",
  ],
  "Deployment": [
    "Keep the executed notebook, model-summary PDF, and completed tracker in Assignments/5/Sub. Keep Assignment05_Process_Review.pdf in the Assignment 5 parent folder for private review and audit, not routine submission.",
    "The prototype reads the supplied workbook, validates dates and values, builds all five required models, predicts the stated test period with known marketing plans, compares errors, evaluates channel effectiveness, and runs separately labeled exploratory models.",
    "Testing is complete when every notebook cell executes, exact train/test counts match 334 and 19, saved tables agree with the PDFs and tracker, the workbook has no formula errors, and all PDF and spreadsheet pages render legibly.",
    "Final submission consists of Assignment05.ipynb, Assignment05_Model_Summary.pdf, and SM_CRISP-DM_Tracker_Assignment05.xlsx. The course data remain in the Assignment 5 parent folder and the private process review remains outside Sub.",
  ],
};

for (const [sheetName, rows] of Object.entries(answers)) {
  const sheet = workbook.worksheets.getItem(sheetName);
  const target = sheet.getRangeByIndexes(6, 3, rows.length, 1);
  target.values = rows.map((value) => [value]);
  target.format.wrapText = true;
  sheet.getRangeByIndexes(6, 0, rows.length, 4).format.autofitRows();
}

workbook.recalculate();
const keyChecks = [
  ["Business Understanding", "D7:D11"], ["Data Understanding", "D7:D10"],
  ["Data Preparation", "D7:D11"], ["Analysis", "D7:D9"],
  ["Evaluation", "D7:D12"], ["Deployment", "D7:D10"],
];
for (const [sheetId, range] of keyChecks) {
  const check = await workbook.inspect({kind:"table", sheetId, range, include:"values,formulas", tableMaxRows:12, tableMaxCols:2, maxChars:5000});
  console.log(check.ndjson);
}
const errors = await workbook.inspect({kind:"match", searchTerm:"#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!", options:{useRegex:true,maxResults:300}, summary:"final formula error scan"});
console.log(errors.ndjson);

await fs.mkdir(previewDir, {recursive:true});
for (const sheet of workbook.worksheets.items) {
  const preview = await workbook.render({sheetName:sheet.name, autoCrop:"all", scale:1.25, format:"png"});
  await fs.writeFile(`${previewDir}/${sheet.name.replaceAll("/", "-")}.png`, new Uint8Array(await preview.arrayBuffer()));
}
const blob = await SpreadsheetFile.exportXlsx(workbook);
await blob.save(output);
console.log(output);
