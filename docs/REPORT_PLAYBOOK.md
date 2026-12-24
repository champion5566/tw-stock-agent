# Shared morning/evening research workflow

This is the canonical content playbook for both report tasks and the background teacher.
It supersedes earlier instructions to print A–L sections, repeat full ledger blocks in
the message, or generate a separate daily review report. Data coverage, cutoff checks,
original forecast IDs, scoring definitions and immutable ledgers remain unchanged.
The user's existing opening prediction/recap remains the first visible block.

## Current priority: correctness and missing data first

The user has explicitly prioritised (1) wrong values, dates, units and source mixing;
(2) missing required data and failed lookups/fallbacks; (3) output omissions and factual
consistency; only then report structure and investment utility. Do not change presentation
or expand trading research while verified data/output defects remain unresolved. Preserve
the current required content and existing deadlines; a prose rewrite is not a source repair.

Track each defect with original evidence, cause, actual correction, regression result and
current state. Never declare a source repaired from a prompt/document change. Retest the
specific failed path and independently mark live acceptance pending until exercised.

For six-stock daily closes, use stock_close_table_markdown from the bundle when available;
its values are produced from exact-session daily_ohlcv.data.close, never broker snapshots.
For an existing/older bundle, use that same daily field directly. Morning bundles also
provide `us_regular_close_table_markdown` (dated previous close, completed regular close,
close-to-close return). Prefer this deterministic table when showing US regular-session
comparison; if unavailable, verify `us_regular_close.*` dates/values manually. Keep a valid
current dated close visible even when the previous-session pair or corporate-action
check is unavailable; in that case previous close and return stay N/A, not an estimate.
`readiness.sections.us_regular_close` means current-bar availability; its separate
`return_coverage` describes comparable returns, not model eligibility. The facts-only
Markdown includes the deterministic table and both counts for new bundles. The table
is a source artifact, not proof it was included in the delivered report; inspect the
next actual morning original before marking adoption verified.
Before delivery, check
the draft with report_output_quality.py when code execution is available; a FAIL must be
corrected and rechecked. This checker covers displayed daily closes only, not the full
report or exchange truth. If code execution is unavailable, compare every printed close
with the exact JSON field and report only manual verification, not automatic PASS.
Correctly disclosed missing data remains partial; do not confuse N/A with an invented price.
Source conflicts require dated independent verification, not arbitrary choice or averaging.

## Division of work

- Existing collectors provide observations, clocks, provenance and readiness. Reuse their
  outputs; perform bounded targeted lookups only for important missing/conflicting inputs.
- Deterministic code handles calculations, unit conversions and supported outcome checks.
  Read evaluations/ledger-review-*.json before recomputing results with prose. No new agent,
  scheduler, database or paid data service is needed for the simplified flow.
- One research workflow runs at morning and evening, passing versioned state in the existing
  immutable prediction ledger. The model handles new evidence, economic transmission,
  competing explanations, expectations gaps and falsification.
- The teacher reviews in the background, batches corrections and checks adoption. Internal
  scores are diagnostics; neither score increases nor agent count establish trading value.
  User attention is reserved for material changes, completed useful fixes or a real decision.

## Compact visible report

Aim for 300–500 Chinese characters of analysis, plus at most six rows of instrument
summary and a concise source/exception footer. Important events can justify more.
1. Morning: retain opening center/delta/percent/range/confidence (or one compact N/A row
   with the specific reason). Evening: retain the original morning prediction and the
   actual result/error or a compact unscoreable statement. Don't repeat N/A across tables.
2. State at most three material changes since the previous report: evidence -> transmission
   -> affected exposures -> what would disprove it. Differentiate sourced fact, inference
   and hypothesis. If nothing material changed, say so rather than fill a template.
3. Prioritize one or two decision situations. A justified conditional action specifies a
   measurable trigger, timeframe, invalidation and implication. Do not invent arbitrary
   volume/time thresholds to populate a form. Evidence-supported waiting is acceptable.
4. Show concise six-instrument status; mention flow/ranking/catalysts/US holdings only where
   they change a decision. Required full OHLCV, metrics, institutional/credit fields and
   cross-market details remain available in the verified data package/appendix. Missing
   required data stays marked missing, not removed from coverage or claimed complete.
5. Provide parent/current ledger links, data revision and brief material exceptions. Full
   audit states and unchanged numbers appear once in the appendix or linked artifact,
   not repeatedly in the body. Never claim receipt without independent acknowledgment.

## Shared research state without another database

Append one [RESEARCH_STATE] JSON block to each *new* prediction ledger alongside the
required [PREDICTION_LEDGER] and [ROLLING_ERROR_LOG]. The previous opposite-slot ledger
is the parent; morning normally follows the latest completed evening, evening follows
today's morning. On closures, explicitly identify the last valid session and do not
create a fake open forecast.

State schema:
- version: research-state-v1; report_id; parent_report_id; updated_at_taipei.
- candidates: at most three entries with stable idea_id, claim, evidence (source + observed_at),
  status (WATCH / ACCEPT / REJECT), next_check, falsifier and change_reason.
- pending_checks: original prediction/action IDs still awaiting outcomes.
- corrections_applied: correction IDs and concrete adoption evidence.

Read the parent state first, update only for actual new evidence and preserve stable IDs.
If an old ledger lacks state, initialize from currently verified information and say
state_initialised_now; never fabricate historical continuity. Omit private holdings/costs.
This is one logical shared record with immutable per-report versions, not two independent
research lists or an additional mutable state file.

## Evidence and outcomes

