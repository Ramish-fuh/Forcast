import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const root = "/Users/shuramish/Documents/Harvard/Forcast";
const source = `${root}/CRISP-DM_Tracker.xlsx`;
const output = `${root}/Assignments/4/Sub/SM_CRISP-DM_Tracker_Assignment04.xlsx`;
const previewDir = `${root}/Assignments/4/work/tracker_final_preview`;

const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(source));
const metadata = [
  ["Assignment 4: Predicting U.S. Vehicle Sales"],
  ["October 10, 2026"],
  ["Final"],
  ["Shura Mish"],
];

for (const sheet of workbook.worksheets.items) {
  if (sheet.name !== "Read Me") sheet.getRange("B1:B4").values = metadata;
}

const answers = {
  "Business Understanding": [
    "The assignment forecasts quarterly U.S. vehicle sales for 2024Q3 through 2025Q2 using information available through 2024Q2. The required analysis uses all six assigned predictors in structural OLS and dynamic regression and compares those models with reduced-form ARMA.",
    "The primary stakeholders are the student and instructor. The analysis is also relevant to vehicle-industry planners, economic forecasters, and reviewers who need transparent real-time forecast assumptions.",
    "The goal is to follow the instructor's complete variable and model guidance first, determine which of the required structural, reduced-form, and dynamic specifications performs best, and then evaluate clearly separated exploratory refinements.",
    "The results identify the most accurate valid real-time model, quantify errors in vehicles per quarter, show which predictors remain statistically significant, and separate model error from explanatory-variable forecast error.",
    "Success requires all assigned predictors to appear in the required models; reproducible FRED retrieval; visible stationarity tests; ARMA forecasts for every assigned predictor; completed Parts A-C without test leakage; vehicle-count errors; clearly labeled Further Inspection; and submission-ready files.",
  ],
  "Data Understanding": [
    "The analysis uses seven economic time series: total vehicle sales, payroll employment, the federal funds rate, unemployment, the NASDAQ Composite, a U.S. house-price index, and the gasoline CPI. Original frequencies are daily, monthly, or quarterly; the common analysis frequency is quarterly.",
    "All series were retrieved through the FRED API from the Federal Reserve Bank of St. Louis. The exact identifiers are TOTALSA, PAYEMS, DFF, UNRATE, NASDAQCOM, USSTHPI, and CUSR0000SETB01.",
    "Each series was checked after quarterly aggregation. The analysis uses the complete common range from 1976Q2 through 2025Q2, so no model values are imputed. One initial difference is naturally missing after transformation and is dropped.",
    "Limitations include data revisions, mixed-frequency aggregation, only four test quarters, the COVID-era structural break, omitted macroeconomic variables, coefficient instability, and the fact that predictive associations do not establish causality.",
  ],
  "Data Preparation": [
    "Daily and monthly observations were averaged within calendar quarters; the quarterly house-price series remains unchanged under this rule. Positive level variables were log-differenced, and interest and unemployment rates were first-differenced. Extreme observed values were retained because they represent real economic shocks.",
    "Each FRED series was converted to a quarterly PeriodIndex and joined by quarter. The complete common sample ensures every model row has the same time reference and all required variables.",
    "The training sample is 1976Q2 through 2024Q2. The untouched test sample is 2024Q3 through 2025Q2. Test-period predictor values are not used in valid structural or ARDL forecasts; they are forecast from the training sample.",
    "Log differences are used for vehicle sales, payrolls, NASDAQ, house prices, and gasoline CPI. First differences are used for the federal funds and unemployment rates. ADF and KPSS tests are shown before and after transformation.",
    "No categorical variables are present. Dynamic interactions enter through lagged sales growth and current or lagged predictors in the ARDL search. OLS does not add unspecified interactions, which keeps coefficient interpretation clear.",
  ],
  "Analysis": [
    "Required Part A estimates structural OLS with all six assigned predictors and forecasts every predictor individually with ARMA. Part B runs ARMA on stationary vehicle-sales growth. Part C implements one lag of sales growth plus all six current predictors. Further Inspection then evaluates backward selection, tuned ARDL, seasonal-naive, known-input, and monthly models.",
    "The required specifications directly follow the assignment: OLS provides interpretable macroeconomic associations, ARMA tests sales history alone and supplies real-time predictor paths, and the dynamic regression combines all assigned predictors with sales persistence. Exploratory models test parsimony and sensitivity only after the required work.",
    "Required predictor and sales ARMA orders search p and q from 0 to 3 by AIC. Part C fixes one sales lag and current assigned predictors as instructed. Further Inspection removes the largest HAC p-value above 0.10 and separately searches one to four sales lags and zero to two predictor lags by BIC.",
  ],
  "Evaluation": [
    "A strict chronological holdout is used, and every valid forecast is generated from data available through 2024Q2. Model orders and variables are selected only on training observations. The seasonal-naive benchmark provides an additional overfitting check.",
    "Imbalanced classes are not applicable because vehicle sales are continuous. Error is evaluated in both the FRED SAAR unit and approximate vehicles sold per quarter so the magnitude remains interpretable.",
    "The three required forecasts are compared first with actual 2024Q3-2025Q2 values using a common plot, signed quarterly-error chart, RMSE, MAE, mean absolute quarterly vehicle error, and bias. Part A and Part C coefficients use HAC standard errors and significance stars. Exploratory metrics are reported separately.",
    "Among required models, Part A structural OLS performed best: RMSE 0.555 million vehicles SAAR and mean absolute error 123,760 vehicles per quarter. Part B ARMA achieved 0.584 and Part C dynamic regression achieved 0.611. Further Inspection's selected structural model improved RMSE to 0.537.",
    "Reliability is supported by fixed date boundaries, explicit transformations, two stationarity tests, printed selection paths, grid-search tables, retained outputs, and error-free notebook execution. Generalizability remains limited by the four-quarter test period and future structural change.",
    "Required conclusions are triangulated across full structural OLS, direct ARMA, and the specified one-lag dynamic regression. Further Inspection adds selected OLS, tuned ARDL, seasonal-naive, known-input, and monthly sensitivity results without replacing the assignment models.",
  ],
  "Deployment": [
    "Keep the executed notebook, one-page executive-summary PDF, and completed CRISP-DM tracker in Assignments/4/Sub. Keep Assignment04_Process_Review.pdf in the Assignment 4 parent folder for private review, not submission.",
    "The completed prototype retrieves and validates the FRED data, transforms the series, estimates the all-variable required models, forecasts every assigned explanatory variable, compares predictions with actual values, and then performs separately labeled exploratory analyses.",
    "Testing is complete: the notebook executes without cell errors, uses the stated train/test boundaries, retains all charts and tables, saves consistent forecast metrics, and the PDF and tracker have been rendered for visual review.",
    "Final deployment consists of Assignment04.ipynb, Assignment04_Executive_Summary.pdf, and SM_CRISP-DM_Tracker_Assignment04.xlsx. The FRED API key is not stored in any submitted file.",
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
  ["Business Understanding", "D7:D11"],
  ["Data Understanding", "D7:D10"],
  ["Data Preparation", "D7:D11"],
  ["Analysis", "D7:D9"],
  ["Evaluation", "D7:D12"],
  ["Deployment", "D7:D10"],
];
for (const [sheetId, range] of keyChecks) {
  const check = await workbook.inspect({ kind: "table", sheetId, range, include: "values,formulas", tableMaxRows: 12, tableMaxCols: 2, maxChars: 5000 });
  console.log(check.ndjson);
}

const errors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!",
  options: { useRegex: true, maxResults: 300 },
  summary: "final formula error scan",
});
console.log(errors.ndjson);

await fs.mkdir(previewDir, { recursive: true });
for (const sheet of workbook.worksheets.items) {
  const preview = await workbook.render({ sheetName: sheet.name, autoCrop: "all", scale: 1.25, format: "png" });
  await fs.writeFile(`${previewDir}/${sheet.name.replaceAll("/", "-")}.png`, new Uint8Array(await preview.arrayBuffer()));
}

const blob = await SpreadsheetFile.exportXlsx(workbook);
await blob.save(output);
console.log(output);
