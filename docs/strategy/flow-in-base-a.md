# Flow-in Base A 日線驗證

執行 `python flow_in_base_a.py --data-ref <固定資料 commit> --start YYYY-MM-DD --end YYYY-MM-DD [--identity evidence.json]`。輸出只寫 stdout。資料分支需先 fetch 到本機。

- 依 XTAI 將 T 的晨盤檔對到 T−1。要求 FinMind 資料包採集完成時間及檔案首次發布時間都早於 T 開盤。日線特徵和法人資料只用 T−1 及之前的精確代號和交易日。T 日收盤後資料只用於結果。
- 選填的證據 JSON 依 T 的 ISO 日期、公開代號索引。每檔使用 `industry`、`source`、`observed_at`（分類的可取得時間），以及 `restriction`（CLEAR 或 RESTRICTED）、`restriction_date`、`restriction_source`、`restriction_observed_at`。時鐘須含時區。以當年當日能取得的來源為準，不以現在的分類回填。限制證據不足的獨立列為 `restriction_data_gap`。
- 同日、同族群、同限制證據組內，對照樣本須有基本流動性且可判定濾網未通過。至少兩檔候選且有對照才輸出該組。先定組，再分開計數無效 OHLC／前收、一價盤及可用結果。
- 門檻、52.1 bps 交易成本皆為 ASSUMPTION。開盤到收盤扣成本是日線比較指標。OHLC 無法檢查 09:15 後的 VWAP／ORB，也無法確認高低點先後或實際成交。

## 舊版單一路徑抽查（保留修補前基準）

`855d87038d1f2e2010b5edb09a2a59703fd10430`，2026-12-07 至 2026-12-11，共 30 筆普通股／交易日；10 筆日線結果有效，20 筆缺漏或無法匹配。30 筆均缺可驗證歷史產業與交易限制證據，配對組 0，狀態 UNVERIFIED。

排除明細可用相同參數加 `--gap-table` 輸出。該固定版本的缺口均是已發布日包未含 T 日收盤結果（只有 T−1 列）。

| 日期 | 有效 | 缺 T 收盤 | 採集不早於開盤 | 無效 OHLC | 其他 |
| --- | ---: | ---: | ---: | ---: | ---: |
| 12/07 | 6 | 0 | 0 | 0 | 0 |
| 12/08 | 0 | 6 | 0 | 0 | 0 |
| 12/09 | 0 | 6 | 0 | 0 | 0 |
| 12/10 | 0 | 6 | 0 | 0 | 0 |
| 12/11 | 4 | 2 | 0 | 0 | 0 |
| 合計 | 10 | 20 | 0 | 0 | 0 |

## 累積盤前身分證據

在 XTAI 交易日開盤前執行 `python collect_flow_in_identity.py`，將 stdout 存到依日期命名的檔案，保留原始觀測時間。可以加 `--preview` 實測來源，輸出會標 PREVIEW_ONLY，Base A 不採用。CLI 只採集執行當天，未提供歷史日期回填。FinMind 提供產業分類，上市櫃公開 API 提供處置與變更交易證據。API 回應缺少可核對有效日期，或只有未在清單上的結果時，保留 DATA_GAP，不能推論 CLEAR。

`config/flow-in-base-a-universe.json` 提供獨立的半導體及航運研究池。名單是 ASSUMPTION，須逐日用 v0.1 流動性條件與 FinMind 分類驗證。群組名稱不替代當時的產業證據。此工具只採集身分與限制證據，擴大研究池的盤前日線／法人及收盤快照仍需另留可回放的來源。

## 跨檔重播與查證

固定資料 SHA，沿 first-parent 讀取各路徑首次新增版本。只用 T 晨包的歷史算訊號。逐檔比對下列完整日線，依序採用第一份合格資料，數值矛盾時列為 CONFLICTING_T_OHLC 並排除，不拼接欄位。

1. `T/evening.json` 的 PASS 日線。
2. `reports/T/evening.json` 的正式 REPORT 個股日線。要求來源和個股皆 PASS，整包其他市場缺件不影響此研究查詢。
3. XTAI 下一交易日晨包的 PRIOR_SESSION 日線。只取 T 的結果，不能當成 T 盤前證據。STALE 僅以 REFERENCE_ONLY 保存供查核。

三者均核對代號、T 日期、OHLC、收盤後採集及 Git 首次發布時間。輸出 `daily_evidence` 記錄盤前資格、逐股訊號檢查、結果來源與時戳。單根日線 VALID 不代表盤前合格或可配對。

- 上述 855d8703 同期重跑，原日包 10 筆、正式夜報另補 20 筆，共 30 筆有效。產業與交易限制仍各缺 30 筆，配對 0 組。
- `python flow_in_base_a.py --data-ref cd3968dd53cb6679903915447a4a72118c969a70 --start 2026-10-22 --end 2026-12-11` 共 210 筆。48 筆缺盤前資格，餘 162 筆中原日包 82、夜報 56、下次晨包 24（含 4 筆一價盤）。有效日線結果 158，配對 0 組。11/16 的日線可以查到，當天夜報缺包仍未解決。禁止用今日名單補過去的產業或限制證據。
