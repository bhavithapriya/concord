const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");
const ts = require("typescript");

function loadIngest() {
  const sourcePath = path.join(__dirname, "..", "lib", "ingest.ts");
  const source = fs.readFileSync(sourcePath, "utf8");
  const compiled = ts.transpileModule(source, {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
  }).outputText;
  const module = { exports: {} };
  vm.runInNewContext(compiled, { module, exports: module.exports, require: () => ({}) }, { filename: sourcePath });
  return module.exports;
}

const fixturesDir = path.join(__dirname, "..", "..", "tests", "fixtures", "synthetic_matching");

test("Hospital A synthetic CSV passes local ingestion validation with 100 unique HOSP-A-xxx IDs", async () => {
  const { parseFile, guessMap, validateDatasetForIngestion } = loadIngest();
  const csvPath = path.join(fixturesDir, "hospital_a_synthetic.csv");
  const buf = fs.readFileSync(csvPath);
  const file = new File([buf], "hospital_a_synthetic.csv", { type: "text/csv" });

  const { rows, format } = await parseFile(file);
  assert.equal(format, "CSV");
  assert.equal(rows.length, 100);

  const ids = rows.map((r) => r.Patient_ID);
  assert.equal(new Set(ids).size, 100);
  for (const id of ids) assert.match(id, /^HOSP-A-\d{3}$/);

  const cols = Object.keys(rows[0]);
  const outcome = validateDatasetForIngestion({
    id: "syn-a",
    name: file.name,
    format,
    size: file.size,
    hospital: "Hospital A",
    rows,
    cols,
    map: guessMap(cols),
    addedAt: "21:36",
    status: "Uploaded",
  });

  assert.equal(outcome.passed, true);
  assert.equal(outcome.validCount, 100);
  assert.equal(outcome.errorCount, 0);
  assert.equal(outcome.warningCount, 0);
});

test("Hospital B synthetic JSON passes local ingestion validation with 100 unique HOSP-B-xxx IDs", async () => {
  const { parseFile, guessMap, validateDatasetForIngestion } = loadIngest();
  const jsonPath = path.join(fixturesDir, "hospital_b_synthetic.json");
  const buf = fs.readFileSync(jsonPath);
  const file = new File([buf], "hospital_b_synthetic.json", { type: "application/json" });

  const { rows, format } = await parseFile(file);
  assert.equal(format, "JSON");
  assert.equal(rows.length, 100);

  const ids = rows.map((r) => r.MRN);
  assert.equal(new Set(ids).size, 100);
  for (const id of ids) assert.match(id, /^HOSP-B-\d{3}$/);

  const cols = Object.keys(rows[0]);
  const outcome = validateDatasetForIngestion({
    id: "syn-b",
    name: file.name,
    format,
    size: file.size,
    hospital: "Hospital B",
    rows,
    cols,
    map: guessMap(cols),
    addedAt: "21:36",
    status: "Uploaded",
  });

  assert.equal(outcome.passed, true);
  assert.equal(outcome.validCount, 100);
  assert.equal(outcome.errorCount, 0);
  // 14 records have intentionally missing phone numbers (8 missing_phone + 6 incomplete_demographics)
  assert.equal(outcome.warningCount, 14);
});
