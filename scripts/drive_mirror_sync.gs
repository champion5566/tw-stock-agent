const TARGET_FOLDER_ID = "REPLACE_WITH_YOUR_DRIVE_FOLDER_ID";
const REPOSITORY = "champion5566/tw-stock-agent";
const API = "https://api.github.com/repos/" + REPOSITORY;
const RAW = "https://raw.githubusercontent.com/" + REPOSITORY;
const MAIN_FILES = [
  "docs/ai-collab/CONTINUITY.md",
  "docs/ai-collab/NEXT_ACTION.md",
  "docs/strategy/flow-in-base-a.md",
  "docs/strategy/daytrade-flow-in-v0.1.md",
];

// Export only bounded numbers. A 403 alone does not identify a rate limit.
function quotaEvidence(response) {
  const headers = {};
  for (const [name, value] of Object.entries(response.getHeaders())) {
    if (/^\d{1,10}$/.test(String(value)) && !Array.isArray(value)) {
      headers[name.toLowerCase()] = Number(value);
    }
  }
  const remaining = headers["x-ratelimit-remaining"] ?? null;
  const retry = headers["retry-after"] ?? null;
  return {
    signal: remaining === 0 ? "QUOTA_EXHAUSTED" : retry !== null ? "RETRY_AFTER" : "UNKNOWN",
    remaining, reset_epoch: headers["x-ratelimit-reset"] ?? null, retry_seconds: retry,
  };
}

function download(url) {
  const options = { muteHttpExceptions: true };
  // Keep credentials off raw downloads, other repositories and redirect targets.
  if (url.startsWith(API + "/")) {
    const token = (PropertiesService.getScriptProperties().getProperty("GITHUB_TOKEN") || "").trim();
    if (token) {
      options.headers = { Authorization: "Bearer " + token };
      options.followRedirects = false;
    }
  }
  let response;
  for (let attempt = 0; attempt < 2; attempt++) {
    try {
      response = UrlFetchApp.fetch(url, options);
    } catch (error) {
      if (attempt) throw new Error("FETCH_FAILED");
      Utilities.sleep(1000);
      continue;
    }
    const status = response.getResponseCode();
    if (status === 200) break;
    if (status === 403 || status === 429) {
      const error = new Error("HTTP " + status);
      if (response.getHeaders) error.quota = quotaEvidence(response);
      throw error;
    }
    if (attempt || ![502, 503, 504].includes(status)) throw new Error("HTTP " + status);
    Utilities.sleep(1000);
  }
  const body = response.getContentText("UTF-8");
  if (!body.trim()) throw new Error("Empty body " + url);
  return body;
}

function revision(branch, getJson) {
  const sha = getJson(API + "/commits/" + encodeURIComponent(branch)).sha;
  if (!/^[0-9a-f]{40}$/.test(sha)) throw new Error("Invalid revision for " + branch);
  return sha;
}

function treeAt(sha, getJson) {
  const result = getJson(API + "/git/trees/" + sha + "?recursive=1");
  if (result.truncated !== false || !Array.isArray(result.tree)) throw new Error("Incomplete Git tree");
  return result.tree;
}

function latestReports(entries) {
  const paths = {};
  for (const { type, path } of entries) {
    const match = /^reports\/\d{4}-\d{2}-\d{2}\/(morning|evening)\.json$/.exec(path);
    if (type === "blob" && match && path > (paths[match[1]] || "")) paths[match[1]] = path;
  }
  if (!paths.morning || !paths.evening) throw new Error("Missing published morning or evening report");
  return paths;
}

function openPrSummary(getJson, patrol) {
  const rows = [];
  for (let page = 1; ; page++) {
    const batch = getJson(API + "/pulls?state=open&per_page=100&page=" + page);
    if (!Array.isArray(batch)) throw new Error("Invalid pull request response");
    rows.push(...batch);
    if (batch.length < 100) break;
  }
  rows.sort((a, b) => a.number - b.number);
  patrol.prs = rows.map(row => row.number);
  if (patrol.prs.some(n => !Number.isSafeInteger(n) || n <= 0)
      || new Set(patrol.prs).size !== rows.length) throw new Error("Invalid PR list");
  const lines = rows.map(row => {
    const title = row.title.replace(/[\r\n]+/g, " ");
    return "- #" + row.number + " " + (row.draft ? "(Draft) " : "") + title + " — " + row.html_url;
  });
  return "# Open pull requests\n\n" + (lines.length ? lines.join("\n") : "No open pull requests.") + "\n";
}

