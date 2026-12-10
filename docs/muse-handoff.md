# Muse（Meta阿姨）交接：tw-stock-agent

查核日：2026-12-10；這是當日早上快照，不代表尚未發生的 12/10 夜報結果。Repository：`champion5566/tw-stock-agent`。查核 main：`9a0b2622d646a7da4e6368de987e368c33fc5f9e`；資料分支：`4a5311dbed87dc6be82232da26a5532f969da7c8`。以下是處置建議，本 PR 只新增文件，未刪分支、關閉議題、合併程式或改排程。

## 目的與責任邊界

收集可稽核的公開台、美、日、韓市場資料，供晨夜報與台股開盤模型使用；保留來源時鐘、完整度、不可覆寫的原始預測與獨立事後評分。券商 SDK 只讀報價，不下單。研究模型仍未校準，不把回放當正式預測或宣稱有預測優勢。

讀取順序：[REPORT_CONTRACT](REPORT_CONTRACT.md)、[OPERATIONS](OPERATIONS.md)、[PROVIDER_POLICY](PROVIDER_POLICY.md)、[REPORT_PLAYBOOK](REPORT_PLAYBOOK.md)。可執行時間契約在 `report_contract.py`。舊 issue #24 的 08:50／08:45 是歷史設定，現在以 08:40／08:38 為準。平台任務是否啟用與送達不能僅從 GitHub 推定。

公開文件只含工程與公開市場證據。私人報告草稿的驗證留在私人執行環境；不得把持倉、股數、成本、損益、帳戶、憑證值、私人 prompt 或對話搬進 repo、PR 或 Actions artifact。

## 晨夜報怎麼跑

時間均為 Asia/Taipei；workflow cron 使用 UTC。

1. 晨間 08:20、夜間 22:50 的外部準備任務，建立 `preparation/requests/YYYY-MM-DD/{morning,evening}.json`，只含 schema、slot、時間戳。`cross-market.yml` 的 push 事件交由 `scripts/preparation_gate.py` 驗證；建立檔案不等於跑完。
2. 原生備援：跨市場 08:30／08:35、22:52；05:35 週二至六收完成夜盤。`market-data.yml` 另於 08:25／22:15 背景刷新台股，並分開跑研究及 ledger review。
3. 正式 Cross run 自行收台股 `collect_market.py` → `market_context.py` → 晨間亞洲時間窗對齊 → `collect_cross_market.py` → 唯讀 `collect_shioaji_night.py`。晨間會讀既有夜盤證據並由 `reuse_night_observation.py` 重用；完成夜盤是歷史觀測，不是晨間即時 Tick。
4. `report_scenarios.py` 依欄位、來源日期及時效產生 `reports/YYYY-MM-DD/{slot}.json`。晨報截止 08:38、目標 08:40；夜報截止 22:58、目標 23:00。缺件仍呈 PARTIAL。晨間合格開盤模型另嘗試鎖帳；鎖帳失敗不會阻止資料包發布，需另外查。
5. `scripts/publish_snapshots.sh`／overlay 發布到 `data/snapshots`，保留 observation、publication observation 與及時正式包；PREVIEW 不發布正式包。工作流程再次讀回日期／slot。消費者仍需釘住資料 commit，檢查檔案變更 commit 的實際發布時間，不能拿 pre-push 時戳代替。
6. 私人報告端讀資料包、上一份原始 ledger，新增不含個資的 `predictions/YYYY-MM-DD/{slot}.md` 並精確回讀；不覆寫、不補造。Teacher Evidence Audit 在 Cross 完成、18:30 原生排程及指定程式變更時執行，產生公開 handoff、daily audit、model scoreboard；私人 19:00 老師是否執行要另查平台。

每層分開驗收：觸發 → 收集 → 資料 → 發布 → ledger → 報告輸出 → 通知 ACK。綠色 Actions 只證明已執行步驟；無獨立送達證據，ACK 維持 UNKNOWN。

## 截至查核時正常與未完成

