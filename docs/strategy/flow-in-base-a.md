# Flow-in Base A 日線驗證

執行 `python flow_in_base_a.py --data-ref <固定資料 commit> --start YYYY-MM-DD --end YYYY-MM-DD [--identity evidence.json]`。輸出只寫 stdout。資料分支需先 fetch 到本機。

- 依 XTAI 將 T 的晨盤檔對到 T−1。要求 FinMind 資料包採集完成時間及檔案首次發布時間都早於 T 開盤。日線特徵和法人資料只用 T−1 及之前的精確代號和交易日。T 日收盤後資料只用於結果。
- 選填的證據 JSON 依 T 的 ISO 日期、公開代號索引。每檔使用 `industry`、`source`、`observed_at`（分類的可取得時間），以及 `restriction`（CLEAR 或 RESTRICTED）、`restriction_date`、`restriction_source`、`restriction_observed_at`。時鐘須含時區。以當年當日能取得的來源為準，不以現在的分類回填。限制證據不足的獨立列為 `restriction_data_gap`。
- 同日、同族群、同限制證據組內，對照樣本須有基本流動性且可判定濾網未通過。至少兩檔候選且有對照才輸出該組。先定組，再分開計數無效 OHLC／前收、一價盤及可用結果。
- 門檻、52.1 bps 交易成本皆為 ASSUMPTION。開盤到收盤扣成本是日線比較指標。OHLC 無法檢查 09:15 後的 VWAP／ORB，也無法確認高低點先後或實際成交。

## 首次真實快照抽查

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
