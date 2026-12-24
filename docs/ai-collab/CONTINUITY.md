# 三 AI 共用延續紀錄

## 寫入規則

- 此檔保存跨工作階段的事實與決策；下一步的順序放在 [NEXT_ACTION.md](NEXT_ACTION.md)，單次交接使用 [HANDOFF.md](HANDOFF.md)。
- 開始前先讀此檔與 NEXT_ACTION.md，核對目前分支、版本及證據；收尾先更新兩檔，再開 PR。
- 各區最新紀錄在前，寫明日期、時區、狀態、證據 commit SHA 或檔案路徑（可釘版本時使用 `SHA:path`）。範本的尖括號內容須替換，不得當成事實。
- 只把已驗證內容寫成事實；未驗證推測一律標 `ASSUMPTION`，附查證方式。未執行的測試明寫未執行，不能把 CI、發布或送達混為同一完成狀態。
- 保留歷史脈絡；新證據推翻舊說法時，新增更正並連回原紀錄。決策被較新明確需求取代時，記取代日期與依據，避免照舊方案改錯。
- 不寫私人部位、股數、成本、損益、帳戶、密碼、憑證值、私人 prompt 或對話；證據只連結可公開的工程資料。

## 做完

<!-- 最新在前；只有符合驗收條件才放這裡。 -->