function prepareMirror(fetchText, patrol = {}) {
  const getJson = url => JSON.parse(fetchText(url));
  patrol.stage = "MAIN_HEAD";
  const main = revision("main", getJson);
  patrol.main = main;
  patrol.stage = "SNAPSHOT_HEAD";
  const snapshots = revision("data/snapshots", getJson);
  patrol.snapshots = snapshots;
  patrol.stage = "SNAPSHOT_TREE";
  patrol.entries = treeAt(snapshots, getJson);
  const paths = latestReports(patrol.entries);
  patrol.paths = paths;
  patrol.stage = "MAIN_TREE";
  patrol.requests = treeAt(main, getJson);
  const files = {};
  patrol.stage = "DOCUMENTS";
  for (const path of MAIN_FILES) {
    files[path.split("/").pop()] = fetchText(RAW + "/" + main + "/" + path);
  }
  patrol.stage = "REPORTS";
  for (const slot of ["morning", "evening"]) {
    const body = fetchText(RAW + "/" + snapshots + "/" + paths[slot]);
    const report = JSON.parse(body);
    if (report.scenario !== slot || report.execution_kind !== "REPORT"
        || !String(report.generated_at_taipei || "").startsWith(paths[slot].split("/")[1] + "T")) {
      throw new Error("Unexpected report identity " + paths[slot]);
    }
    files[slot + "-latest.json"] = body;
  }
  patrol.stage = "OPEN_PRS";
  files["open_prs_summary.md"] = openPrSummary(getJson, patrol);
  return files;
}

function applyMirror(folder, files) {
  const changes = [];
  for (const [name, text] of Object.entries(files)) {
    const matches = folder.getFilesByName(name);
    const existing = matches.hasNext() ? matches.next() : null;
    if (matches.hasNext()) throw new Error("Duplicate mirror filename " + name);
    if (!existing || existing.getBlob().getDataAsString("UTF-8") !== text) {
      changes.push({ name, text, existing });
    }
  }
  for (const { name, text, existing } of changes) {
    if (existing) existing.setContent(text);
    else folder.createFile(name, text, name.endsWith(".json") ? "application/json" : "text/plain");
  }
  return changes.map(change => change.name);
}

function dueReports(now, entries, session) {
  const due = {};
  const today = new Date(now + 8 * 3600000).toISOString().slice(0, 10);
  const deadlines = { morning: "08:40", evening: "23:00" };
  if (session === "SESSION") {
    for (const [slot, deadline] of Object.entries(deadlines)) {
      if (now >= Date.parse(today + "T" + deadline + ":00+08:00")) due[slot] = today;
    }
  }
  for (const entry of entries) {
    const match = /^preparation\/requests\/(\d{4}-\d{2}-\d{2})\/(morning|evening)\.json$/.exec(entry.path);
    if (!match || entry.type !== "blob") continue;
    const [, day, slot] = match;
    if (day === today && session === "MARKET_CLOSED") continue;
    const target = deadlines[slot];
    if (Date.parse(day + "T" + target + ":00+08:00") <= now && (!due[slot] || day > due[slot])) {
      due[slot] = day;
    }
  }
  return due;
}

// Monitor from the existing mirror trigger, independently of the collector runner.
// Slots describe actual observation time, never an inferred GitHub scheduled time.
function intradayCoverage(now, day, runs, samples) {
  const start = Date.parse(day + "T09:00:00+08:00");
  const width = 600000;
  const due = Math.max(0, Math.min(28, Math.floor((now - start) / width)));
  const seen = new Map();
  for (const sample of samples) {
    const stamp = sample.collected_at_taipei;
    const index = Math.floor((Date.parse(stamp) - start) / width);
    if (sample.schema_version !== "asia-intraday-v1" || !/\+08:00$/.test(stamp)
        || !Number.isInteger(index) || index < 0 || index >= 28
        || !["PARTIAL", "PASS"].includes(sample.status)) throw new Error("Invalid observation");
    if (index < due && seen.get(index) !== "PASS") seen.set(index, sample.status);
  }
  const gaps = [];
  for (let i = 0; i < due; i++) {
    if (!seen.has(i)) gaps.push(new Date(start + i * width + 8 * 3600000).toISOString().slice(11, 16));
  }
  const partial = [...seen.values()].filter(status => status === "PARTIAL").length;
  const status = !due ? "NOT_DUE" : !runs.length ? "NO_RUN" :
    !seen.size ? "NO_SNAPSHOT" : gaps.length ? "GAPS" : "COVERED";
  return { status, runs: runs.length, due, observed: seen.size, partial, gaps };
}

