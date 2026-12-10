# 三 AI 共用延續紀錄

## 寫入規則

- 此檔保存跨工作階段的事實與決策；下一步的順序放在 [NEXT_ACTION.md](NEXT_ACTION.md)，單次交接使用 [HANDOFF.md](HANDOFF.md)。
- 開始前先讀此檔與 NEXT_ACTION.md，核對目前分支、版本及證據；收尾先更新兩檔，再開 PR。
- 各區最新紀錄在前，寫明日期、時區、狀態、證據 commit SHA 或檔案路徑（可釘版本時使用 `SHA:path`）。範本的尖括號內容須替換，不得當成事實。
- 只把已驗證內容寫成事實；未驗證推測一律標 `ASSUMPTION`，附查證方式。未執行的測試明寫未執行，不能把 CI、發布或送達混為同一完成狀態。
- 保留歷史脈絡；新證據推翻舊說法時，新增更正並連回原紀錄。決策被較新明確需求取代時，記取代日期與依據，避免照舊方案改錯。
- 不寫私人部位、股數、成本、損益、帳戶、密碼、憑證值、私人 prompt 或對話；證據只連結可公開的工程資料。

## 做完

<!-- 最新在前；只有符合驗收條件才放這裡。 -->

- `2026-12-10 10:22–10:23 Asia/Taipei`｜`PR #85 合併`｜完成範圍：v3 大腦與神經系統模型進 main，分支已刪，分支數回到 11｜證據：merge commit `83d0d26`，PR #85，unit 檢查通過｜限制：docs-only，audit 未觸發
- `2026-12-10 09:52–09:54 Asia/Taipei`｜`PR #84 合併`｜完成範圍：三 AI 共用交接區（CONTINUITY／NEXT_ACTION／HANDOFF＋AGENTS 入口）進 main，分支已刪，分支數回到 11｜證據：merge commit `0c13f16`，PR #84，unit 檢查通過｜限制：docs-only，audit 未觸發
- `2026-12-10 09:25–09:28 Asia/Taipei`｜`PR #83 合併、PR #82 關閉`｜完成範圍：歷史 probes 歸檔、五項 repair 台帳移轉進 main；#82 已被取代故關閉未合併；共刪 6 個分支，分支數由 17 減至 11｜證據：merge commit `ebd7522`，PR #83（209 測通過），PR #82｜限制：2026-11-16 夜報缺包仍未結案
- `2026-12-10 09:16 Asia/Taipei`｜`刪除 64 個已合併分支`｜完成範圍：分支總數由 80 減至 16｜證據：瀏覽器任務 08:58–09:16，三次搜尋確認無殘留｜限制：4 個孤兒分支當時未刪，後由 #83 歸檔後刪除
- `2026-12-10 08:38–08:44 Asia/Taipei`｜`刪除 5 個已合併分支`｜完成範圍：#77–#81 的 head 分支已刪，分支總數由 84 減至 79｜證據：瀏覽器任務，搜尋確認無殘留｜限制：無
- `2026-12-10 Asia/Taipei`｜`三個 AI 分工表 v3`｜完成範圍：14 項主責、邊界、成本上限 $39.99/月、大腦與神經系統模型、Gemini／Dot 審查已彙整；Drive「AI 協作」資料夾有最新 xlsx 與兩份交接檔鏡像｜證據：Drive 檔案 ID `14h-5CkYmFJGEOypm9qbhyObbPlU_Hy9z`，本地 `ai-division-table.xlsx`｜限制：Codex 審查尚未回覆

## 做到一半

- `2026-12-10 Asia/Taipei`｜`分工表三方審查`｜停在：Gemini（13 同意／1 不同意，已採納）、Dot（8 同意／6 不同意，已逐項處置）已收；Codex 尚未回覆｜缺：Codex 自評｜證據：分工表「互通版」頁審查紀錄｜接續：收到 Codex 回覆後彙整，主責只憑證據改
- `2026-12-10 Asia/Taipei`｜`9 個 open PR 與 3 個 issue 的處置`｜停在：Codex 交接（PR #82）已有建議處置，尚未執行｜缺：Cp 對每項的個別確認｜證據：docs/muse-handoff.md，PR #76／#61／#57／#45／#44／#43／#42／#31／#28，issue #41／#24／#13｜接續：優先 #45 修整後合併、#44 VIX 契約不一致、#13 五日驗收、#76 去重；每項另行確認才動
- `2026-11-16 Asia/Taipei`｜`夜報缺包事件`｜停在：第一個可證缺口是 22:58 前無採集 run 與準備請求；其後跨午夜的 run 無法修補原時間點｜缺：原始排程 occurrence／queue／drop 紀錄、準備任務寫入 trace｜證據：issue #41｜接續：找到可定位證據前保持未結案，不裝作沒事

## 壞掉或卡住

- `2026-12-10 Asia/Taipei`｜`本地 verify.sh 跑不起來`｜第一個失敗／未驗證步驟：Muse 電腦的執行風險檢查攔阻 clone 內容的執行與測試｜實際錯誤：系統禁止執行、測試或在該目錄跑 git 指令｜影響：本地無測試數可用｜證據：Cp 09:20 同意仍被攔阻｜恢復條件：改在 GitHub Actions 跑，以 Actions 實際測試數驗收
- `2026-12-10 Asia/Taipei`｜`Dot→Muse 自動轉交未驗證`｜第一個失敗／未驗證步驟：Dot 12/9 排了單次驗收，但未驗證能自動轉交 Muse｜實際錯誤：無，屬未驗證｜影響：Dot 線索仍需 Cp 轉貼｜證據：Dot 審查 H14｜恢復條件：驗證通過前不寫成已打通
- `2026-12-10 Asia/Taipei`｜`Gemini 無 GitHub 權限`｜第一個失敗／未驗證步驟：Gemini 網頁／App 無 GitHub OAuth／API，不能寫入 repo，也不能保證讀到最新原始檔｜實際錯誤：無，屬權限邊界｜影響：Gemini 開工讀不到最新交接檔｜證據：Gemini 2026-12-10 回覆｜恢復條件：Muse 每 6 小時把兩檔鏡像到 Drive「AI 協作」資料夾（排程 ai-collab-drive-mirror-sync），Gemini 在 Drive 讀

