# 三 AI 共用延續紀錄

現行工程索引（2026-12-27 Asia/Taipei）。完整前版保留在 [固定 Git 歷史](/champion5566/tw-stock-agent/blob/818e2ee3efd57ac1aa0e9a22ae73b9908a209e8f/docs/ai-collab/CONTINUITY.md)（亦可用 `818e2ee3efd57ac1aa0e9a22ae73b9908a209e8f:docs/ai-collab/CONTINUITY.md`）。歷史、原始研究與正式 ledger 不改；若需要舊數據請查該版和原始 PR，而非將舊數字讀成現況。

## 寫入及來源規則
- 程式版本以 main/合併 PR/CI 為準；資料、事實底稿、原稿、父鏈、平台發送、手機送達是獨立驗收層。固定 SHA:path；原始資料缺失明示，未知不偽造。手機送達無獨立證據維持 UNKNOWN。
- 相關工程 PR 可同時更新 CONTINUITY/NEXT_ACTION（只修改現行內容，保留 Git 歷史）；純交接不需要等新功能。完整 diff、人工合併核准及 CI 不變；不給任何自動合併新權限。私人持股、帳號、憑證、對話、私人文件 ID 不進公開 repo。
- Dot 主責工程，Muse 狹窄查核，Gemini 研究，Codex 實作，Cp 保留交易、費用及合併。詳細收據留本 repo／原 PR，鏡像只做單向同步，不三邊重寫。下次重大結案檢視可刪減或封存的重複項；不新增計時器或額外帳本。

## 現行基線與待驗
- #133 已核准合併 `a598645a7661709b5150cd4ba1a1a54a2077ec93`：12/23、24 各 0/28；四次原生盤中 run 均盤後，卡在觸發時間。改用既有晨間 request push 啟動 28 段 runner，同一 08:27 備援；09:00–13:30 不改、不補歷史。原 #133 CI [51702591359](https://github.com/champion5566/tw-stock-agent/actions/runs/51702591359)、[51702885661](https://github.com/champion5566/tw-stock-agent/actions/runs/51702885661) PASS。12/28 第一個實盤待驗；不能以 CI 綠或 out-of-window skip 當採集成功。觀測、PARTIAL、durable publication 各自驗收。既有 Apps Script 已依 #133 更新 push/schedule 辨識；其實地部署與下一輪結果仍須獨立核對。完整 [#133](https://github.com/champion5566/tw-stock-agent/pull/133)。
- #130 `39343f7a66c6050b25a0006b1c7d6f901ed6e421`：現收與報酬分開，嚴格來源、日期、前收；歷史 preview 9/9現收、合格報酬4/9，不冒充正式。CI/preview通過，下一合法晨報真實驗證待 12/28。詳 [#130](https://github.com/champion5566/tw-stock-agent/pull/130)。
- #128 `19382c5ed96f3f1302e5c17f48bf58a5beab859b` 機械 facts 與 canonical 同 commit/hash，12/23 08:28:24 正式驗收成功；不證 AI 原稿或手機送達。#124 提醒提早備料不改出報截止，#125 獨立稽核時效父鏈，#127 as-of 日期修復，舊根因/精確證據看 PR 和前版。
- #41 未閉合：最新公開 `data/snapshots` audit 日期 2026-12-26、data_revision `09e6ceaa03a345c1bd55618e1a80ec34ed37380e`。12/18–24 十場：資料包9準時；原稿1準時、7遲到、2缺、父鏈6 verified；手機 UNKNOWN。正式 08:38／22:58 cutoff、08:40／23:00 出報目標保持。正常一份完整報告；機械 facts 仍獨立落檔；未確認可可靠截止降級前不加逾時推播或計時器。查 prepare/run、包首次發布、實際 AI start、原稿首次 commit／readback、平台發送、手機 ACK；不得以另一通知渠道抵銷正式稿。
- COLLAB-05：鏡像應標 main_head、data_head 與 audit_data_revision，實際稽核 JSON 同一固定 data/snapshots 視證；若 audit 不可用保留 core 及舊 audit、標 UNVERIFIABLE。同步不等於交接當前或手機送達，INBOX 僅未處理項，不存長期活文件，保留 MAIN_FILES 的兩份研究規格。參見 [鏡像部署](drive-mirror-deployment.md)；新程式須在既有 Apps Script 實際部署及讀回後才可說閉合。

## 研究與範圍
- SMA60：12/31 08:20 report 原始日線9檔各42筆，另份04:47 full 原始日線9檔各177筆，重疊收盤逐筆一致；不必等待本機累積。此修復 PR 只延長 report 的 OHLCV 查詢窗、沿用嚴格完成日因子校驗，將衍生卡寫入同次 canonical bundle；不改原始 ledger／時程／既有 readiness。合併與首個合法晨包仍須驗收。
- 12/26 scoreboard 正式 n=17（12/02–24），V0 MAE419.82、V3 MAE192.59、signed bias +80.31；最近5日 V0 340.09、V3 303.60。INSUFFICIENT_SAMPLE、未校準，不調權重。
- Base A 42日中34日已驗證時點，204可用訊號194結果，同族群正式配對0，缺當時有效產業／資格及對照。12/23 一日真實前向 shadow 僅 pipeline smoke；Base A 開收盤不代表 Flow-in VWAP/ORB 的交易結果。禁止用今天分類回填；處置等歷史公告需有效時間和可得時間，TPEx全額交割及正向當沖資格缺證標 DATA_GAP。SMA60 補洞未正式，缺失不補造，不為加資料源而增加複雜度。以既有前向封存及獨立盤後評分累積。
- 老師 19:00：RC-20261223-SOX-TX-01 / R-SOX-TX-INTRADAY-v1 HOLD（13日5暖機8回放，MAE1.7834pp，大於均值1.6408、零1.7464；SOX1.7588、TX1.6933）。RETROSPECTIVE_EXPLORATORY，非正式否證；無新證據不重複派工。持續保留真實研究增量，1/9 複查。
- #115–#123 九張 Draft 逐張差異核對其實質增量；不批次合併或刪除。#13/#41保持開啟；其他既定治理/權限與原始結果見前版 [NEXT_ACTION](/champion5566/tw-stock-agent/blob/818e2ee3efd57ac1aa0e9a22ae73b9908a209e8f/docs/ai-collab/NEXT_ACTION.md)。下一步見 [NEXT_ACTION.md](NEXT_ACTION.md)。
