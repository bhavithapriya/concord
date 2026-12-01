const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");
const ts = require("typescript");

function loadTs(relPath) {
  const sourcePath = path.join(__dirname, "..", relPath);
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
      require: (id) => (id === "lucide-react" ? new Proxy({}, { get: () => () => null }) : {}),
    },
    { filename: sourcePath }
  );
  return module.exports;
}

test("Watermark component is disabled and no diagonal watermark SVG remains", () => {
  const dialogs = fs.readFileSync(path.join(__dirname, "..", "components", "security", "Dialogs.tsx"), "utf8");
  assert.equal(dialogs.includes("CONCORD demo"), false);
  assert.equal(dialogs.includes("rotate(-20"), false);
  assert.match(dialogs, /export function Watermark\(\)\s*\{\s*return null;/);
});

test("Sidebar navigation renames Documentation to About and RBAC allows /about for all roles", () => {
  const { NAV } = loadTs("lib/nav.ts");
  const labels = NAV.flatMap((g) => g.items.map((i) => i.label));
  const hrefs = NAV.flatMap((g) => g.items.map((i) => i.href));
  assert.equal(labels.includes("Documentation"), false);
  assert.equal(labels.includes("About"), true);
  assert.equal(hrefs.includes("/about"), true);

  const { ALL_ROLES, canAccessRoute } = loadTs("lib/rbac.ts");
  for (const role of ALL_ROLES) {
    assert.equal(canAccessRoute(role, "/about"), true);
  }
});

test("Global stylesheet respects prefers-reduced-motion", () => {
  const css = fs.readFileSync(path.join(__dirname, "..", "app", "globals.css"), "utf8");
  assert.match(css, /prefers-reduced-motion:\s*reduce/);
});
