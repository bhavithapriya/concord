const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");
const ts = require("typescript");

function loadApi(baseUrl, responses) {
  const sourcePath = path.join(__dirname, "..", "lib", "api.ts");
  const source = fs.readFileSync(sourcePath, "utf8");
  const compiled = ts.transpileModule(source, {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
  }).outputText;
  const requests = [];
  const module = { exports: {} };
  const mockData = { CASES: [], PATIENTS: [], SESSIONS: [], SYSTEM: [] };
  const context = {
    module,
    exports: module.exports,
    process: { env: { NEXT_PUBLIC_API_BASE_URL: baseUrl } },
    require: (id) => {
      if (id === "./mock") return mockData;
      throw new Error(`Unexpected module import: ${id}`);
    },
    fetch: async (url, init) => {
      requests.push({ url, init });
      const response = responses.shift();
      if (!response) throw new Error("No mocked response available");
      return response;
    },
  };
  vm.runInNewContext(compiled, context, { filename: sourcePath });
  return { ...module.exports, requests };
}

const jsonResponse = (body, status = 200) => ({
  ok: status >= 200 && status < 300,
  status,
  json: async () => body,
});

test("API methods use the confirmed /api/v1 paths, verbs, and request bodies", async () => {
  const responses = [
    jsonResponse({ match_result_id: "match-1" }),
    jsonResponse({ items: [], limit: 50, offset: 0 }),
    jsonResponse({ review_id: "review-1" }),
    jsonResponse({ review_id: "review-2" }),
    jsonResponse({ feedback_id: "feedback-1" }),
    jsonResponse({ items: [] }),
  ];
  const { api, requests } = loadApi("http://concord.test", responses);
  const matchingRequest = {
    patient_a_id: "123e4567-e89b-12d3-a456-426614174000",
    patient_b_id: "123e4567-e89b-12d3-a456-426614174001",
  };
  const decisionRequest = { human_decision: "MATCH", reviewer: "Reviewer" };
  const feedbackRequest = { feedback_type: "correction", feedback_text: "Check date" };

  await api.runMatching(matchingRequest);
  const pending = await api.getPendingReviews();
  const review = await api.submitHumanDecision("match-1", decisionRequest);
  const rejection = await api.submitHumanDecision("match-2", { human_decision: "NO_MATCH" });
  const feedback = await api.submitFeedback("review-1", feedbackRequest);
  const feedbackList = await api.getFeedback("review-1");

  assert.deepEqual(requests.map(({ url, init }) => [url, init.method ?? "GET"]), [
    ["http://concord.test/api/v1/matching/run", "POST"],
    ["http://concord.test/api/v1/reviews/pending?limit=50&offset=0", "GET"],
    ["http://concord.test/api/v1/reviews/match-1/decision", "POST"],
    ["http://concord.test/api/v1/reviews/match-2/decision", "POST"],
    ["http://concord.test/api/v1/reviews/review-1/feedback", "POST"],
    ["http://concord.test/api/v1/reviews/review-1/feedback", "GET"],
  ]);
  assert.deepEqual(JSON.parse(requests[0].init.body), matchingRequest);
  assert.deepEqual(JSON.parse(requests[2].init.body), decisionRequest);
  assert.deepEqual(JSON.parse(requests[3].init.body), { human_decision: "NO_MATCH" });
  assert.deepEqual(JSON.parse(requests[4].init.body), feedbackRequest);
  assert.equal(requests[0].init.credentials, "include");
  assert.equal(pending.limit, 50);
  assert.equal(pending.items.length, 0);
  assert.equal(review.review_id, "review-1");
  assert.equal(rejection.review_id, "review-2");
  assert.equal(feedback.feedback_id, "feedback-1");
  assert.equal(feedbackList.items.length, 0);
});

test("patient response maps only fields supplied by the backend", async () => {
  const backendPatient = {
    concord_patient_id: "concord-1",
    first_name: "Ada",
    middle_name: null,
    last_name: "Lovelace",
    date_of_birth: "1815-12-10",
    gender: "Female",
    phone: null,
    email: null,
    address: null,
    postal_code: null,
    marital_status: null,
  };
  const { api, requests } = loadApi("http://concord.test/api/v1/", [jsonResponse([backendPatient])]);
  const patients = await api.listPatients();

  assert.equal(requests[0].url, "http://concord.test/api/v1/patients/");
  assert.deepEqual(JSON.parse(JSON.stringify(patients[0])), {
    concordId: "concord-1",
    name: "Ada Lovelace",
    dob: "1815-12-10",
    gender: "Female",
  });
  assert.equal("sourceId" in patients[0], false);
  assert.equal("hospital" in patients[0], false);
});

test("API errors expose backend detail", async () => {
  const { api } = loadApi("http://concord.test", [jsonResponse({ detail: "Invalid human decision" }, 422)]);
  await assert.rejects(api.getPendingReviews(), (error) => {
    assert.equal(error.status, 422);
    assert.equal(error.message, "Invalid human decision");
    return true;
  });
});
