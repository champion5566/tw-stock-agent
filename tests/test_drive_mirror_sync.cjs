const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const runtime = vm.createContext({});
vm.runInContext(fs.readFileSync("scripts/drive_mirror_sync.gs", "utf8"), runtime);
const sha = "a".repeat(40);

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

const now = Date.parse("2026-12-13T16:10:00Z");
const fresh = Array(7).fill(now - 86400000);
const patrol = { main: sha, prs: [1, 17], intraday: { status: "NOT_DUE" }, complete: true, requests: tree,
  paths: { morning: "reports/2026-12-11/morning.json", evening: "reports/2026-12-11/evening.json" } };

test("patrol Taipei rollover, PRs and exact 24h boundary", () => {
  const text = runtime.generatePatrolStatus(now, patrol, fresh, []);
  assert.deepEqual(text.trim().split("\n"), [
    "generated_at_taipei: 2026-12-14T00:10:00+08:00", "main_head: " + sha,
    "mirror_stale: FALSE", "open_pr_count: 2", "open_prs: #1, #17",
    "inbox_files: NONE", "sync_health: OK", "content_match: TRUE",
    "expected_report_date: morning=2026-12-11, evening=2026-12-11",
    "report_freshness: CURRENT", "delivery_ack: UNKNOWN", 'intraday: {"status":"NOT_DUE"}', "patrol_version: 2", "alert_codes: NONE", "status: GREEN",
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
  assert.equal(lines.length, 15);
  assert.equal(lines[4], "open_prs: NONE");
  assert.deepEqual(JSON.parse(lines[5].slice("inbox_files: ".length)), names.sort());
  assert.equal(lines[14], "status: WARN");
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
    PropertiesService: { getScriptProperties: () => ({ getProperty: key => key === "INBOX_FOLDER_ID" ? "inbox" : null }) },
    DriveApp: { getFolderById: id => id === "inbox" ?
      { getFiles: () => iterator([{ getName: () => "review.md" }]) } : folder },
    UrlFetchApp: { fetch: url => ({ getResponseCode: () => code,
      getHeaders: () => ({ "X-RateLimit-Remaining": "0", "Set-Cookie": "private detail" }),
      getContentText: () => publicFixture(url) }) },
  });
  vm.runInContext(fs.readFileSync("scripts/drive_mirror_sync.gs", "utf8")
    .replace("REPLACE_WITH_YOUR_DRIVE_FOLDER_ID", "mirror"), context);
  context.syncDriveMirror();
  context.syncDriveMirror();
  assert.equal(contents.size, 8);
  const name = "PATROL_TODAY.md";
  assert.match(contents.get(name), /open_prs: #1\ninbox_files: \["review.md"\][\s\S]*status: WARN/);
  const core = () => [...contents].filter(([key]) => key !== name);
  const before = core();
  code = 403;
  assert.throws(() => context.syncDriveMirror(), /403/);
  assert.deepEqual(core(), before);
  assert.match(contents.get(name), /alert_codes: MAIN_HEAD_HTTP_403\nstatus: ERROR/);
  assert.match(contents.get(name), /http_quota: .*QUOTA_EXHAUSTED/);
  assert.doesNotMatch(contents.get(name), /private detail|Set-Cookie/);
  assert.equal(contents.get(name).trim().split("\n").length, 16);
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
  const report = t => runtime.generatePatrolStatus(t, monday, Array(7).fill(now), []);
  assert.match(report(due - 1), /status: GREEN/);
  assert.match(report(due), /report_freshness: STALE[\s\S]*status: WARN/);
  assert.throws(() => runtime.prepareMirror(url => url.includes("/git/trees/") ?
    '{"truncated":true,"tree":[]}' : publicFixture(url)), /Incomplete/);
});

const day = "2026-12-14";
const at = hhmm => Date.parse(day + "T" + hhmm + ":00+08:00");
const scheduled = (id, workflow = "asia-intraday") => ({
  id, path: ".github/workflows/" + workflow + ".yml", event: "schedule",
  head_branch: "main", created_at: day + "T01:01:00Z",
});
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
  assert.equal(check(get([scheduled(2)])).status, "NO_SNAPSHOT");
  assert.equal(check(get([scheduled(1)])).partial, 1);
  assert.equal(check(get([], "MARKET_CLOSED")).status, "MARKET_CLOSED");
  assert.equal(check(get([], "UNKNOWN")).status, "CALENDAR_UNKNOWN");
  assert.equal(check(() => { throw new Error("403"); }).status, "UNVERIFIABLE");
  assert.equal(check(get([]), at("09:09")).status, "NOT_DUE");
});

test("session deadlines still apply if preparation itself is missing", () => {
  const today = { ...patrol, session: "SESSION" };
  const status = (t, p = today) => runtime.generatePatrolStatus(at(t), p, Array(7).fill(now), []);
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
    Array(7).fill(now), []), /alert_codes: PARTIAL_QUOTES\nstatus: WARN/);
});

