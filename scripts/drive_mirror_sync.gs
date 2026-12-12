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

function openPrSummary(getJson) {
  const rows = [];
  for (let page = 1; ; page++) {
    const batch = getJson(API + "/pulls?state=open&per_page=100&page=" + page);
    if (!Array.isArray(batch)) throw new Error("Invalid pull request response");
    rows.push(...batch);
    if (batch.length < 100) break;
  }
  rows.sort((a, b) => a.number - b.number);
  const lines = rows.map(row => {
    const title = row.title.replace(/[\r\n]+/g, " ");
    return "- #" + row.number + " " + (row.draft ? "(Draft) " : "") + title + " — " + row.html_url;
  });
  return "# Open pull requests\n\n" + (lines.length ? lines.join("\n") : "No open pull requests.") + "\n";
}

function prepareMirror(fetchText) {
  const getJson = url => JSON.parse(fetchText(url));
  const main = revision("main", getJson);
  const snapshots = revision("data/snapshots", getJson);
  const paths = latestReports(snapshots, getJson);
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
  files["open_prs_summary.md"] = openPrSummary(getJson);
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

function syncDriveMirror() {
  if (TARGET_FOLDER_ID === "REPLACE_WITH_YOUR_DRIVE_FOLDER_ID") {
    throw new Error("Configure TARGET_FOLDER_ID in your own Apps Script project");
  }
  const lock = LockService.getScriptLock();
  if (!lock.tryLock(5000)) return;
  try {
    // Fetch and validate all inputs before making any writes.
    const files = prepareMirror(download);
    const changed = applyMirror(DriveApp.getFolderById(TARGET_FOLDER_ID), files);
    console.log("Mirror updated: " + JSON.stringify(changed));
  } finally {
    lock.releaseLock();
  }
}