- `2026-12-24 20:58 Asia/Taipei`｜#130 經 Cp 核准合併 `39343f7a66c6050b25a0006b1c7d6f901ed6e421`；已驗 head `3547f20fc5b72418b77830220141cb5975af1b5e` 與 main 7/7 blob 一致。12/24 canonical `438b7ea6a7e259984cf0fdf55fbc2e75389c45d8:reports/2026-12-24/morning.json` 真實完成收盤9/9，合格前收報酬0/9，舊表價0/9；離線重播新表價9/9、報酬仍0/9、opening_forecast 全值不變。本機 `bash scripts/verify.sh` 298 tests OK；[PR CI](https://github.com/champion5566/tw-stock-agent/actions/runs/51487807279) success；[唯讀預覽](https://github.com/champion5566/tw-stock-agent/actions/runs/51487807284) 五 jobs success、兩次 9/9 價、4/9 合格報酬、publish skipped（不是盤前證據）。合併後 [Quality Gate](https://github.com/champion5566/tw-stock-agent/actions/runs/51589869004) 與 [Cross Market](https://github.com/champion5566/tw-stock-agent/actions/runs/51589868892) success，後者採集與發布 skipped。原當次 Yahoo 前收未取得原因 UNKNOWN；新診斷有待下次合法晨報。未改權重、來源、正式排程、歷史與策略。
- `2026-12-24 Asia/Taipei`｜12/24 晨包08:28:23、原稿08:44:52（晚292秒），12/23 夜稿23:05:03（晚303秒）；前夜原稿 `a4d228cd126c51712a517d128a530b837717623e:predictions/2026-12-23/evening.md`，晨稿 `2d3daaad35a0ea74a9de89437c24db66b787ca86:predictions/2026-12-24/morning.md` 讀回父鏈、三假說、預測與封存中心一致；手機 ACK UNKNOWN。12/23 首份 facts 與 canonical `590825ca6647c2ce4fcb3be7e1365a42b738d86d` 同 commit、bytes hash 驗證。12/23 盤中0/28，唯一 run [51270104548](https://github.com/champion5566/tw-stock-agent/actions/runs/51270104548) 14:52:19 啟動、時窗外 SKIP；研究早包14:19非盤前。保留 #41 與盤中根因追蹤，不視為全修復。

- `2026-12-23 00:17 Asia/Taipei`｜#128 已由 Cp 批准並合併（`19382c5ed96f3f1302e5c17f48bf58a5beab859b`），5 個變更 blob 與已驗證 head `bbea28c7a13eb728c57d674f4cd8d08210630d78` 一致；新增獨立機械底稿 `facts/YYYY-MM-DD/{slot}.json` 與 canonical bytes SHA256、同 file-changing commit 稽核。只產生及時正式新包，非 AI 原稿、不補歷史、不認證手機送達。真實 12/22 夜包離線重播成功，完整本機 293 tests OK；[Quality Gate](https://github.com/champion5566/tw-stock-agent/actions/runs/51102539785) 293 tests OK，[Teacher Audit](https://github.com/champion5566/tw-stock-agent/actions/runs/51102541094) success。合併後 [Quality Gate](https://github.com/champion5566/tw-stock-agent/actions/runs/51102990838)、[Teacher Audit](https://github.com/champion5566/tw-stock-agent/actions/runs/51102991072) success；[Cross Market](https://github.com/champion5566/tw-stock-agent/actions/runs/51102991052) success 但 Build report／Publish snapshot skipped，未跨窗補造。首次正式新底稿待 12/23 晨報。
- `2026-12-22 23:13 Asia/Taipei`｜12/22 夜報備料 main `0ceb9d6899be595da58369012e3c629116a239cc` 22:51:04、[Cross Market 51087497676](https://github.com/champion5566/tw-stock-agent/actions/runs/51087497676) success；第一份 canonical `fad84aa882e321463f178211ad7d248ccde14617:reports/2026-12-22/evening.json` 22:53:45 發布。#124 備料路徑當夜通過，但實際請求在原合法時窗（不單獨證明提前等候分支）。夜報 AI 22:57:46–22:58:40 有私人輸出，公開原稿 NOT_ATTEMPTED；同一引用 `758fdb7dd7be051d90c56ef09478f1bd6cb4fced` 的 `evaluations/daily-audit-latest.json` 有夕包 PASS、首次發布 22:53:45；夕包 cutoff PASS，晨原稿存在，晚原稿缺。不是資料缺失或 API 拒寫：未呼叫寫入，正式交接仍未完成，手機 ACK UNKNOWN。
- `2026-12-22 19:22 Asia/Taipei`｜#125、#127、#126 分別合併 `10d5bb005c3ef510c4e6d74a6fabc18da273f046`、`2bbb034d832298f65e6813ca22b41da29e9937bb`、`408319c18b59cdd585f1c9990f8b56bcb4390435`。#125 原稿時效與適格鎖定獨立稽核 [51044366098](https://github.com/champion5566/tw-stock-agent/actions/runs/51044366098) success：近五日包準時 8、原稿準時 1／遲到 4／缺 4／未到時 1，父鏈驗證 3；手機送達 UNKNOWN。#127 研究因子 completed-session as-of 修復：離線 6 時窗日期覆蓋 0/9→9/9；合併後 [Quality Gate 51044440135](https://github.com/champion5566/tw-stock-agent/actions/runs/51044440135) 286 tests OK、[Research 51044440239](https://github.com/champion5566/tw-stock-agent/actions/runs/51044440239) success，19:22:22 真實盤後 `research-evening.json` blob `cebf460dcc1ac2f6a176418cd58985f0e0654f7f` 順利；as_of 12/22、日線／法人／SMA60 各 9/9；融資 0/9 因來源 12/21 正確拒絕。是盤後資料，不是盤前或正式 23:00 報告。下方本日稍早的待審文字為歷史狀態，以上合併已取代。

- `2026-12-22 11:17 Asia/Taipei`｜PR #124 已合併（`5c69d97e0cd6c0920f55367d1dcf31be2daaf388`）｜夜報備料請求可於 22:45–22:49 提前送達，runner 等到 22:50 才允許採集；22:58 截止與 23:00 目標不變。Quality Gate [50961362003](https://github.com/champion5566/tw-stock-agent/actions/runs/50961362003) 通過；首個實際晚間驗收仍待 12/22 出報。
- `2026-12-22 14:59 Asia/Taipei`｜正式晨包與四模型 lock 可回讀，`f5789264aaa040830e1a2386b8cfbe5e12a921f3:ledger/opening/2026-12-22.json`；晨包首次發布 08:28:25，晨報原稿 `ea7ae36aba8486c126c87a9d5fecf2703637dfc0:predictions/2026-12-22/morning.md` 08:38:26 新增；前夜原稿缺失，手機送達仍 UNKNOWN。

- `2026-12-12 Asia/Taipei`｜PR #101 已合併（`14e0476`）｜四項殘項移轉至 #41，#24 已以 superseded 關閉；追蹤仍開啟。
- `2026-12-12 Asia/Taipei`｜PR #100 已合併（`bfacede`）｜#43／#42 發布保護從主線查證；收集失敗僅以離線重播驗收。
- `2026-12-12 Asia/Taipei`｜PR #99 已合併（`d9126bb`）｜已揭露且逾 15 至 30 分鐘的 VIX 延遲非阻擋，其餘時效規則維持。
- `2026-12-12 Asia/Taipei`｜PR #98 已合併（`a9397c8`）｜互動修復與定時稽核共用 gate；維持人工控制面。
- `2026-12-12 Asia/Taipei`｜PR #97 已合併（`b3442ce`）｜補 V1 月契約證據及回放截止；11/25 映射單日誤差 1694.35 點，大於舊版 1501.91，Shioaji 實帳待驗證。
- `2026-12-12 Asia/Taipei`｜PR #96 已合併（`a5ce4f9`）｜新增 Nikkei 備援診斷，11/20 真實快照已重播；即時晨間驗收待下一個日本開市日。
- `2026-12-12 Asia/Taipei`｜PR #95 已合併（`59fe353`）｜XTAI 10/23 颱風例外休市；確認 10/26 補假、10/27 復市。
- `2026-12-12 Asia/Taipei`｜PR #94 已合併（`3cf4fe7`）｜Base A 日線驗證程式，真實重播 30 筆中 10 筆結果有效、配對組 0；門檻及成本仍為 ASSUMPTION。
- `2026-12-12 Asia/Taipei`｜PR #93 已合併（`f021c5e`）｜新增獨立亞洲盤中快照；TOPIX 有既有備援，首個正式交易日排程及發布待讀回。

- `2026-12-10 11:58 Asia/Taipei`｜`PR #89 合併`｜完成範圍：Flow-in v0.1 規格、獨立 FinMind 盤前篩選 CLI 與 11 項新測試進 main，分支已刪，分支數回到 11；Drive 鏡像已手動同步一次｜證據：merge commit `6e22a06`，PR #89，Quality Gate run 48466140727，unit 日誌「Ran 220 tests in 5.729s」＋「OK」｜限制：門檻均為 ASSUMPTION，處置／全額交割標 DATA_GAP，尚未歷史回測
- `2026-12-10 11:22 Asia/Taipei`｜`PR #61 關閉`｜完成範圍：#61 已關閉未合併，留言說明原因；open PR 由 9 個減為 8 個｜證據：PR #61，分支 feat/agent-runtime-readiness 仍在未刪｜限制：關閉可重開；分支未刪
- `2026-12-10 11:21 Asia/Taipei`｜`#28 官方證據找到`｜完成範圍：證交所 2026-10-22 公告 PDF 已由 Muse 直接讀取原文確認，10/23 薔琵颱風休市、10/26 光復節補假、10/27 復市｜證據：https://www.twse.com.tw/staticFiles/news/news/tsecnews/8a8216d6a0fa351b01a1638507940202.pdf｜限制：測試仍是 pytest 而 CI 跑 unittest，需轉換、引用 PDF 連結、重跑 CI；仍不可直接合併
- `2026-12-10 10:50 Asia/Taipei`｜`分工表三方審查齊全`｜完成範圍：Gemini（13 同意／1 不同意）、Dot（8 同意／6 不同意）、Codex（11 同意／3 不同意）皆已彙整進分工表 v3，14 項主責全部維持不變；本地與 Drive 比對 0 差異｜證據：分工表「互通版」頁審查紀錄｜限制：Codex 引用的 Quality Gate run ID 為 Codex 提供，Muse 只獨立核對 #83 unit＋audit success、#84 unit success
- `2026-12-10 10:35–10:36 Asia/Taipei`｜`PR #86 合併`｜完成範圍：2026-12-10 真實紀錄進 main 的 CONTINUITY／NEXT_ACTION，分支已刪，分支數回到 11；Drive 鏡像已手動同步一次｜證據：merge commit `009f3b1`，PR #86，unit 檢查通過｜限制：docs-only，audit 未觸發
- `2026-12-10 10:22–10:23 Asia/Taipei`｜`PR #85 合併`｜完成範圍：v3 大腦與神經系統模型進 main，分支已刪，分支數回到 11｜證據：merge commit `83d0d26`，PR #85，unit 檢查通過｜限制：docs-only，audit 未觸發
- `2026-12-10 09:52–09:54 Asia/Taipei`｜`PR #84 合併`｜完成範圍：三 AI 共用交接區（CONTINUITY／NEXT_ACTION／HANDOFF＋AGENTS 入口）進 main，分支已刪，分支數回到 11｜證據：merge commit `0c13f16`，PR #84，unit 檢查通過｜限制：docs-only，audit 未觸發
- `2026-12-10 09:25–09:28 Asia/Taipei`｜`PR #83 合併、PR #82 關閉`｜完成範圍：歷史 probes 歸檔、五項 repair 台帳移轉進 main；#82 已被取代故關閉未合併；共刪 6 個分支，分支數由 17 減至 11｜證據：merge commit `ebd7522`，PR #83（209 測通過），PR #82｜限制：2026-11-16 夜報缺包仍未結案
- `2026-12-10 09:16 Asia/Taipei`｜`刪除 64 個已合併分支`｜完成範圍：分支總數由 80 減至 16｜證據：瀏覽器任務 08:58–09:16，三次搜尋確認無殘留｜限制：4 個孤兒分支當時未刪，後由 #83 歸檔後刪除
- `2026-12-10 08:38–08:44 Asia/Taipei`｜`刪除 5 個已合併分支`｜完成範圍：#77–#81 的 head 分支已刪，分支總數由 84 減至 79｜證據：瀏覽器任務，搜尋確認無殘留｜限制：無
- `2026-12-10 Asia/Taipei`｜`三個 AI 分工表 v3`｜完成範圍：14 項主責、邊界、成本上限 $39.99/月、大腦與神經系統模型、三方審查已彙整；Drive「AI 協作」資料夾有最新 xlsx，兩份交接檔鏡像與其他快照在「AI 協作／01_mirror」｜證據：Drive 檔案 ID `14h-5CkYmFJGEOypm9qbhyObbPlU_Hy9z`，本地 `ai-division-table.xlsx`｜限制：14 項主責不變；Codex 11 同意／3 不同意，三項副手擴列已採納

## 做到一半

- `2026-12-22 22:04 Asia/Taipei`｜盤中零段根因：12/14–22 可見 Asia Intraday schedule jobs 14/14 success，14/14 `SKIP: outside XTAI collection window`，0 接觸行情來源、0 出觀測。`collect_asia_intraday.py` 採當下台北 09:00–13:39/XTAI 合法時窗；`.github/workflows/asia-intraday.yml` 空 out 綠燈退出。cron 對應正常 09–13:30，具體 nominal occurrence／缺 tick 原因 UNKNOWN；例 [12/16 08:56:13](https://github.com/champion5566/tw-stock-agent/actions/runs/49688055796/job/153054357425)、[12/22 15:17:41](https://github.com/champion5566/tw-stock-agent/actions/runs/50998554669/job/157445834954)、[12/22 20:26:50](https://github.com/champion5566/tw-stock-agent/actions/runs/51057061568/job/157643502240)。明早既有驗收查 NO_RUN／OUT_OF_WINDOW_SKIP／RUN_NO_ARTIFACT／觀測，必要時在合法時窗做一次同 collector 私有控制（不發布、不冒充原排程），不可擴大截止。正式第一個觀測也不證明十分鐘 cadence。
- `2026-12-23 Asia/Taipei`｜待驗收：08:24 首次獨立 forward-only shadow（08:20–08:38 內有實際寫入，預選候選／對照、資格與雜湊；晚到拒絕，不混入正式）；10:10 既有晨夜驗收檢查 #128 facts 同 commit 與 exact JSON SHA256、原稿及父鏈、獨立手機 ACK、#127 當日因子及 SMA60 來源；盤後 21:10 只有真實盤前封存才評分，單日冒煙不宣稱獲利。盤前歷史快取 27/27 可補 SMA60 僅離線原型未整合，不視為明早已可用。
- `2026-12-22 Asia/Taipei`｜Base A 42 sessions 中 34 個有日期證據，204 訊號、194 結果，缺 PIT 產業與交易資格使正式 same-cohort 配對 0。12/22 事後七檔半導體 preview（五候選＋對照，TPEx 逾時排除）；52.1 bps 成本 ASSUMPTION，事後候選均值 -0.292% vs 對照 -1.445%，不作策略優勢證據。先累積可驗證前向樣本，再按交易日聚合，考慮跨日相關及成本敏感度；資料來源以既有免費路徑優先，MCP 研究只補已證缺口。

- `2026-12-22 Asia/Taipei`｜原稿連續性與準時不是同一件事。14:59 稽核數據 revision `2e9b5ce96da04802e9c49ff318b68e49803976f0`、`evaluations/daily-audit-latest.json` blob `47ac32edec9ec7dd80b05ab09802255b18795d58`：最近五交易日 8 個準時資料包、僅 3 個已驗證父鏈、夜報待到時。12/16 AM/PM、12/17 AM 原稿、12/21 PM 資料包與原稿均缺；12/18 AM +229 秒、PM +329 秒、12/21 AM +133 秒的原稿遲到未列在既有父鏈異常中。刪除或補造歷史一律不可；獨立原稿時效稽核以真實 Git 時鐘及父鏈引用離線重播：原稿 1 準時、4 遲到（另 12/17 PM +231 秒）、4 缺、1 未到時；異常 6→9，8 個針對性測試通過；Draft [#125](https://github.com/champion5566/tw-stock-agent/pull/125) head `3ed238c27b048f1ac0e395afa6f8c4dcf10cf7a0`（另含適格開盤模型鎖定缺件告警）；Quality Gate [51041799525](https://github.com/champion5566/tw-stock-agent/actions/runs/51041799525) 278 tests OK；Teacher Evidence Audit [51041799524](https://github.com/champion5566/tw-stock-agent/actions/runs/51041799524) 真資料重演通過、未發布；待審未上線。
- `2026-12-22 Asia/Taipei`｜研究底層因子日界錯配：`2026-12-22/research-morning.json` blob `78630500d76f494d8c85df6b2dc94d9a5d3a6ff4`（生成 14:53:33），9 檔有日線但法人／融資當日覆蓋為 0、因子 source_date 為 null；實際晨包完成交易日為 12/21。正式早包約 40 根日線，午後完整研究包約 177 根，不能用午後資料冒充盤前可得。修正重用既有資料，完成交易日與報告日期分開、保留缺值及時點限制。六份 12/18、12/21、12/22 早／晚晨包離線回放因子 source_date 0/9→9/9，早包 SMA60 仍 0/9，晚包 9/9；回放不是盤前發布。另確認三日盤前已有同來源同完成日完整歷史，早包重疊列完全相等，27/27 可補足 60 日且不增加 API；尚未上線。
- `2026-12-22 Asia/Taipei`｜開盤模型現行 revision 正式樣本 n=15，V0 MAE 462.568、V3 171.957、V3 bias +100.667 點；V1 只有 13 筆，樣本仍不足。證據 `ledger/model_scoreboard.json` blob `ade80fcdf3f1878093fdc5eb7fee961843897dd5`。以最早五筆暖機、之後十筆逐日僅用過去誤差修正：V3 174.277、平均偏差修正 162.925、中位偏差修正 170.765 點 MAE；探索結果非獨立驗證、暫不改權重，不當交易建議。

- `2026-12-12 Asia/Taipei`｜Base A 歷史驗證仍未結案｜#94 已提供回測程式；12/07–12/11 真實資料尚無可信配對組。歷史產業證據與交易限制仍缺，策略門檻及 52.1 bps 成本為 ASSUMPTION，結論 UNVERIFIED。
- `2026-12-10 Asia/Taipei`｜`LINE 群組機器人健檢付費意願小實驗`｜停在：Cp 已定實驗方向，尚未開始｜缺：公開需求掃描、虛構對話範例的一頁檢查清單｜證據：Cp 2026-12-10 指示｜接續：先用虛構對話做範例、看公開需求；零支出，不買工具、不接觸客戶、不發文；值不值得往下做由 Cp 看證據決定；不把股票預測當商品
- `2026-12-12 Asia/Taipei`｜待確認事項｜#92 由 Cp 人工決定；#13、#41 保持開啟。#24 殘項已移至 #41，送達 ACK、例外日曆的上線確認、歷史快取及 SPCX 歷史身分依各自證據驗收。
- `2026-11-16 Asia/Taipei`｜`夜報缺包事件`｜停在：第一個可證缺口是 22:58 前無採集 run 與準備請求；其後跨午夜的 run 無法修補原時間點｜缺：原始排程 occurrence／queue／drop 紀錄、準備任務寫入 trace｜證據：issue #41｜接續：找到可定位證據前保持未結案，不裝作沒事

## 壞掉或卡住

- `2026-12-10 Asia/Taipei`｜`GitHub API 限流 429`｜第一個失敗／未驗證步驟：核對 9 個 PR 時 GitHub MCP 回 429｜實際錯誤：HTTP 429 rate limit｜影響：#43 的 diff、main 部分檔案未讀到，#43／#42／#76／#45／#57 部分主張標未驗證｜證據：核對報告 workspace/verify-pr-dispositions-20261210.md｜恢復條件：限流解除後重查清單內的檔案
- `2026-12-10 Asia/Taipei`｜`本地 verify.sh 跑不起來`｜第一個失敗／未驗證步驟：Muse 電腦的執行風險檢查攔阻 clone 內容的執行與測試｜實際錯誤：系統禁止執行、測試或在該目錄跑 git 指令｜影響：本地無測試數可用｜證據：Cp 09:20 同意仍被攔阻｜恢復條件：改在 GitHub Actions 跑，以 Actions 實際測試數驗收
- `2026-12-10 Asia/Taipei`｜`Dot→Muse 自動轉交未驗證`｜第一個失敗／未驗證步驟：Dot 12/9 排了單次驗收，但未驗證能自動轉交 Muse｜實際錯誤：無，屬未驗證｜影響：Dot 線索仍需 Cp 轉貼｜證據：Dot 審查 H14｜恢復條件：驗證通過前不寫成已打通
- `2026-12-10 Asia/Taipei`｜`Gemini 無 GitHub 權限`｜第一個失敗／未驗證步驟：Gemini 網頁／App 無 GitHub OAuth／API，不能寫入 repo，也不能保證讀到最新原始檔｜實際錯誤：無，屬權限邊界｜影響：Gemini 開工讀不到最新交接檔｜證據：Gemini 2026-12-10 回覆｜恢復條件：Drive「AI 協作／01_mirror」預定由 Muse 每日 09:00 Asia/Taipei 同步（排程名稱 `ai-collab-drive-mirror-sync`），PR 合併後再手動同步一次。repo 無該排程設定，外部排程狀態須從實際排程設定與執行紀錄查核。

## 已決定的事（不要重開）

- `2026-12-23 Asia/Taipei`｜Cp 明確決定：品質優先、額度其次（總成本含交接、驗證、返工）；Dot 為單一工程主責，能直接完成不轉手；只有權限、額度、獨立可驗收或明確增量才安排他 AI。共享交接用於持續性與必要備援，不是每件事強制經過；不重複設帳本、站會、計時器。若主責受限，保持最後已驗證版本，能查核先查核；工程輸出缺測試或無可靠權限，不上線，不以主責失能擴大授權。另依既有 v3 主責及 Cp 核准邊界。外部建議不是授權。

- `2026-12-10 Asia/Taipei`｜授權邊界稽核：PR #91（`4c00473`）記錄 Muse 對純文件 PR 的 Ready、合併、刪分支、同步及回報授權。Cp 後續要求依 [AGENTS.md](../../AGENTS.md#純說明文件-pr-的有限授權) 的檔案白名單與合併條件執行。原先涵蓋 `docs/ai-collab/` 的說法由此收斂，交接區與所有治理、授權或排程變更須由 Cp 人工確認。#91 未變更 Actions 權限或 token scope。
- `2026-12-12 Asia/Taipei`｜v3 工程分工與控制面｜程式、YAML、資料異常由 Codex 第一線鑑識，使用 Python 整理數據及自檢證據。策略假設、統計檢定、治理及架構取捨才交 Neon 審查。功能／修復 PR 的摘要放 PR Description，兩份共用交接檔由獨立純文件 PR 更新。確定性的鏡像同步與 CI 檢查交腳本，Muse 核對證據包、依 Cp 決定操作合併並跨系統通知。Codex 不自行合併、改治理紅線或調策略參數，未驗證的模型假設維持原標示。

- `2026-12-10 Asia/Taipei`｜決定：授權擴大——純文件／交接紀錄更新 PR（docs/ai-collab/、策略紀錄）只要 CI 全綠、無衝突、未動 workflows 與排程、無私人敏感資料，Muse 直接轉 Ready、合併、刪分支、同步 01_mirror，做完給 Cp 3 行結果，不用等點頭｜原因與依據：Cp 2026-12-10 正式調整授權原則，以省時間為優先｜適用範圍：純文件 PR｜只有在 Cp 明確收回時重議
- `2026-12-10 Asia/Taipei`｜決定：排程化 10 分鐘盤中快照（#31）；Codex 重整 PR #31，rebase 到最新 main、驗證 ^TOPX、補測試；不重複手動盤中入口，不改現有排程時間｜原因與依據：Cp 2026-12-10 決定；main 只有手動盤中入口，排程化是 PR 獨特價值｜適用範圍：盤中快照｜只有在 Cp 明確改決定時重議
- `2026-12-10 Asia/Taipei`｜決定：執行方式——一件事由一個主責做到可用；Gemini 交研究時直接附白話結論、風險、來源，不用 Muse 再翻一次；正常晨夜報照舊，異常才由 Dot 定位第一個卡點，確定要改程式再給 Codex；Muse 只做分流、查核、落檔與統一通知，不包辦、不當每件事的中繼站｜原因與依據：Cp 2026-12-10 綜合 Gemini＋Dot 建議定案；省下的時間拿來試賺錢的東西｜適用範圍：三 AI 全部工作｜只有在 Cp 明確改方式時重議
- `2026-12-10 Asia/Taipei`｜決定：執行方式——交接一份，能讀連結就不貼全文；沿用「輸入／產出／證據／狀態」，最後寫清楚誰接、要做什麼；工程以 GitHub 為準，Drive 鏡像供 Gemini 讀，碰到會影響下一步的變更要核對來源版本；Dot→Muse 自動轉交沒驗證前，只有跨工具又真的需要接手時 Cp 才貼一次；現成結論不用再輪流摘要｜原因與依據：同上｜適用範圍：三 AI 全部工作｜只有在 Cp 明確改方式時重議
- `2026-12-10 Asia/Taipei`｜決定：執行方式——有事才進週複盤；Muse 直接用現有紀錄，不用三方各寫一篇；只看 Cp 手動轉貼幾次、花幾分鐘、幾件異常一次就交齊證據｜原因與依據：同上｜適用範圍：週複盤｜只有在 Cp 明確改方式時重議
- `2026-12-10 Asia/Taipei`｜決定：30 天複查日 2027-01-09；看各工具有無不可替代的成果與實際撞限，再考慮降級；不用「每月不到四次」當硬門檻；另看手動轉貼次數／分鐘數｜原因與依據：Cp 2026-12-10 定案｜適用範圍：訂閱檢討｜只有在 Cp 明確改日期或判準時重議
- `2026-12-10 Asia/Taipei`｜決定：賺錢實驗零支出——先看「LINE 群組機器人健檢」有沒有人願意付費；先用虛構對話做範例、看公開需求，不買工具、不接觸客戶、不發文；不把股票預測當商品｜原因與依據：Cp 2026-12-10 定案｜適用範圍：賺錢實驗｜只有在 Cp 明確放寬時重議
- `2026-12-10 Asia/Taipei`｜決定：大腦與神經系統模型（v3）：決策大腦是 Cp；領域大腦是 Codex（工程）、Gemini（研究）、Dot（偵查）；Muse 是神經系統與執行層，只做分流、查核、紀錄、執行｜原因與依據：分工表 v3，社群共識（協調者要輕、權限即架構）｜適用範圍：三 AI 全部工作｜只有在 Cp 明確改模型時重議
- `2026-12-10 Asia/Taipei`｜決定：成本上限 $39.99/月（Muse $0＋ChatGPT Plus $20＋Gemini $19.99），不升級、不買 credits，除非 Cp 另行同意｜原因與依據：Cp 指示｜適用範圍：全部訂閱與加購｜只有在 Cp 另行同意時重議
- `2026-12-10 Asia/Taipei`｜決定：只有 Muse 是主動出口；任何 AI 不自動下單；模型 UNCALIBRATED，不當預測；篩選名單須經 FinMind 正式路徑複核｜原因與依據：分工表「邊界與紅線」頁｜適用範圍：全部工作｜只有在 Cp 明確放寬時重議；AI 不能互相授權
- `2026-12-10 Asia/Taipei`｜決定：刪分支與合併都要有前後數字與 Cp 同意或既有指示；未核對分支先歸檔／移轉再刪；不改排程時間｜原因與依據：PR #83 紅線、分支清理實績 84→11｜適用範圍：GitHub 治理｜只有在 Cp 明確改規則時重議

## 踩過的坑

- `2026-12-10 Asia/Taipei`｜觸發條件：多 AI 協作流程設計｜錯誤做法：假設多 AI 一定固定多燒幾倍，或把 Markdown 放進 GitHub 就當交接完成｜安全做法：單一主責做到可用、可獨立平行的研究才拆、交接留可回讀的紀錄，影響下一步的變更核對來源版本｜證據：Cp 2026-12-10 綜合 Gemini＋Dot 建議定案
- `2026-12-10 Asia/Taipei`｜觸發條件：GitHub 登入｜錯誤做法：用密碼登入｜安全做法：用帳號連結的 Google 身分登入，密碼登入會被拒｜證據：2026-12-10 兩次登入實測
- `2026-12-10 Asia/Taipei`｜觸發條件：本地跑 verify.sh｜錯誤做法：Cp 同意後硬跑或繞過攔阻｜安全做法：停手，改在 GitHub Actions 跑，以實際測試數驗收｜證據：2026-12-10 兩次攔阻紀錄
- `2026-12-10 Asia/Taipei`｜觸發條件：兩個 PR 同時帶同一份新檔案｜錯誤做法：先合併 #82 再處理 #83｜安全做法：先合併帶移轉補充的 #83，再關閉已被取代的 #82｜證據：PR #83 與 #82 皆含 docs/muse-handoff.md

## 東西放哪裡

| 用途 | 路徑／入口 | 版本或查核依據 | 使用限制 |
| --- | --- | --- | --- |
| 分工表 | Drive「AI 協作」／三個 AI 分工表.xlsx | v3，2026-12-10 | 主責只憑證據改 |
| 共用交接區 | docs/ai-collab/CONTINUITY.md、NEXT_ACTION.md、HANDOFF.md | main，PR #84（0c13f16） | 真相來源在 GitHub |
| Drive 鏡像 | Drive「AI 協作／01_mirror」／CONTINUITY.md、NEXT_ACTION.md、晨夜報 JSON、daytrade-flow-in-v0.1.md、open_prs_summary.md | 目標每日 09:00 Asia/Taipei（01:00 UTC）＋合併後手動同步。外部排程尚未核實 | 只供 Gemini 讀，不在 Drive 改 |
| 晨夜報 | reports/2026-12-10/morning.json 等，data/snapshots 分支 | 2026-12-10 晨報 DATA_PARTIAL（日經 DELAYED） | 送達 ACK 為 UNKNOWN，不謊稱已送達 |
| 模型狀態 | ledger/model_scoreboard.json | UNCALIBRATED，formal_sample_eligible=false | 不當預測 |

## 大腦與神經系統（v3 模型，2026-12-10）

- 決策大腦：Cp。唯一能決定交易、合併、寄出、花錢的人，任何 AI 都不能代替。
- 領域大腦：Codex 是工程大腦（寫程式與修 PR 的思考）；Gemini 是研究大腦（Deep Research 與篩選邏輯的思考）；Dot 是偵查大腦（主動發現線索與 ChatGPT 生態的思考）。
- 神經系統與執行層：Muse。只做分流、查核、紀錄、執行，不做長篇生成。Muse 不是大腦，是讓大腦的決定落地的神經系統。
- 控制面與推理面分開：推理面（各 AI）只提方案，控制面（權限、紅線、Cp 核准）才放行。Muse 的權限是執行權，不是決策權。
- 協調者要輕：Muse 的輸出保持短與模板化（晨夜報三行白話、查核前後數字、彙整一頁），長篇生成交 Gemini、寫程式交 Codex、主動偵查交 Dot。單次請求只跑一個專家，不三個 AI 各做一份重複燒額度。
- 降級路徑：Muse 免費額度撞上限時，狀態留在 GitHub docs/ai-collab 與 Drive，Codex 照常開 Draft PR、Gemini 照常做研究、Dot 照常偵查，Cp 可直接指定任一 AI；Muse 恢復後從 CONTINUITY.md 接回，不重做。
- 多 AI 憑權限賺回位置，不是憑頭銜：Muse 憑跨帳號與 GitHub 操作權、Codex 憑 repo 寫入與 CI、Gemini 憑 Deep Research 與 1M context、Dot 憑 ChatGPT 生態與主動偵查。
