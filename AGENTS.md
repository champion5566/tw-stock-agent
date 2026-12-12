# Project operating rules

This repository collects public market observations. Broker access is quote-only.

1. Read `docs/REPORT_CONTRACT.md` and `docs/OPERATIONS.md` before changes. `report_contract.py` owns executable timing and data checks: Taipei 08:38 cutoff/08:40 morning; 22:58 cutoff/23:00 evening. Morning collection never starts before 08:20.
2. Follow `docs/PROVIDER_POLICY.md` for every unresolved source/operational gap. Search existing modules, maintained packages, community implementations and official APIs before writing new infrastructure. Try and verify suitable independent alternatives; record failures, chosen source, fallback and target acceptance instead of leaving a primary-source failure as a permanent MISSING item. Record the selected solution and evidence in the PR. Keep required datasets and original prediction text intact.
3. Distinguish configuration, task start, collection, data validation, publication/readback, prediction-ledger persistence and user delivery. A green workflow establishes only executed steps. Local checks do not certify live providers or future schedules.
4. Never replace missing values with previous prices, use an ETF as the actual TOPIX index, mix source clocks/OHLC, or use after-cutoff observations as original pre-open inputs. Delayed reports remain visible and unscored as appropriate.
5. Public GitHub files contain public observations and non-personal predictions only. No position sizes, costs, account data, secrets or conversation transcripts. `preparation/requests` contains only schema, slot and timestamp.
6. Preserve existing prediction ledgers. Never reconstruct missing historical originals or bypass a blocked write. Reporting tasks create new ledgers only and verify exact text by readback.
7. Run `bash scripts/verify.sh` for meaningful code changes. Add regression cases for the actual failure. Before merging inspect the diff and actual CI result; after merging inspect actual source execution and reread published artifacts.
8. For work handoff record revision, checks run, actual run/artifact links, unresolved failures and next action. Keep scheduled acceptance separate from current-time preview. Platform delivery acknowledgment remains UNKNOWN without independent evidence.

Workflow references and upstream revision: `docs/ECC_ADOPTION.md`. No runtime plugin or self-learning hook installation is implied by these project rules.

## Multi-Agent Supervision & Guardrails

- **禁止隱匿錯誤**：任何工具失敗、檔案遺失、API 斷網或權限不足，立即停止並如實回報。保留工具錯誤與實際上下文，嚴禁用假資料、腦補數值或推測的測試結果繞過。若原始輸出含敏感資料，遮蔽該部分並明示。
- **唯讀紅線**：禁止修改既有正式帳本歷史紀錄、原始晨夜報存檔與排程時間。所有 Agent 變更必須從獨立分支以 Draft PR 交付。經審核合併後，Actions 摘要同步只可自動發布 `logs/latest_run_summary.md`。
- **交接證據鏈**：每次修改或排查結束，列出最後一個成功的步驟、第一個失敗或無法驗證的步驟、實際執行的測試指令，以及原始輸出。附 Commit SHA、Run ID 和檔案路徑。外部審查者可從 `logs/latest_run_summary.md` 讀最近執行狀態，再沿連結核對。
- 所有 PR（含 Codex 產出）必須完整填寫 `.github/pull_request_template.md`。將未執行的測試、未驗證事項和限制留在指定欄位。

## 隨選現況報告

使用者說「我要現況報告」、「現在給我一份報告」或「跑一下現況」時，直接執行 `python adhoc_briefing.py`。只用沙盒輸出，禁止寫入 `ledger/`、commit 或 push。用台灣繁體中文回覆，附上完整 `out/adhoc/briefing-latest.md`、從 `briefing-latest.json` 核對的資料時間與缺件摘要，以及 `git status --short` 的結果。

## 三 AI 共用交接區

開始工作前先讀 `docs/ai-collab/CONTINUITY.md` 和 `docs/ai-collab/NEXT_ACTION.md`，核對現有證據、既定決策與下一步。收尾先更新這兩個檔案，再開 PR；單次交接使用 `docs/ai-collab/HANDOFF.md` 範本。只寫已驗證事實，未驗證內容標 `ASSUMPTION`；不得記錄私人部位、股數、成本、損益、帳戶、密碼、憑證值、私人 prompt 或對話。

## 互動修復與稽核入口

處理修復工單時，從 repo 根目錄執行 `python -m scripts.repair_session --mode interactive`。依輸出的下一個可執行動作補證據，再用 `--attempts` 指向本次紀錄重查。排程 Teacher Evidence Audit 由 `report_handoff.py` 呼叫同一個 gate。CONTINUE 仍有待辦，WAIT 表示已提供當次阻擋與重試條件或有持久阻擋證據。此入口只讀取工單與嘗試紀錄。
