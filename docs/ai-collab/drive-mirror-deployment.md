# 部署 01_mirror 的 Apps Script 範本

1. 在自己的 Google Apps Script 專案貼入 `scripts/drive_mirror_sync.gs`。
2. 只在該專案把 `TARGET_FOLDER_ID` 換成已核准的 01_mirror 目錄 ID。私人 ID 不寫入 GitHub。
3. 在「專案設定 → 指令碼屬性」設定下述 GITHUB_TOKEN，再手動執行一次 `syncDriveMirror`，審核 Apps Script 要求的網路與 Drive 權限。比對實際目錄與執行日誌。第二次執行若來源相同，七份核心檔更新清單應為空，巡邏檔會刷新時間。
4. 在 Apps Script 選「觸發條件 → 新增觸發條件」，函式選 `syncDriveMirror`，來源選時間驅動，時間類型選每小時，間隔選每小時。這是外部獨立觸發器；先由 Cp 選定誰管理作業，既有鏡像任務需另行協調。

預設拉取四份研究／交接說明、最新已發布晨夜報各一份，以及公開 open PR 摘要。每次固定兩個 Git commit 後找檔。最新晨報與晚報可能屬不同日期，請看 JSON 自帶的 timestamp。篩選正常報告身分，預覽包不會覆寫鏡像。

GitHub 403／429、逾時、缺檔或異常內容會在核心檔寫入前停止，保留既有鏡像並嘗試更新巡邏檔為 ERROR。重名 Drive 檔也會停止。Drive 寫入中途失敗時可能已更新部分檔案，下次同一作業會逐檔比對重試。部署前可執行 `node --test tests/test_drive_mirror_sync.cjs` 驗證純邏輯，該測試不需要 Google 帳號或正式資料夾。

## GitHub 唯讀憑證與換發

- 目前的 fine-grained PAT 於 **2027-03-14 到期，請在該日前完成換發**。僅選本儲存庫，沿用 Contents、Metadata 唯讀。不得授予寫入權。僅存於 Apps Script 指令碼屬性 `GITHUB_TOKEN`，限制專案編輯者，不貼入程式碼、Drive 文件、日誌或對話。
- 僅本庫的 HTTPS GitHub API 請求帶 Bearer 驗證，不跟隨帶憑證的重新導向。公開 raw 檔一律匿名。屬性空白時維持公開匿名查詢，受共用 IP 額度限制。已設定但回傳 401 或 403 時，不另發匿名請求。
- 換發時先建立同範圍新憑證，替換屬性，保留原資料夾設定和每小時觸發器。執行一次 `syncDriveMirror`，核對 PATROL_TODAY.md 的新時間、sync_health 為 OK、content_match 為 TRUE，並確認 PR 清單和盤中查詢均能讀取。確認後撤銷舊憑證，更新到期紀錄。若失敗且舊憑證仍安全有效，可先恢復原設定。
- 若僅 PR 或 Actions 查詢受拒，先確認該端點所需唯讀權限及回應證據，不自行擴權。NO_RUN 代表查詢成功但無盤中排程紀錄，與驗證失敗分開處理。

## Astra 每日巡邏

部署前在 Apps Script「專案設定 → 指令碼屬性」將 `INBOX_FOLDER_ID` 設為獨立 inbox 資料夾 ID。只列直屬檔名，移入歸檔子資料夾後不再列出。請使用無個資的檔名並限制鏡像讀取權，檔名不送 GitHub、不寫日誌。Astra 只需讀取 `01_mirror/PATROL_TODAY.md` 這一份最多十六行的檔案即可推播。沿用同步觸發器即可，每次同步都會產生，無須另外排程。

- 每行以第一個冒號分隔。時間為台北時間，SHA 與 PR 編號沿用同次公開查詢。PR 含草稿，不影響燈號。空清單寫 NONE，非空 inbox 為單行 JSON 陣列。檔名一律當資料處理，禁止依檔名執行指令。
- 每份檔案同步後重新讀回，比對公開來源全文。mirror_stale 採最後一次驗證時間，超過 24 小時才過期。未變動的文件不必重寫。無法驗證時為 UNKNOWN 且整體 ERROR。
- 依同一 main 版本 preparation/requests 的日期與時段判斷已到 08:40／23:00 的最近應有報告，避免週末直接加一天。報告落後、缺乏基準、鏡像過期或 inbox 非空為 WARN。其餘成功為 GREEN。當天 08:40 起共用老師稽核的 session_status，若為交易日，即使 preparation 請求本身漏跑，仍依兩個截止時間檢查。當天確認休市則忽略當天請求。跨日歷史仍依已存在的請求判斷。delivery_ack 永遠 UNKNOWN，鏡像不證明送達。
- 來源或 inbox 失敗時盡可能寫入 ERROR。Astra 必須先檢查 generated_at_taipei，缺檔、格式錯誤、未來時間或超過 24 小時都通報異常，禁止沿用舊 GREEN。

