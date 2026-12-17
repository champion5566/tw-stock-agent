# Operations and handoff

## Prepare via the connected GitHub file tool

The connector currently supports creating files but exposes no workflow-dispatch tool.
Use GitHub's native push event rather than a new hosting or credential dependency.
Read `main` first, then create this **new** file on `main`:

`preparation/requests/YYYY-MM-DD/morning.json` (or `evening.json`)

```json
{"schema_version":"preparation-request-v1","slot":"morning","requested_at_taipei":"<actual timezone-aware current Taipei timestamp>"}
```

Requests contain only these public operational fields. Never include holdings or account
information. The path/date/slot/schema and timestamp are validated; stale, future and
multiple requests in one push are rejected. One file per date/slot gives idempotency:
if already present, inspect its matching run rather than overwriting or repeatedly triggering.
This is an explicitly authorized preparation request, separate from prediction-ledger writes.

Check the `Cross Market Source Verification` run for that exact request commit. Its
resolved slot must match; check source steps, artifact, publication and exact readback.
A create-file response proves the request commit, not successful collection. If late,
still diagnose the run and preserve evidence; never backdate the request or forecast.

Morning request 08:20 weekdays; evening request 22:50 weekdays. At invocation confirm the
current slot/window. If already past cutoff, do not trigger collection just to backfill an
on-time forecast. Report the late trigger and retain native backup diagnostics.
Native 08:30/08:35 and 22:52 schedules remain available; all cross-market runs serialize
broker sessions through their existing concurrency group. GitHub permits only one pending
run per group, so pending backups can be replaced; do not claim all requests executed.

## Verify and merge

1. Inspect live branch and existing implementation before edits; research maintained
   solutions before adding infrastructure. Work on a feature branch.
2. Run `bash scripts/verify.sh`; inspect diff and targeted regression cases.
3. Open a PR; verify its actual Quality Gate before merging the exact tested head.
4. Inspect the post-merge source run, actual version, input/output clocks and report
   readback. Record partial datasets separately from code/transport failures.
5. Observe actual morning/night scheduled occurrences before certifying punctuality.

## Report consumer

Pin `data/snapshots` to a concrete commit. Prefer `reports/YYYY-MM-DD/{slot}.json`;
read the file-changing commit time and check it against cutoff. If it is missing or late,
state that at the start of the report and perform only targeted source checks. Supplemental
current data must not retroactively qualify a pre-open sample. Read original parent ledger,
create the new public-only ledger without overwriting, and verify exact text by readback.

Separate workflow success, DATA_READY/PARTIAL, publication, ledger and report output.
Keep DELIVERY_ACK=UNKNOWN unless an independent acknowledgment exists. Follow the shared
REPORT_PLAYBOOK.md compact workflow, preserving required coverage and opening prediction/
verification blocks. Full audit evidence is retained once, not repeated in the main message.

## Diagnose

- Request exists, no run: check Actions push trigger and actual request commit.
- Run created late: scheduler/queue delay; source code tests cannot certify recovery.
- Slow run: inspect provider timings; report profile excludes annual US downloads.
- Ready stocks but partial report: inspect each failed section; never relax coverage.
- After-cutoff retry: inspect publication-observations; timely package should remain selected.
- Missing night data: check nightclose source clock; never substitute a day quote.
- Source unavailability: retain partial output and explain exact missing fields.

## Rollback

Revert the upgrade merge using a new PR, restore previous automation prompts from the
private task history, and pause the two preparation tasks. Keep original ledgers and
immutable data evidence. Do not force-push main or delete historical observations.

## Handoff record

Record source revision/PR, checks executed, CI/run links, published file revision,
remaining gaps, next target-time observation and whether user action is actually needed.
This durable project record replaces relying on conversational recollection; no automatic
session observer or self-learning hook is enabled.

## Source-gap maintenance

Apply `PROVIDER_POLICY.md` to all existing and future gaps. The source matrix and acceptance evidence live there and in `SOURCE_ACCEPTANCE.md`. The report bundle now includes actual market_context, completed US closes, regional selection/time provenance and a separate current security identity. Quotes can use regional primary plus independent fallback. Calendar-confirmed Asia holidays are MARKET_CLOSED. Source repairs never relax source-date, cutoff, units, ledger or delivery-evidence requirements.

## Manual intraday history recovery (research only)

After XTAI closes, run `python -m scripts.recover_intraday 2026-12-14` with the required Taiwan trading date.
Use recent dates within Yahoo's one-minute retention window. Recheck after delayed feeds catch up.
The command reads unadjusted one-minute bars for Taiwan and the existing Japan/Korea watchlist.
It saves sampled closes under `out/adhoc/intraday-history/YYYY-MM-DD/<content-hash>.json`.
Identical input retains the first file. Changed observations create a separate version.
The snapshot publisher excludes this directory. No automatic schedule or Git write is involved.

- Taipei 09:00–13:30 at ten-minute spacing, excluding exchange holidays and breaks. A label is
  the **start** of the sampled minute. Its close was unavailable at that instant. The 09:00
  close cannot substitute for the opening print. A missing 13:30 sample stays missing.
- Missing, invalid, conflicting and unsupported observations remain gaps. TOPIX and the TPEx
  index have no verified minute feed here. A fresh quote cannot replace a historical bar.
- RETROSPECTIVE_ONLY cannot count as a timely observation, a successful scheduled run,
  official settlement or a pre-trade signal. Keep original outages visible.
