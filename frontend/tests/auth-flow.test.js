const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");

const rootPageSrc = fs.readFileSync(path.join(__dirname, "..", "app", "page.tsx"), "utf8");
const appLayoutSrc = fs.readFileSync(path.join(__dirname, "..", "app", "(app)", "layout.tsx"), "utf8");
const loginPageSrc = fs.readFileSync(path.join(__dirname, "..", "app", "login", "page.tsx"), "utf8");
const storeSrc = fs.readFileSync(path.join(__dirname, "..", "lib", "store.tsx"), "utf8");

test("Root / route renders the Landing Page with /login entry and does not auto-redirect to /overview", () => {
  assert.match(rootPageSrc, /export default function LandingPage/);
  assert.match(rootPageSrc, /href=["']\/login["']/);
  assert.doesNotMatch(rootPageSrc, /redirect\(["']\/overview["']\)/);
});

test("Protected (app) layout blocks unauthenticated access and redirects to /login", () => {
  assert.match(appLayoutSrc, /if\s*\(authReady && !user\)\s*router\.replace\(["']\/login["']\)/);
  assert.match(appLayoutSrc, /if\s*\(!authReady \|\| !user\)\s*return/);
});

test("Login page redirects already-authenticated users to /overview", () => {
  assert.match(loginPageSrc, /if\s*\(authReady && user\)\s*\{?\s*router\.replace\(["']\/overview["']\)/);
});

test("Auth store validates saved tokens via getCurrentUser, blocks inactive users, and clears invalid tokens", () => {
  assert.equal(storeSrc.includes("getCurrentUser()"), true);
  assert.equal(storeSrc.includes("if (authUser.is_active === false)"), true);
  assert.match(storeSrc, /\.catch\([\s\S]*?logout\(\);\s*setUser\(null\);/);
  assert.match(storeSrc, /const doSignOut = useCallback\(\(\) => \{\s*logout\(\);/);
});
