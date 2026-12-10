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
  const storedValues = new Map();
  const localStoredValues = new Map();
  const events = [];
  const module = { exports: {} };
  const mockData = { CASES: [], PATIENTS: [], SESSIONS: [], SYSTEM: [] };
  const context = {
    module,
    exports: module.exports,
    process: { env: { NEXT_PUBLIC_API_BASE_URL: baseUrl } },
    Headers,
    FormData,
    URLSearchParams,
    Event,
    atob,
    window: {
      localStorage: {
        getItem: (key) => localStoredValues.get(key) ?? null,
        setItem: (key, value) => localStoredValues.set(key, value),
        removeItem: (key) => localStoredValues.delete(key),
      },
      sessionStorage: {
        getItem: (key) => storedValues.get(key) ?? null,
        setItem: (key, value) => storedValues.set(key, value),
        removeItem: (key) => storedValues.delete(key),
      },
      dispatchEvent: (event) => events.push(event.type),
    },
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
  return { ...module.exports, requests, storedValues, events };
}

const jsonResponse = (body, status = 200) => ({
  ok: status >= 200 && status < 300,
  status,
  json: async () => body,
});

function makeTestJwt(expOffsetSeconds = 3600) {
  const header = Buffer.from(JSON.stringify({ alg: "HS256", typ: "JWT" })).toString("base64url");
  const payload = Buffer.from(
    JSON.stringify({ sub: "user-1", exp: Math.floor(Date.now() / 1000) + expOffsetSeconds })
  ).toString("base64url");
  return `${header}.${payload}.test-signature`;
}

test("login stores the newly issued token and authenticated requests send it as a bearer token", async () => {
  const validJwt = makeTestJwt(3600);
  const { login, api, requests, storedValues } = loadApi("http://concord.test", [
    jsonResponse({ access_token: validJwt, token_type: "bearer" }),
    jsonResponse({ id: "user-1", email: "admin@example.org", is_active: true, is_admin: true }),
    jsonResponse({ items: [], limit: 50, offset: 0 }),
  ]);

  await login("admin@example.org", "password");
  await api.getPendingReviews();

  assert.equal(storedValues.get("concord_access_token"), validJwt);
  assert.equal(requests[0].init.headers.get("authorization"), null);
  assert.equal(requests[1].init.headers.get("authorization"), `Bearer ${validJwt}`);
  assert.equal(requests[2].init.headers.get("authorization"), `Bearer ${validJwt}`);
});

test("a 401 clears the saved token and notifies the authentication state", async () => {
  const { api, setAuthToken, storedValues, events } = loadApi("http://concord.test", [
    jsonResponse({ detail: "Not authenticated" }, 401),
  ]);
  setAuthToken("expired-token");

  await assert.rejects(api.getPendingReviews());

  assert.equal(storedValues.has("concord_access_token"), false);
  assert.deepEqual(events, ["concord:unauthorized"]);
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
  assert.equal(requests[0].init.headers.get("content-type"), "application/json");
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

  assert.equal(requests[0].url, "http://concord.test/api/v1/patients/?limit=50&offset=0");
  assert.deepEqual(JSON.parse(JSON.stringify(patients[0])), {
    concordId: "concord-1",
    name: "Ada Lovelace",
    dob: "1815-12-10",
    gender: "Female",
  });
  assert.equal("sourceId" in patients[0], false);
  assert.equal("hospital" in patients[0], false);
});

test("patient detail and FHIR conversion use only confirmed backend routes", async () => {
  const patient = {
    concord_patient_id: "123e4567-e89b-12d3-a456-426614174000",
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
  const conversion = {
    concord_patient_id: patient.concord_patient_id,
    hapi_patient_id: "hapi-1",
    resource_count: 1,
    resources: [{ resourceType: "Patient", id: "p-1" }],
    hapi: { resource_count: 1, resources: [{ resourceType: "Patient", concord_resource_id: "p-1", hapi_resource_id: "hapi-1", response: { resourceType: "Patient", id: "hapi-1" } }] },
  };
  const { api, requests } = loadApi("http://concord.test", [jsonResponse(patient), jsonResponse(conversion)]);

  const details = await api.getPatient(patient.concord_patient_id);
  const result = await api.convertPatientToFhir(patient.concord_patient_id);

  assert.equal(requests[0].url, `http://concord.test/api/v1/patients/${patient.concord_patient_id}`);
  assert.equal(requests[0].init.method ?? "GET", "GET");
  assert.equal(requests[1].url, `http://concord.test/api/v1/fhir/convert/${patient.concord_patient_id}`);
  assert.equal(requests[1].init.method, "POST");
  assert.equal(details.concord_patient_id, patient.concord_patient_id);
  assert.equal(result.hapi_patient_id, "hapi-1");
});

test("ingestion uses multipart form data without setting its content type", async () => {
  const result = {
    dataset_name: "hospital_a.csv",
    source_system: "Hospital A",
    total_records_received: 1,
    source_rows_received: 1,
    processed_records: 1,
    rejected_records: 0,
    validation_warnings: [],
    errors: [],
    records: [],
    clinical_records_saved: {},
  };
  const { api, requests } = loadApi("http://concord.test", [jsonResponse(result)]);
  const file = new Blob(["synthetic"], { type: "text/csv" });

  await api.ingestDataset(file, "Hospital A");

  const request = requests[0];
  assert.equal(request.url, "http://concord.test/api/v1/ingestion/");
  assert.equal(request.init.method, "POST");
  assert.ok(request.init.body instanceof FormData);
  assert.equal(request.init.body.get("source_system"), "Hospital A");
  assert.equal(request.init.headers.get("content-type"), null);
});

test("API errors expose backend detail", async () => {
  const { api } = loadApi("http://concord.test", [jsonResponse({ detail: "Invalid human decision" }, 422)]);
  await assert.rejects(api.getPendingReviews(), (error) => {
    assert.equal(error.status, 422);
    assert.equal(error.message, "Invalid human decision");
    return true;
  });
});

test("structured validation errors remain available to the FHIR viewer", async () => {
  const details = { message: "Invalid resources", errors: [{ resourceType: "Observation", errors: ["Missing status"] }] };
  const { api } = loadApi("http://concord.test", [jsonResponse({ detail: details }, 422)]);
  await assert.rejects(api.convertPatientToFhir("patient-1"), (error) => {
    assert.equal(error.status, 422);
    assert.equal(error.message, "Invalid resources");
    assert.deepEqual(JSON.parse(JSON.stringify(error.details)), details);
    return true;
  });
});
