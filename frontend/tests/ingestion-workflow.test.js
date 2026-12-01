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
  vm.runInNewContext(
    compiled,
    {
      module,
      exports: module.exports,
      require: () => ({}),
    },
    { filename: sourcePath }
  );
  return module.exports;
}

test("CSV file selection parses rows and passes validation when all required fields are valid", async () => {
  const { parseFile, guessMap, validateDatasetForIngestion } = loadIngest();
  const csv = "patient_id,full_name,dob,sex,phone\nA-101,Anika Rao,1990-05-12,F,9848010001\nA-102,Liam Chen,1985-11-03,M,9848010002\n";
  const file = new File([csv], "hospital_a.csv", { type: "text/csv" });

  const { rows, format } = await parseFile(file);
  assert.equal(format, "CSV");
  assert.equal(rows.length, 2);

  const cols = Object.keys(rows[0]);
  const outcome = validateDatasetForIngestion({
    id: "ds1",
    name: file.name,
    format,
    size: file.size,
    hospital: "Hospital A",
    rows,
    cols,
    map: guessMap(cols),
    addedAt: "10:00",
    status: "Uploaded",
  });

  assert.equal(outcome.passed, true);
  assert.equal(outcome.status, "passed");
  assert.equal(outcome.validCount, 2);
  assert.equal(outcome.errorCount, 0);
});

test("JSON file selection parses Hospital B records and passes validation with warnings for missing optional fields", async () => {
  const { parseFile, guessMap, validateDatasetForIngestion } = loadIngest();
  const json = JSON.stringify([
    { patient_id: "B-201", patient_name: "Priya Nair", birth_date: "1992-08-21", gender: "female" },
  ]);
  const file = new File([json], "hospital_b.json", { type: "application/json" });

  const { rows, format } = await parseFile(file);
  assert.equal(format, "JSON");
  assert.equal(rows.length, 1);

  const cols = Object.keys(rows[0]);
  const outcome = validateDatasetForIngestion({
    id: "ds2",
    name: file.name,
    format,
    size: file.size,
    hospital: "Hospital B",
    rows,
    cols,
    map: guessMap(cols),
    addedAt: "10:01",
    status: "Uploaded",
  });

  assert.equal(outcome.passed, true);
  assert.equal(outcome.status, "passed_with_warnings");
  assert.equal(outcome.validCount, 1);
  assert.equal(outcome.warningCount, 1);
  assert.equal(outcome.errorCount, 0);
});

test("Failed validation (sample data with invalid/duplicate records or missing mapping) blocks confirmation", () => {
  const { sampleRows, guessMap, validateDatasetForIngestion } = loadIngest();
  const rows = sampleRows();
  const cols = Object.keys(rows[0]);

  const sampleOutcome = validateDatasetForIngestion({
    id: "ds3",
    name: "sample_hospital_a_adt.csv",
    format: "CSV",
    size: 0,
    hospital: "Hospital A",
    rows,
    cols,
    map: guessMap(cols),
    addedAt: "10:02",
    status: "Uploaded",
  });

  assert.equal(sampleOutcome.passed, false);
  assert.equal(sampleOutcome.status, "failed");
  assert.equal(sampleOutcome.errorCount, 3);

  const unmappedOutcome = validateDatasetForIngestion({
    id: "ds4",
    name: "unmapped.csv",
    format: "CSV",
    size: 100,
    hospital: "Hospital A",
    rows: [{ col1: "1" }],
    cols: ["col1"],
    map: { id: "", name: "", dob: "", sex: "", phone: "" },
    addedAt: "10:03",
    status: "Uploaded",
  });

  assert.equal(unmappedOutcome.passed, false);
  assert.equal(unmappedOutcome.status, "failed");
  assert.match(unmappedOutcome.mappingError, /Map Source ID, Name and Date of birth/);
});

test("Ingestion page uses single Add Dataset action that validates locally before calling backend API", () => {
  const pageSrc = fs.readFileSync(
    path.join(__dirname, "..", "app", "(app)", "ingestion", "page.tsx"),
    "utf8"
  );

  // Selection only stages locally and never calls api.ingestDataset or addDataset
  const selectMatch = pageSrc.match(/const handleSelectFile = async[\s\S]*?finally\s*\{[\s\S]*?\}\s*\};/);
  assert.ok(selectMatch, "handleSelectFile should exist");
  assert.equal(selectMatch[0].includes("ingestDataset"), false);
  assert.equal(selectMatch[0].includes("addDataset("), false);
  assert.equal(selectMatch[0].includes("setStaged("), true);

  // Separate Validate File button removed; single Add Dataset button remains
  assert.equal(pageSrc.includes(">Validate File<"), false);
  assert.equal(pageSrc.includes("Add Dataset"), true);
  assert.equal(pageSrc.includes("if (!outcome.passed)"), true);
  assert.equal(pageSrc.includes("submittingRef.current"), true);
  assert.equal(pageSrc.includes("Replace"), true);
  assert.equal(pageSrc.includes("Remove"), true);
  assert.equal(pageSrc.includes("api.getDashboardSummary()"), true);
});


