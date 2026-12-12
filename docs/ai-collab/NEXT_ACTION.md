# 下一步（一頁）

<!-- 已填入 2026-12-10 真實下一步；細節與歷史放 CONTINUITY.md。 -->

## 先做什麼

- 記錄 #24 殘項移轉至 #41：共四項保留驗收條件：送達 ACK、例外交易日曆、歷史快取／保存、SPCX 歷史身分。#41 已留存並回讀 https://github.com/champion5566/tw-stock-agent/issues/41#issuecomment-7651132536 。保留 #41 與 #13，#24 的 superseded 處置依 Cp 指示另在原 issue 留證。請 Muse 核對本分支證據，Cp 決定是否合併。
- 查證預覽阻擋與收集失敗保留 PARTIAL（#43／#42）：主線 cross-market.yml 已禁止 PREVIEW 發布並以成功 bundle 為閘門，preparation_gate 對純程式 push 回 SKIP_CODE_PUSH。失敗收集器重播（退出 17、跨市場輸入缺席）仍產 DATA_PARTIAL 並保留來源指紋，本機 overlay 保留既有正式包與另寫觀測。只加入回歸證據，不改正式 workflow；#43、#42 保持 open。請 Muse 核對本分支證據，Cp 決定是否合併。
- 限定 VIX 15–30 分鐘延遲非阻擋（承接 #44）：只讓 VIX 的 DELAYED 狀態（超過 15 至 30 分鐘）不阻擋美股段落，保留原始標籤及揭露欄位。MISSING、STALE、截止後及其他標的延遲仍阻擋；補正負向測試。現行排程及其他報告契約不變。請 Muse 核對本分支證據，Cp 決定是否合併。
- 共用互動修復與排程稽核入口（承接 #57）：main 尚無 repair_session，stop_gate(items, attempts) 簽名保留。補獨立唯讀 CLI 並將定時 Teacher Evidence Audit 既有 report_handoff 實際接到同一 gate；互動入口寫入 AGENTS.md。測試驗證 CLI 與排程呼叫相同結果，既有排程與報告資料管線不改。請 Muse 核對本分支證據，Cp 決定是否合併。
- 補 V1 月契約來源與可回放截止日（承接 #76）：三方比對後沿用 main 的 settlement_reference、model_revision 與版本分組，只補缺的 v1_status、Shioaji SDK 具名月契約解析及回放 as_of。11/25 同日測試驗證映射誤差 1694.35 大於舊版 1501.91；不重調公式、不混入正式帳本。真實 SDK 帳號驗證尚未執行。請 Muse 核對本分支證據，Cp 決定是否合併。
- 揭露 Nikkei 備援拒絕原因（承接 #45）：保留各來源原始狀態與時效門檻，補備援是否通過及拒絕原因。以 855d870 的 11/20 08:28 公開快照重播：Yahoo JP 08:12 STALE，yfinance 08:10 到 08:40 不合格，選 08:12 延遲參考。未改晨夜報排程。請 Muse 核對本分支證據，Cp 決定是否合併。
- 套用證交所 10/23 颱風休市至 XTAI（承接 #28）：依證交所 10/22 公告原文加上 10/23 例外休市，保留 exchange_calendars 自帶的 10/26 補假，以 unittest 覆蓋休市、前收及 10/27 復市。舊契約測試對 10/23 開市的預期已修正。官方公告 https://www.twse.com.tw/staticFiles/news/news/tsecnews/8a8216d6a0fa351b01a1638507940202.pdf 。請 Muse 核對本分支證據，Cp 決定是否合併。
- 新增 Flow-in Base A 歷史日線濾網驗證：獨立唯讀回測以 XTAI、發布與採集時間鎖定 T−1，分開統計無效 OHLC、一價盤與限制資料缺口，按同日同族群比較。實際重播 12/07 至 12/11：30 筆中 10 筆結果有效，缺可驗證歷史分類或限制資料，配對組 0。維持 ASSUMPTION／UNVERIFIED。請 Muse 核對本分支證據，Cp 決定是否合併。
- 排程化 10 分鐘亞洲盤中快照（承接 #31）：以最新 main 重整 #31，新增獨立排程及歷史快照路徑。Yahoo 12/12 探測 ^N225、^KS11、^KQ11 可讀，^TOPX 回 404／無資料，採用既有 Yahoo JP 與 Naver 實際 TOPIX 備援。XTAI 交易日及時段檢查，發布只新增逐次觀測並共用快照交易重試；不接觸正式晨夜報。請 Muse 核對本分支證據，Cp 決定是否合併。

PR #89 已合併（merge commit 6e22a06）。Flow-in Base A 回測骨架審查結論已記入 CONTINUITY.md 待辦，等 Cp 確認時機再交 Codex 實作；正式回測前必補 3 項（交易日曆對齊、無效 OHLC 排除計數、對照組比較與 DATA_GAP 另列），欄位改名 mfe_ge_1_5pct_rate。

照四條執行方式試跑一週；#31 排程化盤中快照交 Codex 重整（rebase、驗證 ^TOPX、補測試）。

## 做完怎麼算完成

一週試跑後，Muse 用現有紀錄回報：Cp 手動轉貼幾次、花幾分鐘、幾件異常一次就交齊證據；#31 重整後 PR 通過 CI；30 天複查日 2027-01-09 再看各工具不可替代成果與實際撞限。

## 之前先收尾的事

PR #90 已合併；本 PR 記錄授權擴大與鏡像改每日 09:00；Drive 鏡像在 AI 協作/01_mirror/，合併後 Muse 手動同步一次並下載比對。

## 然後做什麼

Flow-in Base A 回測實作等 Cp 確認時機再交 Codex；歷史回測另行處理，先確認各時點的產業分類及處置／全額交割名單可回溯，保留 ASSUMPTION 狀態直到門檻有驗證證據。

#24 先移轉殘留項再關；#45 修整後合併、#44 重寫、#13 五日驗收、#76 去重；每項另行經 Cp 確認才動，不一次全動。

## 現在不做什麼

不關、不合併 #43／#42（取代未驗證）、#44（patch 有缺陷）、#28（測試待轉 unittest）；不改現有排程時間；不自動下單；不把私人部位、成本、損益、密碼或私人對話寫進 repo；2026-11-16 夜報缺包保持未結案，不裝作沒事；賺錢實驗不買工具、不接觸客戶、不發文，不把股票預測當商品。
