const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");

const rootPageSrc = fs.readFileSync(path.join(__dirname, "..", "app", "page.tsx"), "utf8");
const appLayoutSrc = fs.readFileSync(path.join(__dirname, "..", "app", "(app)", "layout.tsx"), "utf8");
const loginPageSrc = fs.readFileSync(path.join(__dirname, "..", "app", "login", "page.tsx"), "utf8");
const storeSrc = fs.readFileSync(path.join(__dirname, "..", "lib", "store.tsx"), "utf8");

test("Root / route redirects to /login instead of /overview", () => {
  assert.match(rootPageSrc, /redirect\(["']\/login["']\)/);
  assert.equal(rootPageSrc.includes("/overview"), false);
});

test("Protected (app) layout blocks unauthenticated access and redirects to /login", () => {
  assert.match(appLayoutSrc, /if\s*\(authReady && !user\)\s*router\.replace\(["']\/login["']\)/);
  assert.match(appLayoutSrc, /if\s*\(!authReady \|\| !user\)\s*return/);
});

test("Login page redirects already-authenticated users to /overview", () => {
  assert.match(loginPageSrc, /if\s*\(authReady && user\)\s*router\.replace\(["']\/overview["']\)/);
});

test("Auth store validates saved tokens via getCurrentUser, blocks inactive users, and clears invalid tokens", () => {
  assert.equal(storeSrc.includes("getCurrentUser()"), true);
  assert.equal(storeSrc.includes("if (authUser.is_active === false)"), true);
  assert.match(storeSrc, /\.catch\([\s\S]*?logout\(\);\s*setUser\(null\);/);
  assert.match(storeSrc, /const doSignOut = useCallback\(\(\) => \{\s*logout\(\);/);
});