可重查的最新資料：[固定資料 tree](https://github.com/champion5566/tw-stock-agent/tree/4a5311dbed87dc6be82232da26a5532f969da7c8)。

| 證據 | 已正常 | 仍壞著／未驗證 |
| --- | --- | --- |
| `reports/2026-12-10/morning.json`，08:28:20 產生；[Cross 48438807436](https://github.com/champion5566/tw-stock-agent/actions/runs/48438807436)，push，success | 六檔必要台股、總體、九項美股前收、完成 TX 夜盤與 cutoff 全 PASS；真正 TOPIX 與其餘亞洲項目 PASS | 日經 DELAYED，asia_open PARTIAL，整包 DATA_PARTIAL。不可說亞洲已全面修好 |
| `reports/2026-12-09/evening.json`，22:53:11；[Cross 48328968064](https://github.com/champion5566/tw-stock-agent/actions/runs/48328968064)，push，success | 台股、總體、八項其他美股、TX live、cutoff PASS | VIX DELAYED，us_intraday PARTIAL，整包 DATA_PARTIAL |
| [Teacher 48440050630](https://github.com/champion5566/tw-stock-agent/actions/runs/48440050630)，success；`evaluations/daily-audit-latest.json` 08:28:57 | 公開稽核及 scoreboard 產生鏈存在 | 12/10 收盤比較仍 PENDING／AWAITING_OFFICIAL_AND_REPORT_CLOSE，晨間尚未收盤是合理待定，不是通過 |
| 開盤模型與 `docs/repair_queue.json` | V0–V3 產生、官方結算參考及正式／replay 分離已有程式；queue 有 11/25 原稿與獨立結算驗證 | 模型 `UNCALIBRATED`；資料包 formal_sample_eligible=false；不能用單一歷史案例聲稱改善。queue 的 PR 階段可能落後 main，逐項重查 |
| 發布與報告消費 | 上述正式包已從固定資料 ref 讀回 | 包內 parent_ledger_status=NOT_CHECKED、delivery_status=NOT_ACKNOWLEDGED；本次未查私人平台執行與 ACK，不能宣稱準時送達 |

11/16 夜報缺包事故仍未完整結案：queue 記錄第一個可證明缺口是 22:58 前無可見 acquisition run／準備請求；稍後 run `43907643571` 已跨日，不能拿來補原時點。仍缺原始 scheduler occurrence／排隊或丟棄紀錄及準備任務嘗試寫入軌跡。新的成功包不會倒推修復歷史事故。`logs/latest_run_summary.md` 停在 11/30，不能作 12/10 即時狀態。

## 四個分支能否刪

比較方式：`git rev-list --left-right --count origin/main...origin/<branch>`，並檢查 main 之外 commits 與 merge-base diff。以下均不是「已全數祖先合併」；要保留有用證據後刪除，不直接 merge 舊實驗到 main。

| 分支／head | main 獨有／分支獨有 commits | 建議與理由 |
| --- | --- | --- |
| `agent/live-night-probe-20261021`／`b45c61e` | 174／1 | 可刪：只改舊 Fugle probe 的分支觸發；目前正式 TX 走 Shioaji／官方資料。保留 SHA／既有實驗紀錄即可，不應恢復舊觸發 |
| `agent/reuse-finmind-futures-20261021`／`f4f31a0` | 175／2 | 先歸檔再刪：唯一內容是 `probe_futures_provider.py` 與 FinMind probe workflow；現行正式期貨路徑已不同。若需保存無 token 試驗，放 experiments 並記原 SHA；不是待上線功能 |
| `agent/shioaji-quote-probe-20261021`／`45bb543` | 174／5 | 先歸檔再刪：獨有 `probe_shioaji_quote.py`、probe workflow 與 login 修正歷史；正式共用 `shioaji_quotes.py`、collectors 已接手。留下故障階段及 SDK 相容證據即可，不合併舊 adapter |
| `docs/repair-state-20261117`／`fdd4d82` | 108／1 | 先移轉缺口再刪：獨有 `docs/REPAIR_STATE.md` 五項舊台帳；以現有 queue＋本文件為單一交接入口。保留 ETF 原價錯誤追蹤、日經、11/16 事故及私人草稿邊界；不能因文件舊就把未驗收事項標 VERIFIED |

刪除前再核對 head 未移動、是否有新增引用或 PR；這份建議不授權改動歷史資料分支。

## 九個 open PR 的處置

全部在 12/10 查核時仍 open。下表依 PR 實際 patch 與 main 判斷，並非僅照標題；真正合併前須更新到 main、確認 diff、exact-head CI，再做相同目標時段的發布與消費驗收。

| PR | 建議 | 理由／等什麼 |
| --- | --- | --- |
| [#76](https://github.com/champion5566/tw-stock-agent/pull/76) V1 return mapping / cohorts | 保留比對，優先關掉重複部分 | main 的 `opening_baseline.py` 與 12/10 包已是夜盤／同月日結算映射到現貨前收；不能再把整支舊分支當未部署。核對 cohort、as-of、SDK 測試是否仍有獨有價值，僅移植缺件再關。11/25 replay 誤差更大，不宣稱改善 |
| [#61](https://github.com/champion5566/tw-stock-agent/pull/61) agent readiness | 建議關閉／擱置 | 只測憑證存在，不證明引擎、授權或計費可用，正式管線無需它。若未來啟用官方 agent，再獨立審查認證、成本及權限；不能推論訂閱涵蓋無人值守 inference |
| [#57](https://github.com/champion5566/tw-stock-agent/pull/57) shared supervisor | 留作可選合併 | 有獨有 repair_session CLI 與 mode 一致測試；目前 main 有 supervisor 但無此入口。先確認實際互動／排程呼叫者會採用，更新 AGENTS 合併衝突；CLI 本身不會啟動 AI 或保證持續工作 |
| [#45](https://github.com/champion5566/tw-stock-agent/pull/45) Nikkei rejection diagnostics | 留著修整後合併 | 新增 fallback 時效判定與拒收原因，main 尚無這些診斷欄位。取與原報告 fingerprint 相符的 11/20 08:28 輸入重現；舊 artifact 若到期則明記缺證，另做可重現測試及下一個日本開市晨間驗收。12/10 仍 DELAYED；假日 MARKET_CLOSED 不算新鮮 fallback 成功 |
| [#44](https://github.com/champion5566/tw-stock-agent/pull/44) VIX delayed | 不按現 patch 合併，重寫或關閉 | 描述稱只容許 15–30 分鐘延遲，patch 卻把 VIX 從 gate 全面排除，連 missing／stale 也不阻擋。需明確契約決策，只對允許區間非阻擋，其餘照常失敗，保留 DELAYED 標籤與負向測試；現行夜報仍 PARTIAL |
| [#43](https://github.com/champion5566/tw-stock-agent/pull/43) preview isolation | 建議關閉為已被取代 | main publisher 已有 `PREPARATION_KIND != 'PREVIEW'`，且有 bundle 成功條件。它不解釋 11/16 原生排程延誤；關 PR 不代表關事故 |
| [#42](https://github.com/champion5566/tw-stock-agent/pull/42) partial on failure | 建議關舊 PR，必要時另開最小補件 | main build／validation 已採 `!cancelled()`＋validated collect，publisher 依 bundle outcome 發布，可跨 collector failure。舊 patch 的 always 條件較粗，不能覆蓋新 gate。先做 failed-collector replay，若仍有缺口只修缺口，不以健康 run 冒充故障路徑驗收 |
| [#31](https://github.com/champion5566/tw-stock-agent/pull/31) Asia every 10m | 建議關閉，需盤中功能時重開 | 另外增加每十分鐘排程、資料 branch 寫入與維護面；main 已有 regional sources／手動盤中入口。patch 的 `^TOPX` 未驗證，依賴與八項完整度也需補查。無新增排程需求時不合併 |
| [#28](https://github.com/champion5566/tw-stock-agent/pull/28) exceptional closure | 暫留待官方證據，不能直接合併 | main 尚無 exceptional closure 表，但 patch 的颱風說法只有泛用首頁／新聞文字，無可定位公告，且測試使用 pytest 而現行 CI 是 unittest discover。先核實 2026-10-23 是否真的休市及 10/26 日曆，再決定修正或關閉；不得把 PR 敘述當官方事實 |

## 三個 open issue

| Issue | 建議 | 結案門檻 |
| --- | --- | --- |
| [#41](https://github.com/champion5566/tw-stock-agent/issues/41) evidence-gated maintenance | 保留 open，作目前主追蹤 | 11/16 缺口的可定位證據、missing/stale/wrong-date 負向路徑、實際晨夜完整生產鏈與消費回讀。先用 deterministic checks；付費 agent 是另案，不是結案前提 |
| [#24](https://github.com/champion5566/tw-stock-agent/issues/24) 舊架構交接 | 建議移轉殘項後關閉為 superseded | 已合併工作不要重做；將送達 ACK、例外交易日曆、歷史快取／保存政策未完成項明列到 #41 或獨立 issue，連回本文件。移轉完成前不直接關掉 |
| [#13](https://github.com/champion5566/tw-stock-agent/issues/13) ledger／freshness P0 | 保留 open 待連續驗收 | 原要求連續五個交易日晨夜報精確讀回上一原稿、無空 JSON PASS、於報告時重算 age、公開輸出無私人資料。已有防呆程式不等於五日證據齊備；本次未蒐集完整平台鏈，不標完成 |

## 根目錄與 workflows 減噪建議

先做獨立整理 PR，保留生產入口，逐批更新 import、CLI 路徑、README 及 workflow 呼叫，跑 `bash scripts/verify.sh`；不要把搬檔與來源修復混成一次。歸檔只縮短導航，不會縮小 Git 歷史；資料分支瘦身需另外設計保存／匯出政策，不重寫帳本。

| 範圍 | 建議 |
| --- | --- |
| 根目錄 `probe_fugle_tx.py`、`probe_sources.py`、`probe_ieobserve_telegram.py`、`probe_ieobserve_twscrape_noauth.py` | 歷史 probe 歸檔至 `experiments/probes/`；Telegram probe 被 `tests/test_ieobserve_telegram.py` import，先調整測試／封裝，不可直接刪 |
| `audit_ieobserve_free_x.py`、`audit_ieobserve_meta.py`、`audit_ieobserve_sources.py`、`verify_ieobserve_oembed.py` | 一次性來源調查，歸檔至 `experiments/ieobserve/`，附原 SHA、用途、非正式來源聲明；無唯一證據且確認無引用的重複輸出才刪 |
| `docs/experiments/` 舊報告、`logs/latest_run_summary.md` | 歷史證據保留，README 只放入口；summary 標明最後更新日，避免冒充即時。不要為美觀刪舊原稿 |
| 核心根目錄 Python | collectors、shared quote/calendar/snapshot、report/ledger/model、teacher/supervisor 為正式依賴，不是檔案多就算雜訊；若要 package 化另開結構重整 PR |
| `.github/workflows/cross-market.yml`、`market-data.yml`、`quality-gate.yml`、`teacher-audit.yml` | 保留正式生產與 CI 主幹；不得任意刪 cron 或改時間 |
| `adhoc-briefing.yml`、`intraday-on-demand.yml`、`manual-report-checks.yml` | 保留有明確使用者入口的手動工具，README 分組，不稱已送達服務 |
| `fresh-report-cycle.yml`＋`preview-market-collection.yml` | 有 reusable workflow 依賴，成對保留或一同歸檔；先確認 cycle 驗收是否仍使用。不能只搬被呼叫者 |
| `scenario-experiment.yml` | 較舊三情境試跑入口，與新 cycle 重複；先核對輸出路徑／契約仍有效，若無獨有驗收價值可歸檔至 `experiments/workflows/`（移出 Actions 掃描目錄） |
| 4 個舊分支裡 Fugle／FinMind／Shioaji probe workflows | main 已不在，不用再次刪 main；歸檔 YAML 只作證據，勿重新掛入 Actions。#31／#61 尚未合併的 workflows 也不是現有排程 |

## Muse 接手的第一輪

1. 先釘住最新 main／data SHA，重讀當日包與發布 commit；別依賴舊 summary 或 queue 階段。
2. 優先 #45 日經、#44 契約不一致，以及 #13 五日 ledger 驗收。#76 做差異去重，#43／#42 確認替代後收掉舊 PR。
3. 每次修復記錄最後成功步驟、第一個未驗證步驟、測試原始結果、PR head／CI、正式目標時段 run／資料 ref／消費證據；缺 ACK 照實 UNKNOWN。
4. 整理 probe 和 workflows 另開小 PR；這份交接先不執行任何刪除。

本次最後成功步驟：讀回上述固定資料分支的晨夜包、daily audit，並比對九個 PR patch、三個 issue 及四個 branch 獨有 commits。第一個無法由本次證據確定的步驟：私人平台報告輸出與通知 ACK，以及尚未發生的當日夜報。本次為文件變更，未重新呼叫 live providers、未觸發報告或改既有正式原稿。

## 2026-12-10 整理 PR：歸檔與舊台帳移轉

本次從 main `9a0b2622d646a7da4e6368de987e368c33fc5f9e` 整理；歸檔索引見 [experiments/README](../experiments/README.md)。本節補充前述建議，未刪分支、未關 PR／issue、未改排程或時間。獨立整理 PR 帶入 #82 的交接文件以確保 main 尚未合併 #82 時連結仍有效；兩 PR 合併時保留本節。

| 原分支 SHA／台帳項 | 移轉結果與驗收邊界 |
| --- | --- |
| `f4f31a0` | FinMind probe 與 YAML 歸檔至 `experiments/finmind-futures-20261021/`，不重新掛入 Actions |
| `45bb543` | Shioaji probe 與 YAML 歸檔至 `experiments/shioaji-quote-20261021/`；login 修正歷史另記於索引 |
| `b45c61e` | 僅舊 Fugle probe 分支觸發差異，不複製檔案；本 PR 合併後 Muse 可再刪孤兒分支，本次未刪 |
| `fdd4d82` ETF-1105 | queue `stock-close-regression.legacy_register`；保留 006208：229.20 vs 228.55、00631L：31.23 vs 30.85 舊價差異追蹤，仍等 fresh producer 六檔顯示收盤價對照，不新增 VERIFIED |
| `fdd4d82` NIKKEI-FRESHNESS | queue `nikkei-fresh-fallback.legacy_register`；仍 OPEN，需正式晨間新鮮 fallback 驗收 |
| `fdd4d82` US-REGULAR-CLOSE | queue 新增 `us-regular-close-table-adoption`，stage OPEN；舊 VERIFIED_FOR_TABLE_ADOPTION 僅存 historical_state，保留 PR38／11/12 表格採用範圍，不視為新驗證 |
| `fdd4d82` DRAFT-CHECK | queue `private-draft-validation.legacy_register`；仍 OPEN，私人草稿留私人端，公開 Actions 無存取能力 |
| `fdd4d82` EVENING-PUBLICATION-1116 | queue `evening-publication-gap.legacy_register`；保留 PR40／CI 證據，現有更深調查不被舊台帳覆蓋，仍 OPEN |

`scenario-experiment.yml` 本次保留：它仍獨有實際 intraday `fresh_stocks > 0`、`shioaji_selected > 0` 驗收；`intraday-on-demand.yml` 只收集／發布，fresh cycle 僅晨夜／teacher，離線測試也不能證明 live SDK 選用。未滿足「確認無獨有驗收價值」條件，不移出 Actions；其他指定保留 workflows 全部維持原檔。
