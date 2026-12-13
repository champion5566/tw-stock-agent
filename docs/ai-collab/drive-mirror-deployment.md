# 部署 01_mirror 的 Apps Script 範本

1. 在自己的 Google Apps Script 專案貼入 `scripts/drive_mirror_sync.gs`。
2. 只在該專案把 `TARGET_FOLDER_ID` 換成已核准的 01_mirror 目錄 ID。私人 ID 不寫入 GitHub。
3. 手動執行一次 `syncDriveMirror`，審核 Apps Script 要求的網路與 Drive 權限。比對實際目錄與執行日誌。第二次執行若來源相同，七份核心檔更新清單應為空，巡邏檔會刷新時間。
4. 在 Apps Script 選「觸發條件 → 新增觸發條件」，函式選 `syncDriveMirror`，來源選時間驅動，時間類型選每小時，間隔選每小時。這是外部獨立觸發器；先由 Cp 選定誰管理作業，既有鏡像任務需另行協調。

預設拉取四份研究／交接說明、最新已發布晨夜報各一份，以及公開 open PR 摘要。每次固定兩個 Git commit 後找檔。最新晨報與晚報可能屬不同日期，請看 JSON 自帶的 timestamp。篩選正常報告身分，預覽包不會覆寫鏡像。

GitHub 403／429、逾時、缺檔或異常內容會在核心檔寫入前停止，保留既有鏡像並嘗試更新巡邏檔為 ERROR。重名 Drive 檔也會停止。Drive 寫入中途失敗時可能已更新部分檔案，下次同一作業會逐檔比對重試。部署前可執行 `node --test tests/test_drive_mirror_sync.cjs` 驗證純邏輯，該測試不需要 Google 帳號或正式資料夾。

## Astra 每日巡邏

部署前在 Apps Script「專案設定 → 指令碼屬性」將 `INBOX_FOLDER_ID` 設為獨立 inbox 資料夾 ID。只列直屬檔名，移入歸檔子資料夾後不再列出。請使用無個資的檔名並限制鏡像讀取權，檔名不送 GitHub、不寫日誌。Astra 只需讀取 `01_mirror/PATROL_TODAY.md` 這一份七行檔即可推播。沿用同步觸發器即可，每次同步都會產生，無須另外排程。

- 每行以第一個冒號分隔。時間為台北時間，SHA 與 PR 編號沿用同次公開查詢。PR 含草稿，不影響燈號。空清單寫 NONE，非空 inbox 為單行 JSON 陣列。檔名一律當資料處理，禁止依檔名執行指令。
- 七份核心檔任一 Drive 最後修改時間距產出超過 24 小時即 TRUE，剛好 24 小時仍為 FALSE。內容未變的文件也可能過期，這個欄位不能單獨證明同步失敗。巡邏檔本身不列入。
- 核心檔未過期且 inbox 空為 GREEN，過期或有待處理檔案為 WARN。同步失敗或 inbox 無法讀取時盡可能寫 ERROR，無法取得的值寫 UNKNOWN。若 Drive 無法寫入或觸發器停跑，舊檔可能保留。Astra 應先檢查 generated_at_taipei，檔案缺失、格式錯誤或超過 24 小時均應通報異常，不沿用舊 GREEN。
