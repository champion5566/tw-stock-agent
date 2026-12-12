# 部署 01_mirror 的 Apps Script 範本

1. 在自己的 Google Apps Script 專案貼入 `scripts/drive_mirror_sync.gs`。
2. 只在該專案把 `TARGET_FOLDER_ID` 換成已核准的 01_mirror 目錄 ID。私人 ID 不寫入 GitHub。
3. 手動執行一次 `syncDriveMirror`，審核 Apps Script 要求的網路與 Drive 權限。比對實際目錄與執行日誌。第二次執行若來源相同，更新清單應為空。
4. 在 Apps Script 選「觸發條件 → 新增觸發條件」，函式選 `syncDriveMirror`，來源選時間驅動，時間類型選每小時，間隔選每小時。這是外部獨立觸發器；先由 Cp 選定誰管理作業，既有鏡像任務需另行協調。

預設拉取四份研究／交接說明、最新已發布晨夜報各一份，以及公開 open PR 摘要。每次固定兩個 Git commit 後找檔。最新晨報與晚報可能屬不同日期，請看 JSON 自帶的 timestamp。篩選正常報告身分，預覽包不會覆寫鏡像。

GitHub 403／429、逾時、缺檔或異常內容會在寫入前停止，保留既有鏡像。重名 Drive 檔也會停止。Drive 寫入中途失敗時可能已更新部分檔案，下次同一作業會逐檔比對重試。部署前可執行 `node --test tests/test_drive_mirror_sync.cjs` 驗證純邏輯，該測試不需要 Google 帳號或正式資料夾。
