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

function download(url) {
  const response = UrlFetchApp.fetch(url, { muteHttpExceptions: true });
  const status = response.getResponseCode();
  if (status !== 200) throw new Error("HTTP " + status + " " + url);
  const body = response.getContentText("UTF-8");
  if (!body.trim()) throw new Error("Empty body " + url);
  return body;
}

function revision(branch, getJson) {
  const sha = getJson(API + "/commits/" + encodeURIComponent(branch)).sha;
  if (!/^[0-9a-f]{40}$/.test(sha)) throw new Error("Invalid revision for " + branch);
  return sha;
}

function latestReports(sha, getJson) {
  const base = API + "/contents/reports";
  const days = getJson(base + "?ref=" + sha)
    .filter(item => item.type === "dir" && /^\d{4}-\d{2}-\d{2}$/.test(item.name))
    .map(item => item.name).sort().reverse();
  const paths = {};
  for (const day of days) {
    const entries = getJson(base + "/" + day + "?ref=" + sha);
    for (const slot of ["morning", "evening"]) {
      if (!paths[slot] && entries.some(item => item.type === "file" && item.name === slot + ".json")) {
        paths[slot] = "reports/" + day + "/" + slot + ".json";
      }
    }
    if (paths.morning && paths.evening) return paths;
  }
  throw new Error("Missing published morning or evening report");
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
  const main = revision("main", getJson);
  patrol.main = main;
  const snapshots = revision("data/snapshots", getJson);
  patrol.snapshots = snapshots;
  const paths = latestReports(snapshots, getJson);
  patrol.paths = paths;
  patrol.requests = getJson(API + "/git/trees/" + main + "?recursive=1");
  if (patrol.requests.truncated || !Array.isArray(patrol.requests.tree)) {
    throw new Error("Incomplete preparation request tree");
  }
  const files = {};
  for (const path of MAIN_FILES) {
    files[path.split("/").pop()] = fetchText(RAW + "/" + main + "/" + path);
  }
  for (const slot of ["morning", "evening"]) {
    const body = fetchText(RAW + "/" + snapshots + "/" + paths[slot]);
    const report = JSON.parse(body);
    if (report.scenario !== slot || report.execution_kind !== "REPORT"
        || !String(report.generated_at_taipei || "").startsWith(paths[slot].split("/")[1] + "T")) {
      throw new Error("Unexpected report identity " + paths[slot]);
    }
    files[slot + "-latest.json"] = body;
  }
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

function dueReports(now, entries) {
  const due = {};
  for (const entry of entries) {
    const match = /^preparation\/requests\/(\d{4}-\d{2}-\d{2})\/(morning|evening)\.json$/.exec(entry.path);
    if (!match || entry.type !== "blob") continue;
    const [, day, slot] = match;
    const target = slot === "morning" ? "08:40" : "23:00";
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

function intradayWatch(now, snapshots, fetchText) {
  const local = new Date(now + 8 * 3600000);
  const day = local.toISOString().slice(0, 10);
  if ([0, 6].includes(local.getUTCDay())) return { status: "MARKET_CLOSED" };
  if (now < Date.parse(day + "T09:10:00+08:00")) return { status: "NOT_DUE" };
  try {
    const get = url => JSON.parse(fetchText(url));
    const daily = get(RAW + "/" + snapshots + "/evaluations/daily-audit-latest.json");
    if (daily.date !== day || !["SESSION", "MARKET_CLOSED"].includes(daily.session_status)) {
      return { status: "CALENDAR_UNKNOWN" };
    }
    if (daily.session_status === "MARKET_CLOSED") return { status: "MARKET_CLOSED" };
    const page = get(API + "/actions/workflows/asia-intraday.yml/runs?branch=main&event=schedule&per_page=100&created=" + day);
    const runs = page.workflow_runs;
    if (!Array.isArray(runs) || runs.length !== page.total_count) throw new Error("Incomplete run list");
    if (!runs.length) return intradayCoverage(now, day, runs, []);
    const root = day + "/observations";
    const list = path => {
      const entries = get(API + "/contents/" + path + "?ref=" + snapshots);
      if (!Array.isArray(entries) || entries.length >= 1000) throw new Error("Incomplete tree");
      return entries;
    };
    const samples = [];
    if (list(root).some(item => item.name === "asia-intraday" && item.type === "dir")) {
      const path = root + "/asia-intraday";
      const ids = new Set(runs.map(run => String(run.id)));
      for (const item of list(path)) {
        const match = /^(\d+)-\d+-[a-f0-9]{32}\.json$/.exec(item.name);
        if (item.type === "file" && match && ids.has(match[1])) {
          samples.push(get(RAW + "/" + snapshots + "/" + path + "/" + item.name));
        }
      }
    }
    return intradayCoverage(now, day, runs, samples);
  } catch (error) {
    // A separate telemetry failure must not interrupt the seven-file mirror.
    return { status: "UNVERIFIABLE" };
  }
}

function generatePatrolStatus(now, patrol, verified, inbox) {
  const generated = new Date(now + 8 * 3600000).toISOString().slice(0, 19) + "+08:00";
  const stale = verified.some(t => now - t > 86400000);
  const invalid = verified.length !== MAIN_FILES.length + 3
    || verified.some(t => !Number.isFinite(t) || t > now);
  const due = dueReports(now, patrol.requests ? patrol.requests.tree : []);
  const slots = ["morning", "evening"];
  const unknown = slots.some(slot => !due[slot] || !patrol.paths || !patrol.paths[slot]);
  const behind = !unknown && slots.some(slot => patrol.paths[slot].split("/")[1] < due[slot]);
  const watch = patrol.intraday || { status: "UNVERIFIABLE" };
  const alert = !["MARKET_CLOSED", "NOT_DUE", "COVERED"].includes(watch.status);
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
    "status: " + (error ? "ERROR" : stale || unknown || behind || alert || inbox.length ? "WARN" : "GREEN"),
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
    let inbox = null;
    try {
      const files = prepareMirror(download, patrol);
      const changed = applyMirror(folder, files);
      console.log("Mirror updated: " + JSON.stringify(changed));
      for (const name of Object.keys(files)) {
        const matches = folder.getFilesByName(name);
        if (matches.next().getBlob().getDataAsString("UTF-8") !== files[name]) {
          throw new Error("Mirror readback mismatch " + name);
        }
        verified.push(Date.now());
        if (matches.hasNext()) throw new Error("Duplicate mirror filename " + name);
      }
      inbox = readInbox();
      patrol.intraday = intradayWatch(Date.now(), patrol.snapshots, download);
      patrol.complete = true;
    } finally {
      applyMirror(folder, {
        "PATROL_TODAY.md": generatePatrolStatus(Date.now(), patrol, verified, inbox),
      });
    }
  } finally {
    lock.releaseLock();
  }
}
