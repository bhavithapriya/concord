const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");
const ts = require("typescript");

function loadRbac() {
  const sourcePath = path.join(__dirname, "..", "lib", "rbac.ts");
  const source = fs.readFileSync(sourcePath, "utf8");
  const compiled = ts.transpileModule(source, {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
  }).outputText;
  const module = { exports: {} };
  vm.runInNewContext(compiled, { module, exports: module.exports }, { filename: sourcePath });
  return module.exports;
}

test("Administrator has access to all operational, clinical, and admin routes", () => {
  const { canAccessRoute } = loadRbac();
  for (const route of ["/overview", "/ingestion", "/review", "/audit", "/security", "/settings", "/hospitals"]) {
    assert.equal(canAccessRoute("Administrator", route), true);
  }
});

test("Clinical Reviewer can access clinical review routes but is blocked from admin/ingestion routes", () => {
  const { canAccessRoute } = loadRbac();
  assert.equal(canAccessRoute("Clinical Reviewer", "/overview"), true);
  assert.equal(canAccessRoute("Clinical Reviewer", "/review"), true);
  assert.equal(canAccessRoute("Clinical Reviewer", "/resolution"), true);
  assert.equal(canAccessRoute("Clinical Reviewer", "/patients"), true);
  assert.equal(canAccessRoute("Clinical Reviewer", "/settings"), false);
  assert.equal(canAccessRoute("Clinical Reviewer", "/audit"), false);
  assert.equal(canAccessRoute("Clinical Reviewer", "/ingestion"), false);
});

test("Interoperability Operator can access ingestion and FHIR routes but not review or audit", () => {
  const { canAccessRoute } = loadRbac();
  assert.equal(canAccessRoute("Interoperability Operator", "/ingestion"), true);
  assert.equal(canAccessRoute("Interoperability Operator", "/fhir/transformation"), true);
  assert.equal(canAccessRoute("Interoperability Operator", "/fhir/exchange"), true);
  assert.equal(canAccessRoute("Interoperability Operator", "/review"), false);
  assert.equal(canAccessRoute("Interoperability Operator", "/audit"), false);
  assert.equal(canAccessRoute("Interoperability Operator", "/settings"), false);
});

test("Auditor has read-only audit/analytics/security access and cannot mutate review or ingestion", () => {
  const { canAccessRoute } = loadRbac();
  assert.equal(canAccessRoute("Auditor", "/audit"), true);
  assert.equal(canAccessRoute("Auditor", "/security"), true);
  assert.equal(canAccessRoute("Auditor", "/analytics"), true);
  assert.equal(canAccessRoute("Auditor", "/review"), false);
  assert.equal(canAccessRoute("Auditor", "/ingestion"), false);
  assert.equal(canAccessRoute("Auditor", "/settings"), false);
});