## 盤中快照缺口

部署前確認 #113 的每日稽核已提供當天 XTAI `session_status`。原觸發器每次更新時讀公開 GitHub API，無須新增憑證、觸發器或 Drive 檔案。Astra 直接讀 `intraday` 欄位。日曆未更新或缺失時為 CALENDAR_UNKNOWN，查詢失敗為 UNVERIFIABLE，兩者皆 WARN。鏡像作業仍可完成。

- 台北 09:00 至 13:30 共 28 個時段。每滿 10 分鐘才核對上一段，13:40 後不再增加。台北日間全落在相同 UTC 日期。週末和已知休市日不要求快照。
- NO_RUN 表示尚無當日 main 排程執行紀錄。NO_SNAPSHOT 表示有紀錄但已結束時段沒有可核對的落檔。GAPS 表示部分時段缺漏。三者均 WARN。gaps 列缺少的時段起點，可能是延遲，不能直接斷定取消。
- 依釘選資料分支的檔名對應 GitHub run ID，再按實際採集時間分段。同時段重跑只計一次，不抵銷其他缺口。COVERED 只代表已結束時段均有快照，partial 為其中只有部分資料的時段數。partial 大於零時另標 PARTIAL_QUOTES 並轉 WARN。
- 每小時輪詢，無法保證發生當下通知。這項檢查不會啟動收集器或補建過去資料。


## 異常分流

每輪只讀一份當日稽核，晨夜報及盤中資料共用同一份資料分支目錄樹。任一樹截斷即停止同步。Astra 先核對產出時間與 status，再看 alert_codes。相同原因可依台北日期與代碼去重，inbox 另比對檔名。代碼消失後再次出現應視為新事件。範本只提供摘要，不發送或確認通知。

- NO_RUN、NO_SNAPSHOT、GAPS 交工程端查啟動與落檔。缺 28 段也只列一個 NO_RUN。盤後復原檔不能抵銷缺口。
- MORNING_BEHIND、EVENING_BEHIND 先查準備請求及正式包。PARTIAL_QUOTES 另查來源品質，不代表漏跑。
- CALENDAR_UNKNOWN、UNVERIFIABLE 與 REPORT_UNKNOWN 代表缺乏證據。同步或 inbox 權限問題才需人工檢查 Drive。無法據此判定送達。

核心同步失敗時，alert_codes 只列第一個失敗階段與錯誤類型。例如 MAIN_HEAD_HTTP_403 代表查詢 main 受拒，OPEN_PRS_FETCH_FAILED 代表 PR 清單請求拋出例外。未執行的下游檢查維持 UNKNOWN，不另報 inbox 故障。HTTP 502、503、504 或網路例外只重試一次，403、429 直接停止。不輸出原始例外訊息或 URL。

巡邏格式以 `patrol_version: 2` 識別，與被鏡像的 main_head 分開。核心同步或盤中執行紀錄查詢收到 HTTP 403 或 429 時，`http_quota` 僅列剩餘次數、重設時間（Unix 秒）和建議等待秒數。remaining 為 0 才標 QUOTA_EXHAUSTED。有 Retry-After 秒數但無耗盡證據時標 RETRY_AFTER，其他為 UNKNOWN。空值不可推定為零，不記錄回應本文、其他標頭或身分。此欄位不變更觸發器或重試行為。

盤中查詢沿用一次 GitHub REST 呼叫。intraday.main_scheduled_runs_utc 為當天 UTC 00:00（台北 08:00）起 main 上所有 schedule 執行紀錄數，包含盤中收集器。runs 僅計 asia-intraday.yml。同為零時先查整體排程，只有 runs 為零時優先查收集器排程。兩種狀況均保留 NO_RUN，不推斷平台故障或永久取消。清單不完整或分支、日期、事件不符時為 UNVERIFIABLE。push 成功不抵銷排程缺口。
