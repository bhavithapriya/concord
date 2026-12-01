const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");
const ts = require("typescript");

function makeJwt(expOffsetSec = 600) {
  const header = Buffer.from(JSON.stringify({ alg: "HS256", typ: "JWT" })).toString("base64url");
  const payload = Buffer.from(
    JSON.stringify({ sub: "user-123", exp: Math.floor(Date.now() / 1000) + expOffsetSec })
  ).toString("base64url");
  return `${header}.${payload}.sig`;
}

function loadApiWithMockFetch(fetchImpl) {
  const sourcePath = path.join(__dirname, "..", "lib", "api.ts");
  const source = fs.readFileSync(sourcePath, "utf8");
  const compiled = ts.transpileModule(source, {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
  }).outputText;

  const store = new Map();
  const events = [];
  const storage = {
    getItem: (k) => (store.has(k) ? store.get(k) : null),
    setItem: (k, v) => store.set(k, String(v)),
    removeItem: (k) => store.delete(k),
  };

  const windowObj = {
    localStorage: { getItem: () => null, setItem: () => {}, removeItem: () => {} },
    sessionStorage: storage,
    dispatchEvent: (ev) => events.push(ev.type),
  };

  const module = { exports: {} };
  vm.runInNewContext(
    compiled,
    {
      module,
      exports: module.exports,
      require: () => ({}),
      window: windowObj,
      fetch: fetchImpl,
      Event: class Event {
        constructor(type) {
          this.type = type;
        }
      },
      Headers,
      URLSearchParams,
      process: { env: { NEXT_PUBLIC_API_BASE_URL: "http://127.0.0.1:8000" } },
      atob: (s) => Buffer.from(s, "base64").toString("binary"),
    },
    { filename: sourcePath }
  );

  return { api: module.exports, storage, events };
}

test("termFetch and hospFetch attach Authorization: Bearer <token>", async () => {
  const calls = [];
  const { api } = loadApiWithMockFetch(async (url, init) => {
    calls.push({ url, headers: init.headers });
    return new Response(JSON.stringify([]), { status: 200 });
  });

  const token = makeJwt(600);
  api.setAuthToken(token);

  await api.listHospitals();
  await api.listTerminologyMappings();
  await api.listUnmappedTerminologyCodes();

  assert.equal(calls.length, 3);
  assert.ok(calls[0].url.endsWith("/api/v1/hospitals/"));
  assert.ok(calls[1].url.endsWith("/api/v1/terminology/"));
  assert.ok(calls[2].url.endsWith("/api/v1/terminology/unmapped"));
  for (const c of calls) {
    assert.equal(c.headers.Authorization, `Bearer ${token}`);
  }
});

test("termFetch and hospFetch clear token and dispatch concord:unauthorized on 401", async () => {
  const { api, events } = loadApiWithMockFetch(async () => {
    return new Response(JSON.stringify({ detail: "Not authenticated" }), { status: 401 });
  });

  api.setAuthToken(makeJwt(600));
  await assert.rejects(() => api.listHospitals(), /Not authenticated/);
  assert.equal(api.getAuthToken(), null);
  assert.ok(events.includes("concord:unauthorized"));

  api.setAuthToken(makeJwt(600));
  await assert.rejects(() => api.listTerminologyMappings(), /Not authenticated/);
  assert.equal(api.getAuthToken(), null);
  assert.equal(events.filter((e) => e === "concord:unauthorized").length, 2);
});