function sessionStatus(now, snapshots, fetchText) {
  const local = new Date(now + 8 * 3600000);
  const day = local.toISOString().slice(0, 10);
  if ([0, 6].includes(local.getUTCDay())) return "MARKET_CLOSED";
  if (now < Date.parse(day + "T08:40:00+08:00")) return "NOT_DUE";
  try {
    const daily = JSON.parse(fetchText(RAW + "/" + snapshots + "/evaluations/daily-audit-latest.json"));
    if (daily.date === day && ["SESSION", "MARKET_CLOSED"].includes(daily.session_status)) {
      return daily.session_status;
    }
    return "CALENDAR_UNKNOWN";
  } catch (error) {
    return "UNVERIFIABLE";
  }
}

function intradayWatch(now, patrol, fetchText) {
  if (patrol.session !== "SESSION") return { status: patrol.session };
  const day = new Date(now + 8 * 3600000).toISOString().slice(0, 10);
  if (now < Date.parse(day + "T09:10:00+08:00")) return { status: "NOT_DUE" };
  try {
    const get = url => JSON.parse(fetchText(url));
    const page = get(API + "/actions/runs?branch=main&event=schedule&per_page=100&created=" + day);
    // One request for both the collector and its schedule context. No causal inference.
    const scheduled = page.workflow_runs;
    if (!Array.isArray(scheduled) || scheduled.length !== page.total_count ||
        scheduled.some(r => !Number.isSafeInteger(r.id) || r.id <= 0 || !r.path ||
          r.event !== "schedule" || r.head_branch !== "main" || !r.created_at.startsWith(day + "T"))) {
      throw new Error("Incomplete or unexpected run list");
    }
    const runs = scheduled.filter(r => r.path === ".github/workflows/asia-intraday.yml");
    const prefix = day + "/observations/asia-intraday/";
    const ids = new Set(runs.map(run => String(run.id)));
    const samples = [];
    for (const { type, path } of patrol.entries) {
      if (type !== "blob" || !path.startsWith(prefix)) continue;
      const match = /^(\d+)-\d+-[a-f0-9]{32}\.json$/.exec(path.slice(prefix.length));
      if (match && ids.has(match[1])) samples.push(get(RAW + "/" + patrol.snapshots + "/" + path));
    }
    return { ...intradayCoverage(now, day, runs, samples), main_scheduled_runs_utc: scheduled.length };
  } catch (error) {
    // A separate telemetry failure must not interrupt the seven-file mirror.
    if (error.quota) patrol.quota = error.quota;
    return { status: "UNVERIFIABLE" };
  }
}