test("Hospital A encounter-level CSV groups multiple encounters per patient without duplicate Source ID errors", async () => {
  const { parseFile, guessMap, isEncounterLevelDataset, validateDatasetForIngestion } = loadIngest();
  const csv = [
    "Patient_ID,First_Name,Last_Name,DOB,Gender,Phone,Encounter_ID,Diagnosis",
    "HOSP-A-001,Falak,Puri,25/01/1989,F,7201859626,HOSP-A-001-E1,Dizziness",
    "HOSP-A-002,Partu,Balakrishnan,,M,9848010002,HOSP-A-002-E1,IBS",
    "HOSP-A-002,Parto,Balakrishnan,,M,9848010002,HOSP-A-002-E2,Headache",
    "HOSP-A-002,Parta,Balakrishnan,,M,9848010002,HOSP-A-002-E3,IBS",
  ].join("\n");
  const file = new File([csv], "hospital_a.csv", { type: "text/csv" });
  const { rows, format } = await parseFile(file);
  const cols = Object.keys(rows[0]);
  const dataset = {
    id: "ds-enc",
    name: file.name,
    format,
    size: file.size,
    hospital: "Hospital A",
    rows,
    cols,
    map: guessMap(cols),
    addedAt: "10:05",
    status: "Uploaded",
  };

  assert.equal(isEncounterLevelDataset(dataset), true);
  const outcome = validateDatasetForIngestion(dataset);

  assert.equal(outcome.passed, true);
  assert.equal(outcome.status, "passed_with_warnings");
  assert.equal(outcome.validCount, 2);
  assert.equal(outcome.errorCount, 0);
  assert.ok(outcome.warnings.some((w) => /Conflicting name across encounters/.test(w.msg)));
  assert.ok(outcome.warnings.some((w) => /Date of birth is missing for patient HOSP-A-002/.test(w.msg)));
});

test("Hospital A encounter-level CSV rejects duplicate (Patient_ID, Encounter_ID) pairs", async () => {
  const { parseFile, guessMap, validateDatasetForIngestion } = loadIngest();
  const csv = [
    "Patient_ID,First_Name,Last_Name,DOB,Gender,Phone,Encounter_ID",
    "HOSP-A-001,Falak,Puri,25/01/1989,F,7201859626,HOSP-A-001-E1",
    "HOSP-A-001,Falak,Puri,25/01/1989,F,7201859626,HOSP-A-001-E1",
  ].join("\n");
  const file = new File([csv], "dup_encounter.csv", { type: "text/csv" });
  const { rows, format } = await parseFile(file);
  const cols = Object.keys(rows[0]);
  const outcome = validateDatasetForIngestion({
    id: "ds-dup-enc",
    name: file.name,
    format,
    size: file.size,
    hospital: "Hospital A",
    rows,
    cols,
    map: guessMap(cols),
    addedAt: "10:06",
    status: "Uploaded",
  });

  assert.equal(outcome.passed, false);
  assert.equal(outcome.status, "failed");
  assert.equal(outcome.errorCount, 1);
  assert.match(outcome.errors[0].msg, /Duplicate Encounter ID HOSP-A-001-E1/);
});

test("Actual data/synthetic/hospital_a.csv passes encounter-level pre-validation with 480 unique patients", async () => {
  const { parseFile, guessMap, validateDatasetForIngestion } = loadIngest();
  const csvText = fs.readFileSync(
    path.join(__dirname, "..", "..", "data", "synthetic", "hospital_a.csv"),
    "utf8"
  );
  const file = new File([csvText], "hospital_a.csv", { type: "text/csv" });
  const { rows, format } = await parseFile(file);
  assert.equal(rows.length, 916);

  const cols = Object.keys(rows[0]);
  const outcome = validateDatasetForIngestion({
    id: "ds-real-hosp-a",
    name: file.name,
    format,
    size: file.size,
    hospital: "Hospital A",
    rows,
    cols,
    map: guessMap(cols),
    addedAt: "10:07",
    status: "Uploaded",
  });

  assert.equal(outcome.passed, true);
  assert.equal(outcome.validCount, 480);
  assert.equal(outcome.errorCount, 0);
});
