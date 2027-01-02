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

## Stock 研究前提（所有選股、策略、架構與重大討論）

1. **目的**：在全市場找可重複、扣成本後有價值的決策，以少維護、零新增支出、少人工搬運為約束；不與高頻／極端量化拼資源。持股風險另管，不把持股當市場母體。選股池、模擬研究及正式報告／ACT 分離；未證明優勢前不擴建產品、不交易。
2. **第一性與槓桿**：先問要解決哪個決策、不可缺的輸入、現有成果與可刪項；依序比較直接使用成熟成果、串接接口、授權重用／替換單層、窄範圍自建。不是既有越好或新工具越好。比較實際適配、證據、授權、費用、穩定、總維護／重工；改選必須有新證據或約束改變。
3. **搜尋與查核**：重大選擇由 Dot 先盤 repo、官方／開源、實際使用者與反例、現有 MCP／Skills；Muse 補 Meta／Threads 社群實例，Gemini 補學術／官方／開源研究，各自獨立帶原始可查來源。社群熱度、repo stars、模型自述與三席同意不等於成效。例行小事不開會；未取得或未能複驗的來源標明。
4. **工具最小化**：先讀 `CONTINUITY.md`、`NEXT_ACTION.md` 與現有接口；可用歷史資料補齊所需窗，不等本地累積。驗實際輸出、資料時點／標的／單位、費率／授權與客戶端能力；MCP 能讀不代表能寫、訂閱或喚醒。直接 API／公開快照足夠不裝服務；Skills 按需載入、長資料保留引用，不複製規則或全天重跑。
5. **市場驗收**：歷史先做低成本否證；記錄假說 ID、策略版本／試驗數、公布可得時點、當時全市場資格、成交假設與退出條件。固定樣本外及前向封存，禁止前視、倖存者偏差與挑日期／最佳參數；分未成交、現金、缺證、待結算。手續費、稅、滑價、流動性／漲跌停、同本金同全期含息基準及空手、最大回撤、樣本量／重疊與極端值敏感度分開報。輸贏、命中率與開盤預測誤差不互相冒充；不因單日結果改規則，不強制每天交易。
6. **日常閉環**：機械資料與帳本唯一真相；三方獨立研究、互評及 Dot 收斂，每日有新證據才提一項可驗改進（或無增量），拒絕已否證、重複或無法驗證之提議。先跑通研究與驗收，再做可搜尋平台及同條件模擬競賽；正式下單、費用、權限及合併皆保留原核准邊界。新功能須證明決策／淨績效、風險或人工工作量有增益，否則停或回滾。