test("one pinned tree per branch and one alert for 28 missed slots", () => {
  const calls = [];
  const fetch = url => {
    calls.push(url);
    if (url.includes("daily-audit")) return JSON.stringify({ date: day, session_status: "SESSION" });
    if (url.includes("/runs?")) return '{"total_count":0,"workflow_runs":[]}';
    return publicFixture(url);
  };
  const p = {};
  runtime.prepareMirror(fetch, p);
  p.complete = true;
  p.paths.morning = "reports/2026-12-14/morning.json";
  p.session = runtime.sessionStatus(at("14:00"), p.snapshots, fetch);
  p.intraday = runtime.intradayWatch(at("14:00"), p, fetch);
  assert.equal(calls.filter(u => u.includes("/git/trees/")).length, 2);
  assert.equal(calls.filter(u => u.includes("daily-audit")).length, 1);
  assert.equal(calls.filter(u => u.includes("/contents/")).length, 0);
  assert.equal(p.intraday.gaps.length, 28);
  assert.equal(p.intraday.main_scheduled_runs_utc, 0);
  assert.match(runtime.generatePatrolStatus(at("14:00"), p, Array(7).fill(now), []),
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

test("quota signals require evidence and never echo untrusted headers", () => {
  const quota = headers => runtime.quotaEvidence({ getHeaders: () => headers });
  assert.equal(quota({}).signal, "UNKNOWN");
  assert.equal(quota({ "X-RateLimit-Remaining": "17" }).signal, "UNKNOWN");
  const retry = quota({ "Retry-After": "60", "X-Ratelimit-Reset": "1797238244" });
  assert.equal(retry.signal, "RETRY_AFTER");
  assert.equal(retry.retry_seconds, 60);
  assert.equal(retry.reset_epoch, 1797238244);
  const invalid = quota({ "retry-after": "10\nstatus: GREEN", "x-ratelimit-remaining": "",
    "x-ratelimit-reset": ["0"], Authorization: "private detail" });
  assert.equal(invalid.signal, "UNKNOWN");
  assert.equal(invalid.reset_epoch, null);
  assert.doesNotMatch(JSON.stringify(invalid), /GREEN|private/);
});

test("unrelated schedules cannot certify intraday runs or hide missing evidence", () => {
  const check = (runs, total = runs.length) => runtime.intradayWatch(at("10:00"),
    { session: "SESSION", entries: [] }, url => {
      assert.match(url, /actions\/runs\?branch=main&event=schedule&per_page=100&created=2026-12-14$/);
      return JSON.stringify({ workflow_runs: runs, total_count: total });
    });
  const other = scheduled(8, "market-data");
  assert.equal(check([other]).status, "NO_RUN");
  assert.equal(check([other]).main_scheduled_runs_utc, 1);
  assert.equal(check([other, scheduled(9)]).runs, 1);
  assert.equal(check([other], 101).status, "UNVERIFIABLE");
  for (const invalid of [{ path: null }, { event: "push" }, { head_branch: "dev" },
                         { created_at: "2026-12-13T01:01:00Z" }]) {
    assert.equal(check([{ ...scheduled(7), ...invalid }]).status, "UNVERIFIABLE");
  }
});

test("mirror authenticates only the fixed repository API and refuses authenticated redirects", () => {
  const requests = [];
  let token = "fixture-only", status = 200;
  const ctx = vm.createContext({
    PropertiesService: { getScriptProperties: () => ({ getProperty: key => {
      assert.equal(key, "GITHUB_TOKEN");
      return token;
    } }) },
    UrlFetchApp: { fetch: (url, options) => {
      requests.push(options);
      return { getResponseCode: () => status, getContentText: () => "ok" };
    } },
  });
  vm.runInContext(fs.readFileSync("scripts/drive_mirror_sync.gs", "utf8"), ctx);
  const repo = "champion5566/tw-stock-agent";
  const api = "https://api.github.com/repos/" + repo;
  for (const path of ["/commits/main", "/git/trees/ref", "/pulls", "/actions/runs"]) {
    ctx.download(api + path);
    assert.equal(requests.at(-1).headers.Authorization, "Bearer fixture-only");
    assert.equal(requests.at(-1).followRedirects, false);
  }
  for (const url of ["https://raw.githubusercontent.com/" + repo + "/main/doc.md",
    api + "-other/commits/main", api.replace(".com/", ".com.invalid/") + "/pulls",
    api.replace("https:", "http:") + "/pulls"]) {
    ctx.download(url);
    assert.equal(requests.at(-1).headers, undefined);
  }
  for (const code of [302, 401, 403]) {
    const before = requests.length;
    status = code;
    assert.throws(() => ctx.download(api + "/commits/main"), e => e.message === "HTTP " + code);
    assert.equal(requests.length, before + 1);
  }
  status = 200;
  for (token of [null, "  "]) {
    ctx.download(api + "/commits/main");
    assert.equal(requests.at(-1).headers, undefined);
  }
});
