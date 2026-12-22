import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const path = "/Users/shuramish/Documents/Harvard/Forcast/Assignments/4/Sub/SM_CRISP-DM_Tracker_Assignment04.xlsx";
const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(path));
const checks = {
  "Business Understanding": "D7:D11",
  "Data Understanding": "D7:D10",
  "Data Preparation": "D7:D11",
  "Analysis": "D7:D9",
  "Evaluation": "D7:D12",
  "Deployment": "D7:D10",
};
for (const [sheetName, range] of Object.entries(checks)) {
  const values = workbook.worksheets.getItem(sheetName).getRange(range).values.flat();
  if (values.some((value) => !value || String(value).trim() === "")) throw new Error(`${sheetName} contains a blank required answer.`);
  console.log(`${sheetName}: ${values.length} answers verified`);
}
const errors = await workbook.inspect({
  kind: "match",
  searchTerm: "#REF!|#DIV/0!|#VALUE!|#NAME\\?|#N/A|#NUM!|#NULL!|#SPILL!|#CALC!",
  options: { useRegex: true, maxResults: 300 },
  summary: "saved workbook formula error scan",
});
console.log(errors.ndjson);