function generatePatrolStatus(now, patrol, verified, inbox) {
  const generated = new Date(now + 8 * 3600000).toISOString().slice(0, 19) + "+08:00";
  const stale = verified.some(t => now - t > 86400000);
  const invalid = verified.length !== MAIN_FILES.length + 3
    || verified.some(t => !Number.isFinite(t) || t > now);
  const due = dueReports(now, patrol.requests || [], patrol.session);
  const slots = ["morning", "evening"];
  const unknown = slots.some(slot => !due[slot] || !patrol.paths || !patrol.paths[slot]);
  const behind = !unknown && slots.some(slot => patrol.paths[slot].split("/")[1] < due[slot]);
  const watch = patrol.intraday || { status: "UNVERIFIABLE" };
  const alerts = [];
  if (invalid || !patrol.complete) alerts.push("SYNC_ERROR");
  if (inbox === null) alerts.push("INBOX_UNREADABLE");
  else if (inbox.length) alerts.push("INBOX_PENDING");
  if (stale) alerts.push("MIRROR_STALE");
  if (unknown) alerts.push("REPORT_UNKNOWN");
  else if (behind) {
    for (const slot of slots) {
      if (patrol.paths[slot].split("/")[1] < due[slot]) alerts.push(slot.toUpperCase() + "_BEHIND");
    }
  }
  if (!["MARKET_CLOSED", "NOT_DUE", "COVERED"].includes(watch.status)) alerts.push(watch.status);
  if (watch.partial) alerts.push("PARTIAL_QUOTES");
  const error = invalid || inbox === null || !patrol.complete;
  // JSON-quote names so line breaks and delimiters cannot introduce new fields.
  const names = inbox === null ? "UNKNOWN" : inbox.length
    ? JSON.stringify(inbox.slice().sort()).replace(/[\u0085\u2028\u2029]/g, c =>
      "\\u" + c.charCodeAt(0).toString(16).padStart(4, "0")) : "NONE";
  return [
    "generated_at_taipei: " + generated,
    "main_head: " + (patrol.main || "UNKNOWN"),
    "mirror_stale: " + (stale ? "TRUE" : invalid ? "UNKNOWN" : "FALSE"),
    "open_pr_count: " + (patrol.prs ? patrol.prs.length : "UNKNOWN"),
    "open_prs: " + (patrol.prs ? patrol.prs.map(n => "#" + n).join(", ") || "NONE" : "UNKNOWN"),
    "inbox_files: " + names,
    "sync_health: " + (error ? "ERROR" : "OK"),
    "content_match: " + (invalid ? "UNKNOWN" : "TRUE"),
    "expected_report_date: " + slots.map(slot => slot + "=" + (due[slot] || "UNKNOWN")).join(", "),
    "report_freshness: " + (unknown ? "UNKNOWN" : behind ? "STALE" : "CURRENT"),
    "delivery_ack: UNKNOWN",
    "intraday: " + JSON.stringify(watch),
    "patrol_version: 2",
    ...(patrol.quota ? ["http_quota: " + JSON.stringify(patrol.quota)] : []),
    "alert_codes: " + (patrol.failure || alerts.join(",") || "NONE"),
    "status: " + (error ? "ERROR" : alerts.length ? "WARN" : "GREEN"),
  ].join("\n") + "\n";
}

function readInbox() {
  const id = PropertiesService.getScriptProperties().getProperty("INBOX_FOLDER_ID");
  if (!id || id === TARGET_FOLDER_ID) throw new Error("Configure a separate inbox");
  const files = DriveApp.getFolderById(id).getFiles();
  const names = [];
  while (files.hasNext()) names.push(files.next().getName());
  return names;
}

function syncDriveMirror() {
  if (TARGET_FOLDER_ID === "REPLACE_WITH_YOUR_DRIVE_FOLDER_ID") {
    throw new Error("Configure TARGET_FOLDER_ID in your own Apps Script project");
  }
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(5000)) return;
  try {
    // Fetch and validate all inputs before making any writes.
    const folder = DriveApp.getFolderById(TARGET_FOLDER_ID);
    const patrol = {};
    const verified = [];
    let inbox = null, checkedAt;
    try {
      const files = prepareMirror(download, patrol);
      patrol.stage = "DRIVE_WRITE";
      const changed = applyMirror(folder, files);
      console.log("Mirror updated: " + JSON.stringify(changed));
      patrol.stage = "DRIVE_READBACK";
      for (const name of Object.keys(files)) {
        const matches = folder.getFilesByName(name);
        if (matches.next().getBlob().getDataAsString("UTF-8") !== files[name]) {
          throw new Error("Mirror readback mismatch " + name);
        }
        verified.push(Date.now());
        if (matches.hasNext()) throw new Error("Duplicate mirror filename " + name);
      }
      patrol.stage = "INBOX";
      inbox = readInbox();
      checkedAt = Date.now();
      patrol.session = sessionStatus(checkedAt, patrol.snapshots, download);
      patrol.intraday = intradayWatch(checkedAt, patrol, download);
      patrol.complete = true;
    } catch (error) {
      // Never export an exception message, Drive ID or unverified downstream alarms.
      patrol.quota = error.quota;
      const http = /^HTTP (\d{3})$/.exec(error.message);
      patrol.failure = patrol.stage + (http ? "_HTTP_" + http[1] :
        error.message === "FETCH_FAILED" ? "_FETCH_FAILED" : "_ERROR");
      throw error;
    } finally {
      applyMirror(folder, {
        "PATROL_TODAY.md": generatePatrolStatus(checkedAt || Date.now(), patrol, verified, inbox),
      });
    }
  } finally {
    lock.releaseLock();
  }
}
