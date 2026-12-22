import fs from "node:fs/promises";
import { FileBlob, SpreadsheetFile } from "@oai/artifact-tool";

const root = "/Users/shuramish/Documents/Harvard/Forcast";
const source = process.argv[2] || `${root}/CRISP-DM_Tracker.xlsx`;
const outDir = `${root}/Assignments/4/work/tracker_preview`;
await fs.mkdir(outDir, { recursive: true });

const workbook = await SpreadsheetFile.importXlsx(await FileBlob.load(source));
const sheets = await workbook.inspect({ kind: "sheet", include: "id,name", maxChars: 6000 });
console.log(sheets.ndjson);

for (const sheet of workbook.worksheets.items) {
  const used = sheet.getUsedRange();
  const region = await workbook.inspect({
    kind: "table",
    sheetId: sheet.name,
    range: used.address,
    include: "values,formulas",
    tableMaxRows: 80,
    tableMaxCols: 8,
    maxChars: 16000,
  });
  console.log(`SHEET ${sheet.name} ${used.address}`);
  console.log(region.ndjson);
  const preview = await workbook.render({ sheetName: sheet.name, autoCrop: "all", scale: 1.25, format: "png" });
  await fs.writeFile(`${outDir}/${sheet.name.replaceAll("/", "-")}.png`, new Uint8Array(await preview.arrayBuffer()));
}