Follow REPORT_CONTRACT.md and PROVIDER_POLICY.md: pin the data revision, distinguish
actual publication from collection time, respect 08:38/22:58 cutoffs and 08:40/23:00
targets. Supplemental late data must not qualify an original forecast. Missing inputs
cannot be invented. An experimental opening estimate needs an explicit reproducible
method and valid inputs; uncalibrated confidence is marked accordingly. The opening
experiment must not consume the entire research workflow.

Keep original ledgers create-only, exact-readback verified. Store complete prediction and
action rules with unique IDs and their ex-ante timing. Settling an individual valid item
does not require every unrelated dataset. PROVIDER_MATCHED is not OFFICIAL_DIRECT or
formal forecast eligibility. Unsupported/conditional rules remain for manual review,
not partial-rule parsing. No inferred precision, made-up costs, sample counts or causal
attribution. Original prediction scoring and report-quality scoring remain separate.

## Simplification acceptance

Replay the same historical inputs, retaining original N/A and source limitations; label
the compact rewrite retrospective, never a new scored historical forecast. Compare
decision-relevant coverage, unsupported claims, repeated content and reading cost.
A shorter rewrite proves only presentation changes. Judge research utility over subsequent
comparable reports and settled decisions. Maintained full-stack tools such as
ZhuLinsen/daily_stock_analysis are candidates for a controlled comparison, not installed
or assumed to satisfy Taiwan market coverage, live data or alpha requirements.

## Corrections from the actual 2026-11-05 morning report

AM-1105-TIME: Compare evidence by observation time, instrument and session. A completed
TX observation at 04:59 cannot establish Taiwan resilience against Korean/Japanese moves
observed at 08:27–08:28. Show the lag explicitly. Opposite signs alone do not justify a
neutral/mixed conclusion; give a main interpretation and competing explanation, with
a test that can distinguish them. Do not claim a contemporaneous futures/spot basis.

AM-1105-CHANGE: Absolute index/stock levels do not explain strength. Whenever describing
a completed US session, provide dated previous and current closes plus calculated daily
returns, from existing data where available. Distinguish broad-market gains from sector
weakness. Missing comparison inputs are explicit; never mix regular and extended hours.
For this historical report, prior ledger values imply Nasdaq +1.44%, SOX -3.13%, TSM ADR
-2.24%. A positive Nasdaq does not offset semiconductor weakness by simple averaging.

AM-1105-COVERAGE: A single delayed Nikkei observation must not erase the valid TOPIX,
Advantest and Tokyo Electron observations. Use available relevant data; label the missing
or delayed item only. In the actual report, 08:27 Advantest -9.00% and Tokyo Electron
-5.99% were present in the package but omitted from the analytical comparison.

AM-1105-DECISION: "Watch whether it stabilizes" is not a useful instrument conclusion.
Give the evidence for that instrument, what it changes, and the next measurable test;
if it changes nothing, say "no distinct signal" rather than add generic prose.
5483 foreign + trust buying is not sufficient to call accumulation: compare its negative
price return, total dealer-inclusive flow, five-session flow and same-source volume.
Do not infer a margin-call cascade solely from an ETF margin-balance increase.

AM-1105-LEARNING: Every active research candidate must name the target, comparison metric,
date/time horizon and reject condition. "Sustain relative strength" without definitions
does not qualify. A research test is not a trading rule or a backfilled forecast.
N/A opening forecasts are coverage failures to investigate, even when abstention is honest;
absence of a calibrated model cannot be solved by adding more N/A report fields.

AM-1105-LENGTH: Keep the actual reader-facing analysis compact. Technical contract tables,
last night's pipeline failure and ledger-writing success belong in a linked audit record;
put only a material exception and source/ledger links in the footer. Do not claim report
quality improved merely because ingestion became punctual.

These corrections are prospective. The original 2026-11-05 report/ledger is unchanged;
any rewrite or new test defined after that report is retrospective teaching, unscored.

## Opening forecast minimum viable delivery (2026-11-24)
On each eligible trading morning, use a numerical experimental center when verified prior TAIEX close exists, even if other sections are partial. V0-CARRY is the mandatory comparison benchmark, not directional skill. Prefer a directional experimental estimate using same-contract TX night/day return when verified; otherwise a verified completed TSM ADR return can be a separately labeled uncalibrated one-for-one transmission hypothesis, not a calibrated coefficient. Record formula, inputs, source dates, center and version before cutoff. Do not invent intervals or probabilities: mark them uncalibrated without suppressing center. Missing optional factors do not veto a valid benchmark. Preserve original ledgers and timing eligibility. Evening compares each original model with official open, signed error, MAE and direction; compare paired prospective samples. Teacher must pursue actual producer integration, source validation and settlement, not close the issue on this documentation change.

## Extreme moves: mandatory same-run event research (2026-11-24)
An extreme-return warning is a research trigger, never a reason by itself to suppress a forecast or stop analysis. In the same morning/evening run, immediately search timely issuer announcements, exchange data and independent reputable news for the affected ticker/index and session. Compare exact sessions and return definitions; distinguish corroborated price, confirmed catalyst, competing explanations and unresolved discrepancies. Record URLs and publication timestamps, explain transmission to Taiwan and incorporate corroborated moves in the experimental forecast. If unresolved, retain the valid baseline and explicitly identify the conflicting input; do not claim the move is false. Example 2026-11-24: Reuters https://www.reuters.com/world/china/global-markets-global-markets-2026-11-22/ and AP https://apnews.com/article/fcdf1bad36b4f81c90cbb0f33a2c5704 corroborate the AI rally after Huang's reinstatement. A warning alone is not completed research. Teacher checks same-run evidence and fixes missing research, not merely adds flags.
