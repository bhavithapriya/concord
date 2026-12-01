const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");
const ts = require("typescript");

function loadMask() {
  const sourcePath = path.join(__dirname, "..", "lib", "mask.ts");
  const source = fs.readFileSync(sourcePath, "utf8");
  const compiled = ts.transpileModule(source, {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
  }).outputText;
  const module = { exports: {} };
  vm.runInNewContext(compiled, { module, exports: module.exports, require: () => ({}) }, { filename: sourcePath });
  return module.exports;
}

test("maskDob safely handles null, undefined, empty, and valid formats", () => {
  const { maskDob } = loadMask();
  assert.equal(maskDob(null), "—");
  assert.equal(maskDob(undefined), "—");
  assert.equal(maskDob(""), "—");
  assert.equal(maskDob("   "), "—");
  assert.equal(maskDob("1989-01-25"), "1989-••-••");
  assert.equal(maskDob("25/01/1989"), "••/••/1989");
});

test("maskName safely handles null, undefined, empty, and valid names", () => {
  const { maskName } = loadMask();
  assert.equal(maskName(null), "—");
  assert.equal(maskName(undefined), "—");
  assert.equal(maskName(""), "—");
  assert.equal(maskName("Falak Puri"), "F•••• P•••");
});

test("maskPhone safely handles null, undefined, empty, and valid phones", () => {
  const { maskPhone } = loadMask();
  assert.equal(maskPhone(null), "—");
  assert.equal(maskPhone(undefined), "—");
  assert.equal(maskPhone(""), "—");
  assert.equal(maskPhone("Not recorded"), "Not recorded");
  assert.equal(maskPhone("9848010001"), "•••••••001");
});

test("maskAddress safely handles null, undefined, empty, and valid addresses", () => {
  const { maskAddress } = loadMask();
  assert.equal(maskAddress(null), "—");
  assert.equal(maskAddress(undefined), "—");
  assert.equal(maskAddress(""), "—");
  assert.equal(maskAddress("136 Mittal Chowk"), "••• •••••• Chowk");
});

test("maskField safely handles null/undefined and delegates valid values", () => {
  const { maskField } = loadMask();
  assert.equal(maskField("Date of birth", null), "—");
  assert.equal(maskField("Name", undefined), "—");
  assert.equal(maskField("Phone", ""), "—");
  assert.equal(maskField("Address", null), "—");
  assert.equal(maskField("Date of birth", "1990-05-12"), "1990-••-••");
});
