# 最小送達核對

使用五日查核輸出的本機 JSON，執行 `python delivery_evidence.py /tmp/DAILY_HEALTH.json`。有平台獨立送達事件時可加 `--receipts /私有路徑/receipts.json`。不提交任何回執或平台識別。沒有回執時不生成假資料。

回執檔為 JSON 陣列。每筆須由可信轉接端把平台事件關聯至發送時保存的 date、slot、run_id（字串）、report_sha、original_sha、original_blob，另附 source 為 PLATFORM_RECEIPT、event 為 DELIVERED、帶時區 delivered_at 與原始回執的 receipt_sha256。不可直接從事後查核表複製欄位冒充關聯。

本工具只核對準時正式包的欄位一致性、時間及重複性。MATCHED_PENDING_AUTHENTICATION 須另外向平台核實原始回執和發送對應。現階段缺可信平台驗章或回查介面，delivery_ack 保留 UNKNOWN，成功推送、已寄出或檔案存在均不足以證實送達。
