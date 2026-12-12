const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const runtime = vm.createContext({});
vm.runInContext(fs.readFileSync("scripts/drive_mirror_sync.gs", "utf8"), runtime);
const sha = "a".repeat(40);

function publicFixture(url) {
  if (url.includes("/commits/")) return JSON.stringify({ sha });
  if (url.includes("/contents/reports?")) return JSON.stringify([
    { type: "dir", name: "2026-12-11" }, { type: "dir", name: "2026-12-12" },
  ]);
  if (url.includes("/contents/reports/2026-12-12")) return '[{"type":"file","name":"morning.json"}]';
  if (url.includes("/contents/reports/2026-12-11")) return '[{"type":"file","name":"evening.json"}]';
  if (url.includes("/pulls?")) return '[{"number":1,"draft":true,"title":"example","html_url":"https://github.com/example"}]';
  if (url.endsWith(".md")) return "public documentation\n";
  const match = url.match(/(2026-12-\d{2})\/(morning|evening)\.json$/);
  assert.ok(match, url);
  return JSON.stringify({ scenario: match[2], execution_kind: "REPORT", generated_at_taipei: match[1] + "T08:28+08:00" });
}

test("pinned latest slots may be on different dates", () => {
  const files = runtime.prepareMirror(publicFixture);
  assert.match(files["morning-latest.json"], /2026-12-12/);
  assert.match(files["evening-latest.json"], /2026-12-11/);
  assert.match(files["open_prs_summary.md"], /#1 \(Draft\)/);
});

test("duplicate filename prevents writes to other files", () => {
  const folder = {
    getFilesByName(name) {
      const rows = name === "duplicate" ? [{}, {}] : [];
      return { hasNext: () => rows.length > 0, next: () => rows.shift() };
    },
    createFile() { assert.fail("unexpected write"); },
  };
  assert.throws(() => runtime.applyMirror(folder, { first: "new", duplicate: "new" }), /Duplicate/);
});

test("identical text produces no new files or writes", () => {
  let writes = 0;
  const contents = new Map();
  const folder = {
    getFilesByName(name) {
      const rows = contents.has(name) ? [{
        getBlob: () => ({ getDataAsString: () => contents.get(name) }),
        setContent(text) { writes++; contents.set(name, text); },
      }] : [];
      return { hasNext: () => rows.length > 0, next: () => rows.shift() };
    },
    createFile(name, text) { writes++; contents.set(name, text); },
  };
  const payload = { "CONTINUITY.md": "first" };
  runtime.applyMirror(folder, payload);
  assert.equal(runtime.applyMirror(folder, payload).length, 0);
  runtime.applyMirror(folder, { "CONTINUITY.md": "updated" });
  assert.equal(writes, 2);
  assert.equal(contents.size, 1);
});

test("403, 429, network errors and previews abort staging", () => {
  for (const error of ["HTTP 403", "HTTP 429", "network failed"]) {
    assert.throws(() => runtime.prepareMirror(url => {
      if (url.includes("/pulls?")) throw new Error(error);
      return publicFixture(url);
    }), new RegExp(error));
  }
  assert.throws(() => runtime.prepareMirror(url => publicFixture(url).replace('"REPORT"', '"CURRENT_TIME_PREVIEW"')),
    /Unexpected report identity/);
});
