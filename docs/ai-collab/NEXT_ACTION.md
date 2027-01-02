# 下一步（一頁）

現行工程基線 #133 `a598645a7661709b5150cd4ba1a1a54a2077ec93`（未完成首個實盤驗收）。完整證據、研究邊界及先前版本見 [CONTINUITY.md](CONTINUITY.md)。

1. 12/28 10:10 先核正式 XTAI 晨包、#130 現收/報酬分項、facts 同 commit/hash、正式預測原稿與夜→晨父鏈；實際 prepare request/run、各檔第一次發布、AI 任務開始/完成、平台發送/手機 ACK 分開；UNKNOWN 不偽造。08:38/22:58 cutoff 與08:40/23:00出報保持。週末私稿不是正式交易日原稿。暫不另增時計或逾時推播。
2. #133 同一晨間驗收查已閉合7段（09:00–10:00，10:10未滿），全日去重28段由既有巡查 15:32 複驗。以 `data/snapshots` 實際觀測、run、時窗定 PASS/PARTIAL、NO_RUN、NO_SNAPSHOT 或 GAPS，不能用晚到補跑冒充當時。08:27 backup 與 push 共用 concurrency，並非獨立 watchdog。
3. 鏡像 COLLAB-05：實際輸出 audit JSON + data_head/audit_data_revision，與同次 GitHub fixed SHA 逐位元比對。既有同步器更新後要獨立驗收；02_inbox 真正待處理才 WARN，靜默未知不是成功。
4. 維持盤前 PIT 前向封存、盤後獨立評分。資料不適格 DATA_GAP，不補歷史；#116 等草稿逐張判斷，不批量合併。老師19:00僅有新研究證據才輸出，不新設巡檢。
5. 1/9 既有複查 AI 工具不可替代成果／人工搬運／返工與結構減法，沒有增量的流程再縮。#13/#41仍未結。
6. SMA60：此修復待驗後，首個合法晨包核對日期、歷史連續性、收盤均線9檔覆蓋及 canonical bundle 原始父鏈。缺資料維持 null、未驗收不可當正式樣本。
7. 只有 Cp 可批准合併、費用及交易。工程 PR 與相關交接同一完整 diff 驗收；不擴大 Muse 純文件白名單。主責短暫不可用時維持最後已驗版本、只有可核實查核結果才追加，不自行改入口、權限或排程。歷史舊版 `818e2ee3efd57ac1aa0e9a22ae73b9908a209e8f:docs/ai-collab/NEXT_ACTION.md`。
8. 研究候選雷達：`python adhoc_briefing.py --radar` 僅私人 stdout，按最新完成 XTAI 日期一次讀取 xang1234/stock-screener market-history-tw-v1 的 live 歷史資產；下一交易日 08:38 前實讀，才列至多三檔既有 vol_break 分數順序候選（已測研究子集：普通四位數股號、volume 平均交易金額≥3,000萬元、opportunity_state 日期等於資產交易日）。明示缺件／截止／定義變更，絕不回退舊日、寫資料分支、改正式 readiness、ACT 或排程。`--radar-date YYYY-MM-DD` 僅事後查核，不可回填前向樣本；候選需用既有獨立來源及 `--candidates` 驗證，不視為買訊。上游授權僅涵蓋程式，行情再散布權未確認，禁止把外部候選、分數或原始列放入公開原稿、快照或 CI。截至 1/2 上游[資產清單](https://github.com/xang1234/stock-screener/releases/tag/market-history-tw-v1) 有 12/30、沒有 12/31；歷史查核 38 個期限已完成的交易日 33 筆及時，34 個壓縮檔／80 股價檔探索：三日 vol_break 淨報酬 +1.59%（53 筆），剔除最佳三筆後 +0.07%，非已證實交易優勢。1/4 查當日實際可讀性，缺失保持空池；不加排程。

9. 私人前向 paper 實驗（新規則，非歷史 H3 回測同策略）：`python -m private_paper --freeze` 從 2027-01-04 起固定每四個 XTAI session 一個 cohort（1/4–1/7、1/8–1/13，無資料也不挪期），其餘日期不查來源；於 cohort 當日盤前 08:38 前按既有 radar 排序，獨立 FinMind 20 個連續交易日成交金額平均≥3,000萬元、前收與正常開盤證據，首個合格才凍結前收限價、3 個後續 XTAI session 開盤退出；上位缺證即停止。無 eligible／未觸發現金與資料缺件分列。同窗 0050 ETF 扣摩擦與零息現金對照。只由私人端 create-only 保存 record、讀回 exact canonical SHA256，核外部 storage 首次 createdAt 早於 cutoff；時間不得由程式自稱驗證。`--settle` 由 stdin 讀新一筆或一批 `{record,receipt:{sha256,created_at}}` 陣列；固定 cohort 本身禁止跨分批重疊，結束後才取日線；可附 `benchmark_quotes` 以日為鍵、各含 pinned `revision,path,section`（外部已核對的 0050 canonical daily_ohlcv），雙日有效才全用，否則一次既有 FinMind 讀取，`--summarize` 讀已核對結算列，不重抓舊資料。只有明確成交或現金狀態及有效淨報酬列計入，列同窗 0050 差及剔除最佳三筆實際成交；20–30 筆實際結算先診斷，60 筆才重審（非獲利證明）。未接私人持久化與首次實盤前不稱已驗收，CI 僅合成資料，不進公開 ACT、候選碼、排行／列、交易指令或新排程。
