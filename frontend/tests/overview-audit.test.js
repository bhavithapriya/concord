const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");

const overviewPath = path.join(__dirname, "..", "app", "(app)", "overview", "page.tsx");
const overviewSrc = fs.readFileSync(overviewPath, "utf8");

test("Overview gates /health/system call and System Health panel away from Clinical Reviewer", () => {
  assert.match(
    overviewSrc,
    /SYSTEM_HEALTH_ROLES[\s\S]*?"Administrator"[\s\S]*?"Interoperability Operator"[\s\S]*?"Auditor"/
  );
  assert.match(
    overviewSrc,
    /const canViewSystemHealth =\s*!!user\?\.role && SYSTEM_HEALTH_ROLES\.includes\(user\.role\);/
  );
  assert.match(
    overviewSrc,
    /canViewSystemHealth\s*\?\s*api\.getSystemHealth\(\)\s*:\s*Promise\.resolve\(null\)/
  );
  assert.equal(overviewSrc.includes("{canViewSystemHealth && ("), true);
});

test("Overview subscribes to concord:reviews-updated and cleans up listener on unmount", () => {
  assert.equal(overviewSrc.includes('window.addEventListener("concord:reviews-updated", onReviewsUpdated)'), true);
  assert.equal(overviewSrc.includes('window.removeEventListener("concord:reviews-updated", onReviewsUpdated)'), true);
});

test("Overview fixes doubled borders, condenses pre-ingestion panels, integrates feedback, and gates Live data badge", () => {
  assert.equal(overviewSrc.includes("border-b border-r border-line"), false);
  assert.equal(overviewSrc.includes("gap-px"), true);
  assert.equal(overviewSrc.includes("isPreIngestion"), true);
  assert.equal(overviewSrc.includes("{summary && !isPreIngestion && ("), true);
  assert.equal(overviewSrc.includes('["Feedback submitted", summary.feedback.total]'), true);
  assert.equal(overviewSrc.includes("hospitalData.length > 0 && summary.sources.total > 0"), true);
});
