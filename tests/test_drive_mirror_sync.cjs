const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const runtime = vm.createContext({});
vm.runInContext(fs.readFileSync("scripts/drive_mirror_sync.gs", "utf8"), runtime);
const sha = "a".repeat(40);
const dataRevision = "b".repeat(40);
const pinnedAudit = { date: "2026-12-14", session_status: "SESSION", data_revision: dataRevision };

const tree = ["morning", "evening"].map(slot => ({
  type: "blob", path: "preparation/requests/2026-12-11/" + slot + ".json",
}));

function publicFixture(url) {
  if (url.includes("/git/trees/")) return JSON.stringify({ truncated: false, tree: [
    ...tree, { type: "blob", path: "reports/2026-12-11/evening.json" },
    { type: "blob", path: "reports/2026-12-12/morning.json" },
  ] });
  if (url.includes("/commits/")) return JSON.stringify({ sha });
  if (url.includes("/pulls?")) return '[{"number":1,"draft":true,"title":"example","html_url":"https://github.com/example"}]';
  if (url.endsWith("/evaluations/daily-audit-latest.json")) return JSON.stringify(pinnedAudit);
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
  assert.deepEqual(JSON.parse(files["daily-audit-latest.json"]), pinnedAudit);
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

const now = Date.parse("2026-12-13T16:10:00Z");
const fresh = Array(8).fill(now - 86400000);
const patrol = { main: sha, snapshots: sha, audit: pinnedAudit, auditStatus: "VERIFIED", prs: [1, 17], intraday: { status: "NOT_DUE" }, complete: true, requests: tree,
  paths: { morning: "reports/2026-12-11/morning.json", evening: "reports/2026-12-11/evening.json" } };

test("patrol Taipei rollover, PRs and exact 24h boundary", () => {
  const text = runtime.generatePatrolStatus(now, patrol, fresh, []);
  assert.deepEqual(text.trim().split("\n"), [
    "generated_at_taipei: 2026-12-14T00:10:00+08:00", "main_head: " + sha,
    "data_head: " + sha, "audit_data_revision: " + dataRevision, "audit_mirror_status: VERIFIED",
    "mirror_stale: FALSE", "open_pr_count: 2", "open_prs: #1, #17",
    "inbox_files: NONE", "sync_health: OK", "content_match: TRUE",
    "expected_report_date: morning=2026-12-11, evening=2026-12-11",
    "report_freshness: CURRENT", "delivery_ack: UNKNOWN", 'intraday: {"status":"NOT_DUE"}', "alert_codes: NONE", "status: GREEN",
  ]);
  for (let i = 0; i < fresh.length; i++) {
    const times = fresh.slice();
    times[i]--;
    assert.match(runtime.generatePatrolStatus(now, patrol, times, []), /mirror_stale: TRUE[\s\S]*status: WARN/);
  }
});

test("untrusted inbox names stay sorted on one line even with embedded fields", () => {
  const names = ["z\r\nstatus: GREEN\u2028x\u2029", "a,b.md"];
  const text = runtime.generatePatrolStatus(now, { ...patrol, prs: [] }, fresh, names);
  const lines = text.trim().split(/[\r\n\u2028\u2029]/);
  assert.equal(lines.length, 17);
  assert.equal(lines[7], "open_prs: NONE");
  assert.deepEqual(JSON.parse(lines[8].slice("inbox_files: ".length)), names.sort());
  assert.equal(lines[16], "status: WARN");
});

test("incomplete mirror, bad timestamps or unreadable inbox cannot go green", () => {
  for (const times of [[], fresh.slice(1), [...fresh.slice(1), NaN], [...fresh.slice(1), now + 1]]) {
    assert.match(runtime.generatePatrolStatus(now, patrol, times, []), /status: ERROR/);
  }
  assert.match(runtime.generatePatrolStatus(now, patrol, fresh, null), /inbox_files: UNKNOWN[\s\S]*status: ERROR/);
  assert.match(runtime.generatePatrolStatus(now, {}, fresh, []), /open_pr_count: UNKNOWN[\s\S]*status: ERROR/);
});

test("sync reads direct inbox names only, updates one patrol and preserves core on 403", () => {
  const contents = new Map();
  const iterator = rows => ({ hasNext: () => rows.length > 0, next: () => rows.shift() });
  const folder = {
    getFilesByName: name => iterator(contents.has(name) ? [{
      getBlob: () => ({ getDataAsString: () => contents.get(name) }),
      getLastUpdated: () => new Date(Date.now() - 1000),
      setContent: text => contents.set(name, text),
    }] : []),
    createFile(name, text) { assert.ok(!contents.has(name)); contents.set(name, text); },
  };
  let code = 200;
  const context = vm.createContext({
    LockService: { getScriptLock: () => ({ tryLock: () => true, releaseLock() {} }) },
    PropertiesService: { getScriptProperties: () => ({ getProperty: () => "inbox" }) },
    DriveApp: { getFolderById: id => id === "inbox" ?
      { getFiles: () => iterator([{ getName: () => "review.md" }]) } : folder },
    UrlFetchApp: { fetch: url => ({ getResponseCode: () => code, getContentText: () => publicFixture(url) }) },
  });
  vm.runInContext(fs.readFileSync("scripts/drive_mirror_sync.gs", "utf8")
    .replace("REPLACE_WITH_YOUR_DRIVE_FOLDER_ID", "mirror"), context);
  context.syncDriveMirror();
  context.syncDriveMirror();
  assert.equal(contents.size, 9);
  const name = "PATROL_TODAY.md";
  assert.match(contents.get(name), /open_prs: #1\ninbox_files: \["review.md"\][\s\S]*status: WARN/);
  const core = () => [...contents].filter(([key]) => key !== name);
  const before = core();
  code = 403;
  assert.throws(() => context.syncDriveMirror(), /403/);
  assert.deepEqual(core(), before);
  assert.match(contents.get(name), /alert_codes: MAIN_HEAD_HTTP_403\nstatus: ERROR/);
  context.UrlFetchApp.fetch = url => {
    if (url.includes("/pulls?")) throw new Error("private detail");
    return { getResponseCode: () => 200, getContentText: () => publicFixture(url) };
  };
  context.Utilities = { sleep() {} };
  assert.throws(() => context.syncDriveMirror(), /FETCH_FAILED/);
  assert.match(contents.get(name), /alert_codes: OPEN_PRS_FETCH_FAILED\nstatus: ERROR/);
  assert.doesNotMatch(contents.get(name), /private detail|INBOX_UNREADABLE/);
  assert.deepEqual(core(), before);
});

test("only due requests advance report expectations, even across a weekend", () => {
  const monday = { ...patrol, requests: [...tree, {
    type: "blob", path: "preparation/requests/2026-12-14/morning.json",
  }] };
  const due = Date.parse("2026-12-14T08:40:00+08:00");
  const report = t => runtime.generatePatrolStatus(t, monday, Array(8).fill(now), []);
  assert.match(report(due - 1), /status: GREEN/);
  assert.match(report(due), /report_freshness: STALE[\s\S]*status: WARN/);
  assert.throws(() => runtime.prepareMirror(url => url.includes("/git/trees/") ?
    '{"truncated":true,"tree":[]}' : publicFixture(url)), /Incomplete/);
});

const day = "2026-12-14";
const at = hhmm => Date.parse(day + "T" + hhmm + ":00+08:00");
const sample = (time, status = "PARTIAL") => ({
  schema_version: "asia-intraday-v1", collected_at_taipei: day + "T" + time + ":00+08:00", status,
});

test("missed intervals are visible even if a later run succeeds twice", () => {
  const watch = runtime.intradayCoverage(at("09:36"), day, [{ id: 1 }],
    [sample("09:12"), sample("09:14"), sample("09:30")]);
  assert.equal(watch.status, "GAPS");
  assert.equal(watch.partial, 1);
  assert.equal(watch.gaps.join(","), "09:00,09:20");
  assert.match(runtime.generatePatrolStatus(now, { ...patrol, intraday: watch }, fresh, []), /status: WARN/);
  assert.equal(runtime.intradayCoverage(at("13:40"), day, [], []).due, 28);
  assert.equal(runtime.intradayCoverage(at("17:00"), day, [], []).due, 28);
  assert.throws(() => runtime.intradayCoverage(at("10:00"), day, [], [sample("08:59")]));
});

test("no run, no write, archived partial and unknown are distinct", () => {
  const get = (runs, session = "SESSION") => url => {
    if (url.includes("daily-audit")) return JSON.stringify({ date: day, session_status: session });
    if (url.includes("/runs?")) return JSON.stringify({ workflow_runs: runs, total_count: runs.length });
    return JSON.stringify(sample("09:05"));
  };
  const check = (fn, clock = at("09:10")) => runtime.intradayWatch(clock, {
    snapshots: sha, session: runtime.sessionStatus(clock, sha, fn),
    entries: [{ type: "blob", path: day + "/observations/asia-intraday/1-1-" + "a".repeat(32) + ".json" }],
  }, fn);
  assert.equal(check(get([])).status, "NO_RUN");
  assert.equal(check(get([{ id: 2, event: "schedule" }])).status, "NO_SNAPSHOT");
  assert.equal(check(get([{ id: 1, event: "schedule" }])).partial, 1);
  assert.equal(check(get([{ id: 1, event: "push" }])).partial, 1);
  assert.equal(check(get([{ id: 1, event: "workflow_dispatch" }])).status, "NO_RUN");
  assert.equal(check(get([], "MARKET_CLOSED")).status, "MARKET_CLOSED");
  assert.equal(check(get([], "UNKNOWN")).status, "CALENDAR_UNKNOWN");
  assert.equal(check(() => { throw new Error("403"); }).status, "UNVERIFIABLE");
  assert.equal(check(get([]), at("09:09")).status, "NOT_DUE");
});

test("session deadlines still apply if preparation itself is missing", () => {
  const today = { ...patrol, session: "SESSION" };
  const status = (t, p = today) => runtime.generatePatrolStatus(at(t), p, Array(8).fill(now), []);
  assert.match(status("08:39"), /status: GREEN/);
  assert.match(status("08:40"), /alert_codes: MORNING_BEHIND\nstatus: WARN/);
  assert.match(status("23:00"), /alert_codes: MORNING_BEHIND,EVENING_BEHIND/);
  const holiday = { ...today, session: "MARKET_CLOSED", requests: [...tree,
    { type: "blob", path: "preparation/requests/2026-12-14/morning.json" }] };
  assert.match(status("10:00", holiday), /status: GREEN/);
});

test("partial quotes warn even with all time slots covered", () => {
  const watch = runtime.intradayCoverage(at("09:10"), day, [{ id: 1 }], [sample("09:01")]);
  assert.equal(watch.status, "COVERED");
  assert.match(runtime.generatePatrolStatus(at("09:10"), { ...patrol, intraday: watch },
    Array(8).fill(now), []), /alert_codes: PARTIAL_QUOTES\nstatus: WARN/);
});

test("one pinned tree per branch and one alert for 28 missed slots", () => {
  const calls = [];
  const fetch = url => {
    calls.push(url);
    if (url.includes("daily-audit")) return JSON.stringify({ date: day, session_status: "SESSION", data_revision: dataRevision });
    if (url.includes("/runs?")) return '{"total_count":0,"workflow_runs":[]}';
    return publicFixture(url);
  };
  const p = {};
  runtime.prepareMirror(fetch, p);
  p.complete = true;
  p.paths.morning = "reports/2026-12-14/morning.json";
  p.session = runtime.sessionStatus(at("14:00"), p.snapshots, fetch, p.audit);
  p.intraday = runtime.intradayWatch(at("14:00"), p, fetch);
  assert.equal(calls.filter(u => u.includes("/git/trees/")).length, 2);
  assert.equal(calls.filter(u => u.includes("daily-audit")).length, 1);
  assert.equal(calls.filter(u => u.includes("/contents/")).length, 0);
  assert.equal(p.intraday.gaps.length, 28);
  assert.match(runtime.generatePatrolStatus(at("14:00"), p, Array(8).fill(now), []),
    /alert_codes: NO_RUN\nstatus: WARN/);
});

test("yesterday's calendar never certifies today", () => {
  const load = () => JSON.stringify({ date: "2026-12-11", session_status: "SESSION" });
  assert.equal(runtime.sessionStatus(at("08:40"), sha, load), "CALENDAR_UNKNOWN");
  assert.equal(runtime.sessionStatus(at("08:39"), sha, load), "NOT_DUE");
});

test("transient failures retry once at most, permission and rate errors stop", () => {
  for (const code of [403, 429, 502, 503, 504]) {
    let calls = 0;
    const ctx = vm.createContext({
      UrlFetchApp: { fetch: () => {
        calls++;
        return { getResponseCode: () => calls === 1 ? code : 200, getContentText: () => "ok" };
      } },
      Utilities: { sleep() {} },
    });
    vm.runInContext(fs.readFileSync("scripts/drive_mirror_sync.gs", "utf8"), ctx);
    if (code < 500) assert.throws(() => ctx.download("fixture"), /HTTP 4/);
    else assert.equal(ctx.download("fixture"), "ok");
    assert.equal(calls, code < 500 ? 1 : 2);
  }
});

test("one morning request push supports every slot without a scheduled run", () => {
  const start = at("09:00");
  const names = Array.from({length: 28}, (_, i) => {
    const hhmm = new Date(start + i * 600000 + 8 * 3600000).toISOString().slice(11,16);
    return {type: "blob", path: day + "/observations/asia-intraday/123-1-" +
      (day.replace(/-/g, "") + hhmm.replace(":", "")).padEnd(32, "0") + ".json", hhmm};
  });
  const fetch = url => {
    if (url.includes("/runs?")) {
      assert.ok(!url.includes("event=schedule"), "primary push must be visible");
      return JSON.stringify({workflow_runs: [{id: 123, event: "push"}], total_count: 1});
    }
    const item = names.find(n => url.endsWith(n.path));
    assert.ok(item, url);
    return JSON.stringify(sample(item.hhmm, "PASS"));
  };
  const watch = runtime.intradayWatch(at("13:40"),
    {snapshots: sha, session: "SESSION", entries: names}, fetch);
  assert.equal(watch.runs, 1);
  assert.equal(watch.observed, 28);
  assert.equal(watch.due, 28);
  assert.equal(watch.status, "COVERED");
});


test("audit failure does not overwrite prior evidence or gate healthy core mirror", () => {
  for (const mode of ["HTTP 404", "HTTP 429", "bad revision"]) {
    const p = {};
    const f = runtime.prepareMirror(url => {
      if (url.endsWith("/evaluations/daily-audit-latest.json")) {
        assert.ok(url.includes("/" + sha + "/"));
        if (mode === "bad revision") return JSON.stringify({...pinnedAudit, data_revision: "bad"});
        throw new Error(mode);
      }
      return publicFixture(url);
    }, p);
    assert.equal(Object.hasOwn(f, "daily-audit-latest.json"), false);
    assert.equal(Object.keys(f).length, 7);
    assert.equal(p.audit, null);
    assert.equal(p.auditStatus, "UNVERIFIABLE");
    p.complete = true;
    p.session = "MARKET_CLOSED";
    p.intraday = {status: "MARKET_CLOSED"};
    assert.match(runtime.generatePatrolStatus(now, p, Array(7).fill(now), []),
      /data_head: [a-f0-9]{40}\naudit_data_revision: UNKNOWN\naudit_mirror_status: UNVERIFIABLE[\s\S]*sync_health: OK[\s\S]*AUDIT_UNVERIFIABLE[\s\S]*status: WARN/);
    assert.equal(runtime.sessionStatus(at("09:10"), sha, () => assert.fail("second audit fetch"), p.audit), "UNVERIFIABLE");
  }
});
test("data head is distinct from audit input revision and incomplete readback cannot claim verified", () => {
  const status = runtime.generatePatrolStatus(now, {...patrol, snapshots: "c".repeat(40)}, fresh, []);
  assert.match(status, new RegExp("data_head: " + "c".repeat(40) + "\\naudit_data_revision: " + dataRevision));
  assert.match(runtime.generatePatrolStatus(now, {...patrol, complete: false}, fresh, []), /audit_mirror_status: UNVERIFIABLE/);
  assert.match(runtime.generatePatrolStatus(now, patrol, fresh.slice(1), []), /audit_mirror_status: UNVERIFIABLE[\s\S]*status: ERROR/);
});