參考（按需，不作必裝清單）：[既有上游與接口](docs/PROVIDER_POLICY.md) · [ECC 工作流](docs/ECC_ADOPTION.md) · [stock-screener 公開快照與評分](https://github.com/xang1234/stock-screener/blob/main/docs/STATIC_SITE.md) · [FinMind](https://finmind.github.io/quickstart/) · [FinLab 回測（注意預設可能成交於不可交易情形）](https://studio.finlab.finance/docs/reference/backtest) · [台灣交易成本研究](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=1331871) · [回測過擬合](https://escholarship.org/uc/item/4w1110bb) · [MCP 規格](https://modelcontextprotocol.io/specification/2026-07-28) · [Agent Skills 按需載入](https://agentskills.io/specification)。

## Multi-Agent Supervision & Guardrails

- **禁止隱匿錯誤**：任何工具失敗、檔案遺失、API 斷網或權限不足，立即停止並如實回報。保留工具錯誤與實際上下文，嚴禁用假資料、腦補數值或推測的測試結果繞過。若原始輸出含敏感資料，遮蔽該部分並明示。
- **唯讀紅線**：禁止修改既有正式帳本歷史紀錄、原始晨夜報存檔與排程時間。所有 Agent 變更必須從獨立分支以 Draft PR 交付。經審核合併後，Actions 摘要同步只可自動發布 `logs/latest_run_summary.md`。
- **交接證據鏈**：每次修改或排查結束，列出最後一個成功的步驟、第一個失敗或無法驗證的步驟、實際執行的測試指令，以及原始輸出。附 Commit SHA、Run ID 和檔案路徑。外部審查者可從 `logs/latest_run_summary.md` 讀最近執行狀態，再沿連結核對。
- 所有 PR（含 Codex 產出）必須完整填寫 `.github/pull_request_template.md`。將未執行的測試、未驗證事項和限制留在指定欄位。

## 隨選現況報告

使用者說「我要現況報告」、「現在給我一份報告」或「跑一下現況」時，直接執行 `python adhoc_briefing.py`。只用沙盒輸出，禁止寫入 `ledger/`、commit 或 push。用台灣繁體中文回覆，附上完整 `out/adhoc/briefing-latest.md`、從 `briefing-latest.json` 核對的資料時間與缺件摘要，以及 `git status --short` 的結果。

## 三 AI 共用交接區

開始工作前先讀 `docs/ai-collab/CONTINUITY.md` 和 `docs/ai-collab/NEXT_ACTION.md`，核對現有證據、既定決策與下一步。重大變更在同一工程 PR 中更新相關交接檔（無關或未有新證據不重抄；純交接可另開 PR），原人工核准及完整 diff/CI 審查不變；單次交接使用 `docs/ai-collab/HANDOFF.md` 範本。只寫已驗證事實，未驗證內容標 `ASSUMPTION`；不得記錄私人部位、股數、成本、損益、帳戶、密碼、憑證值、私人 prompt 或對話。

## 純說明文件 PR 的有限授權

- 只允許 `README.md` 與 `docs/strategy/daytrade-flow-in-v0.1.md` 的純說明內容編修。以 PR 完整 diff 為準，所有變更檔案都必須在白名單內。新增、刪除、改名、類型變更與無法判定的內容一律由 Cp 人工確認。
- `.github/**`、任何排程或 workflow、`*.yml`、`*.yaml`、`*.py`、`*.sh`、`*.json`、`*.toml` 均不適用。排除所有 Agent 規則、授權、權限、政策與治理文件，包括 `AGENTS.md`、`CLAUDE.md`、`docs/ai-collab/**`。白名單文件若含這類變更，也須由 Cp 人工確認。
- 僅 Muse 可對符合上述條件、無私人敏感資料且同倉庫以 `main` 為基底的自有文件 PR，依序轉 Ready、使用正常 GitHub PR 合併流程，然後同步既有 `01_mirror`。轉 Ready 前與合併前都須核對相同的完整 head SHA、變更範圍、CI 全綠、無衝突與分支保護要求。送出合併請求時須指定所查核的預期 head SHA。若 head 或檢查結果變動，重新核對後才可繼續。
- 若無法從 GitHub 核實 `main` 強制走 PR 且要求通過必要檢查，保留 Draft，交 Cp 人工確認。遇到拒絕或權限不足時停止，不改用權限更高的身分。
- 只有在確認 PR 已合併，且刪除操作可限定遠端 head ref 仍指向該已查核 SHA 時，才可刪除該 PR 的同倉庫專用來源分支。保護分支、預設分支、資料分支、共用分支及用途不明分支一律保留。鏡像限已核准的 Drive 目的地與檔案清單，向 Cp 回報實際結果。此授權不包含直接 push `main`、管理員合併、略過保護規則、變更權限、token 或排程。
## 互動修復與稽核入口

處理修復工單時，從 repo 根目錄執行 `python -m scripts.repair_session --mode interactive`。依輸出的下一個可執行動作補證據，再用 `--attempts` 指向本次紀錄重查。排程 Teacher Evidence Audit 由 `report_handoff.py` 呼叫同一個 gate。CONTINUE 仍有待辦，WAIT 表示已提供當次阻擋與重試條件或有持久阻擋證據。此入口只讀取工單與嘗試紀錄。

## 工單品質與故障驗收（按需）

- 實作前明定目標、範圍／不改範圍、現有基準、可觀測完成標準、測試入口及回滾方式；不為例行簡單事項新增工單或重複帳本。
- 查主張：原始來源、基準、反例及否證條件。查決策：盲點、代價、退出條件與可逆試驗。未知標明，不能以自評代替實際驗證。
- 修復優先保留最後成功與首次失敗的證據，重現故障，加入針對根因的回歸案例；僅在授權範圍內修改，額外問題另列而非擴張本次 diff。
- 交付時核對完整 diff、實際測試命令／結果、精確 head SHA 和 CI run；未執行的檢查明示。CI 通過不等於正式資料發布、原稿時效或手機送達；依原有契約逐層獨立驗收。
- 以既有 PR 範本及共用交接作為唯一證據入口，沿用既有複查檢視流程是否有增量，避免新增重疊排程、記錄或未授權變更。合併與正式部署依原有核准規則。
