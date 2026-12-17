# 歷史實驗歸檔索引

此目錄不是正式晨夜報來源或資料就緒 gate。腳本內 PASS 僅為當次實驗局部結果，不證明完整、即時、正式採用或送達；社群頁面／第三方端點屬非正式來源，官方 SDK 也只代表試用介面。歷史硬編碼日期／文章 ID 不作當日事實。不得繞過登入、付費牆或 CAPTCHA。未重新執行任何 live probe。

從 repo 根目錄使用 `python -m experiments.probes.probe_ieobserve_telegram` 或 `python experiments/<folder>/<script>.py`；工作目錄仍為 repo root，out/ 路徑保留。依賴及憑證需求沿用原檔，歸檔不啟用任何服務。

| 新路徑 | 原路徑／最後變更 SHA（原始 blob） | 用途 |
| --- | --- | --- |
| `experiments/probes/fetch_quotes.py` | `fetch_quotes.py` @ `75c2713cdf1a73b539a5669cd92687020fffd16b`（`a4faeba29136adfba725d4acc90d24726e0fa66b`） | 已停用 stock-test 的三檔 MIS／Yahoo 探針。從根目錄執行 `python -m experiments.probes.fetch_quotes` 會連網並覆寫本機 quotes.json。正式盤中來源仍由 collect_intraday.py 管理。 |
| `experiments/probes/probe_fugle_tx.py` | `probe_fugle_tx.py` @ `be49cf99532a9b38c61a6a4bad1f4f0ec6f762d5`（`11644441623fb50722026562a0179e29d1453aca`） | Fugle 期貨盤後唯讀詢價；需選填憑證設定。 |
| `experiments/probes/probe_ieobserve_telegram.py` | `probe_ieobserve_telegram.py` @ `71407449bd70d4c0c7a33bd49d0b87b98a13e889`（`ce4cef871c01d61d6834ae0d00a9df011df16def`） | Telegram 公開頁日期、分頁與關鍵字探測；保留離線 parser 測試。 |
| `experiments/probes/probe_ieobserve_twscrape_noauth.py` | `probe_ieobserve_twscrape_noauth.py` @ `2da143054211fc8ac54a013822a77c748510ad1d`（`e70f330b1046d6a9c4fc8c679c343cd87fe11e48`） | twscrape 無登入一次性來源試驗。 |
| `experiments/probes/probe_sources.py` | `probe_sources.py` @ `200192c09fb94499a810b04dcea8e1ebe337ea93`（`945796b40cf5e69ea4b942de5973531cd0a74ed8`） | MCP／免費資料來源可用性探測。 |
| `experiments/ieobserve/audit_ieobserve_free_x.py` | `audit_ieobserve_free_x.py` @ `4bf3ed7cb6049ed5050efa2a577914b4b5480be7`（`e25441b2db1f1882b57a94a6616dd7bf6f0b6eb0`） | X 公開 syndication 可用性稽核。 |
| `experiments/ieobserve/audit_ieobserve_meta.py` | `audit_ieobserve_meta.py` @ `0332da5d389025e406c2df56eb303b901bc34eb7`（`32d7b5c3f254d3f907a6652805703d4195d7a27c`） | Facebook／Instagram 公開頁與 feed 可用性稽核。 |
| `experiments/ieobserve/audit_ieobserve_sources.py` | `audit_ieobserve_sources.py` @ `4d43ed6833c41091e7ca6f45fa786e61f2712aea`（`cba9cb70c0fc0bec51d742502368990edb2b9e3d`） | 公開來源候選與關鍵字證據稽核。 |
| `experiments/ieobserve/verify_ieobserve_oembed.py` | `verify_ieobserve_oembed.py` @ `6c4c1911d01ae875eb537dfafeaa0345c6f12ab4`（`c948f392127dd759784a125ed21c9eeac97c8ace`） | 公開 X oEmbed ID／內容查核。 |

## 孤兒分支歸檔

| 原 SHA | 新位置與範圍 |
| --- | --- |
| `f4f31a0` | `finmind-futures-20261021/probe_futures_provider.py` 與 `finmind-futures-probe.yml`；FinMind futures tick／無 token 試驗，不是正式期貨 adapter |
| `45bb543` | `shioaji-quote-20261021/probe_shioaji_quote.py` 與 `shioaji-quote-probe.yml`；唯讀 TX Tick 訂閱，不下單 |
| `b45c61e` | 僅記錄舊 Fugle workflow branch trigger 差異，不歸檔檔案、不恢復觸發 |
| `fdd4d82` | `docs/REPAIR_STATE.md` 五項已移入 `docs/repair_queue.json` 的 legacy_register 與 `docs/muse-handoff.md`；無新增 VERIFIED |

兩個分支 YAML 原始來源為上述 SHA 的 `.github/workflows/<filename>`，歸檔版只把 Python 呼叫改成新 CLI 路徑。YAML 位在 experiments 下，不被 Actions 掃描；若將來要復用，先開 PR 重審，不直接搬回。

### Shioaji login 修正歷史（只保留工程證據）

- `b79f1fb`：加入唯讀期貨訂閱 probe。
- `7f7c6bf`：使用既有 Actions 秘密設定測試。
- `096955b`：設定後重跑；commit 本身不證明來源已通。
- `e8d6335`：新增 client/login/contract/callback/subscribe 故障階段，僅記 error type。
- `45bb543`：移除不相容的 `contracts_timeout=15000` login 參數，保留 `api.login(api_key=key, secret_key=secret)`。不把舊 SDK probe 當現行正式 adapter。

## Workflow 保留決策

`scenario-experiment.yml` 仍有獨有 live intraday 驗收：`fresh_stocks > 0` 與 `shioaji_selected > 0`。手動 intraday 入口只有收集／發布，fresh cycle 沒有 intraday；所以本次不歸檔它，也不改任何 workflow 排程或時間。`fresh-report-cycle.yml` 與 `preview-market-collection.yml` 成對保留。

四個原分支均未刪；PR／issue 均未關。合併後交由 Muse 再核對 branch head 及移轉結果，才處理孤兒分支。