## 已決定的事（不要重開）

- `2026-12-10 Asia/Taipei`｜決定：大腦與神經系統模型（v3）：決策大腦是 Cp；領域大腦是 Codex（工程）、Gemini（研究）、Dot（偵查）；Muse 是神經系統與執行層，只做分流、查核、紀錄、執行｜原因與依據：分工表 v3，社群共識（協調者要輕、權限即架構）｜適用範圍：三 AI 全部工作｜只有在 Cp 明確改模型時重議
- `2026-12-10 Asia/Taipei`｜決定：成本上限 $39.99/月（Muse $0＋ChatGPT Plus $20＋Gemini $19.99），不升級、不買 credits，除非 Cp 另行同意｜原因與依據：Cp 指示｜適用範圍：全部訂閱與加購｜只有在 Cp 另行同意時重議
- `2026-12-10 Asia/Taipei`｜決定：只有 Muse 是主動出口；任何 AI 不自動下單；模型 UNCALIBRATED，不當預測；篩選名單須經 FinMind 正式路徑複核｜原因與依據：分工表「邊界與紅線」頁｜適用範圍：全部工作｜只有在 Cp 明確放寬時重議；AI 不能互相授權
- `2026-12-10 Asia/Taipei`｜決定：刪分支與合併都要有前後數字與 Cp 同意或既有指示；未核對分支先歸檔／移轉再刪；不改排程時間｜原因與依據：PR #83 紅線、分支清理實績 84→11｜適用範圍：GitHub 治理｜只有在 Cp 明確改規則時重議

## 踩過的坑

- `2026-12-10 Asia/Taipei`｜觸發條件：GitHub 登入｜錯誤做法：用密碼登入｜安全做法：用帳號連結的 Google 身分登入，密碼登入會被拒｜證據：2026-12-10 兩次登入實測
- `2026-12-10 Asia/Taipei`｜觸發條件：本地跑 verify.sh｜錯誤做法：Cp 同意後硬跑或繞過攔阻｜安全做法：停手，改在 GitHub Actions 跑，以實際測試數驗收｜證據：2026-12-10 兩次攔阻紀錄
- `2026-12-10 Asia/Taipei`｜觸發條件：兩個 PR 同時帶同一份新檔案｜錯誤做法：先合併 #82 再處理 #83｜安全做法：先合併帶移轉補充的 #83，再關閉已被取代的 #82｜證據：PR #83 與 #82 皆含 docs/muse-handoff.md

## 東西放哪裡

| 用途 | 路徑／入口 | 版本或查核依據 | 使用限制 |
| --- | --- | --- | --- |
| 分工表 | Drive「AI 協作」／三個 AI 分工表.xlsx | v3，2026-12-10 | 主責只憑證據改 |
| 共用交接區 | docs/ai-collab/CONTINUITY.md、NEXT_ACTION.md、HANDOFF.md | main，PR #84（0c13f16） | 真相來源在 GitHub |
| Drive 鏡像 | Drive「AI 協作」／CONTINUITY.md、NEXT_ACTION.md | 每 6 小時同步 | 只供 Gemini 讀，不在 Drive 改 |
| 晨夜報 | reports/2026-12-10/morning.json 等，data/snapshots 分支 | 2026-12-10 晨報 DATA_PARTIAL（日經 DELAYED） | 送達 ACK 為 UNKNOWN，不謊稱已送達 |
| 模型狀態 | ledger/model_scoreboard.json | UNCALIBRATED，formal_sample_eligible=false | 不當預測 |

## 大腦與神經系統（v3 模型，2026-12-10）

- 決策大腦：Cp。唯一能決定交易、合併、寄出、花錢的人，任何 AI 都不能代替。
- 領域大腦：Codex 是工程大腦（寫程式與修 PR 的思考）；Gemini 是研究大腦（Deep Research 與篩選邏輯的思考）；Dot 是偵查大腦（主動發現線索與 ChatGPT 生態的思考）。
- 神經系統與執行層：Muse。只做分流、查核、紀錄、執行，不做長篇生成。Muse 不是大腦，是讓大腦的決定落地的神經系統。
- 控制面與推理面分開：推理面（各 AI）只提方案，控制面（權限、紅線、Cp 核准）才放行。Muse 的權限是執行權，不是決策權。
- 協調者要輕：Muse 的輸出保持短與模板化（晨夜報三行白話、查核前後數字、彙整一頁），長篇生成交 Gemini、寫程式交 Codex、主動偵查交 Dot。單次請求只跑一個專家，不三個 AI 各做一份重複燒額度。
- 降級路徑：Muse 免費額度撞上限時，狀態留在 GitHub docs/ai-collab 與 Drive，Codex 照常開 Draft PR、Gemini 照常做研究、Dot 照常偵查，Cp 可直接指定任一 AI；Muse 恢復後從 CONTINUITY.md 接回，不重做。
- 多 AI 憑權限賺回位置，不是憑頭銜：Muse 憑跨帳號與 GitHub 操作權、Codex 憑 repo 寫入與 CI、Gemini 憑 Deep Research 與 1M context、Dot 憑 ChatGPT 生態與主動偵查。
