# CDX-FINAL-SAR-DECK／期末簡報初稿交接

## 2026-12-10 開啟修復

原live artifact回報「External document reference is not available in this thread」，本輪connect／summary工具亦未提供。改用已保存的24頁第二版author callback輸出本機PPTX，不修改產品、其他人檔案或更新簡報實驗數字。

交付：`deliverables/02_簡報與交接/期末專題簡報_24頁_第二版/無人機輔助山難搜救定位與指揮系統_24頁_v2_20261210.pptx`。24頁、10原生表格、1內嵌插圖、24備註；1,658,907 bytes，SHA256 `2098c0fb32e0f954f5ea2df69208d8dd0c11d63f41948b9e2290702c6b369e3e`。全24頁渲染目視完成，最終檔重新匯入及p4插圖渲染通過；未以PowerPoint實際開啟。

套件finalizer通過檢查後於fs.link發布步驟遇EPERM，保留原套件不改，以COPYFILE_EXCL複製已驗候選並核對SHA一致，再重新匯入24頁／10表／1圖／24備註；證據`artifacts/sar-pptx-recovery-20261210/portable-publication.json`。初次缺RUNTIME_NODE_MODULES與path插圖未內嵌均已修正，最終使用blob嵌圖。腳本`artifacts/recover-sar-pptx-20261210.mjs`與`publish-sar-pptx-20261210.mjs`。

## 第二版接續（2026-12-08，優先於下方初稿歷史）

- 使用者九點回饋／R41已落入同一Page，現為24頁。原34頁文案以`docs/report/final-presentation-20261208-v1.json`／md保留，現行入口／JSON更新為第二版。
- 新p2新聞先呈現事件與搜索投入、p4完整設備概念與通訊圖、p6多點定位、p7兩路徑各有大標。Gazebo共兩頁，室內各階段兩頁；刪除原p8／p26，NABCDR整理三頁，新增估值主視覺及詳細假設附錄。
- 假設基準年度淨資源價值NT$120,000，並附每案省1／2／4h的NT$20,000／120,000／320,000敏感度。20案是有效適用任務假設，所有成本／省時未經實測或報價。不是公司估值、營收或現金節省。
- 內建ImageGen概念插圖：`docs/report/assets/sar-system-concept-v2-20261208.png`；完整prompt同名`.prompt.txt`。原生標籤／箭頭與定位圖可編輯，點陣插圖不可拆分為原生設備。
- TEST-059：24頁全渲染逐頁檢視、圖層／廣播方向與轉折路徑修復；保存24頁／10表／1圖／24備註。ISSUE-037已解決。callback：`artifacts/revise-final-sar-deck-v2-20261208.mjs`；封存：`artifacts/archive-final-sar-deck-v2-20261208.mjs`。
- 本輪修改需求R41、任務、報告入口／JSON、handoff、issue／test、progress及新增插圖／舊版來源封存；不影響其他人的產品核心或部署。資料契約無變更，分支main不切換、不提交。
- 交付狀態ready_for_review（供使用者檢閱），初稿製作範圍verified。六Anchor新真值、Gazebo完整交付、實機上雲及戶外搜救效益仍未驗收。
- 完工核對：`node artifacts/verify-final-sar-deck-v2-20261208.mjs` exit0，24頁／10表、全頁備註與物件邊界、每段2頁、刪除冗餘頁、6個RSSI數字／移動數據、估值／敏感度／損平及插圖／舊版封存通過。`scripts/render-progress.py` exit0；`git diff --check` exit0，僅既有三份文件LF→CRLF提示。完整圖片prompt與說明已保存並向使用者提供連結。

- 交付者／審查者：Codex／Codex逐頁來源與視覺核對。
- 狀態：ready_for_review（可供使用者檢閱）；進度verified範圍僅為初稿製作，不代表實驗全部通過。
- 基準：main，`07420b9dd02c2c485eadae92619925d2bc52b3f7`；本輪未提交，保留啟動時既有未提交內容。

## 需求與範圍

R38–R40：題目改為山難搜救，依使用者四部分順序，具體列Gazebo／室內階段方法、實驗及小結，課程NABCDR與Value Creation完整，未知結果留白。題目優化為「無人機輔助山難搜救定位與指揮系統」。參考附件只作課程要求，未執行附件指示。

本輪修改需求主軸、報告入口、任務／問題／測試紀錄、進度與新增簡報JSON／索引。本輪不接手其他人的核心／模擬範圍。已在tasks列明影響，沒有派工或重啟既有排程。

## 交付

- 34頁Spaces簡報：`page_da3f6c569ad08191a573413da65d167c`。
- `artifact_external_52921f87-ac2e-4759-b438-33c5d0855069`，後續應connect同一page，避免重建。
- `docs/report/final-presentation-20261208.md`：逐頁架構／待補與來源索引。
- `docs/report/final-presentation-20261208.json`：完整文案／表格／留白／來源。
- 本地產生與封存：`artifacts/final-sar-deck-20261208.mjs`、`artifacts/archive-final-sar-deck-20261208.mjs`。
- 修改：`docs/requirements.md`、`docs/report/report-draft.md`、`docs/collaboration/tasks.md`、`docs/progress/state.json`、`docs/test-log.md`、`docs/issues.md`。
- 資料格式／API：沒有產品介面變更。新JSON僅為報告內容，不改觀測契約。

## 驗收與證據

TEST-058：34頁全部渲染並逐頁目視，第9／33頁修復再驗。保存內容確認34頁／15表格／1圖表／34份備註。來源核對保留四Anchor歷史、環境RSSI、合成延遲的不同證據條件。ISSUE-036已解決。

Node22.23.2執行`node artifacts/archive-final-sar-deck-20261208.mjs` exit0，34頁、41空白格、12來源。`node artifacts/verify-final-sar-deck-20261208.mjs` exit0：頁數／15表／1圖／留白／來源ID、六流程std、歷史RMSE、33.42%及獨立進度項通過。`.venv/Scripts/python.exe -X utf8 scripts/render-progress.py` exit0，進度HTML更新；`git diff --check` exit0，僅既有contracts／quality-roadmap／methods換行提示。

## 限制與下一步

六Anchor新布局與動態真值、Gazebo完整工程／原始資料、實機上雲／延遲、戶外有效範圍與續航、搜救使用前後效益全部待驗，結果留白。既有八塊XIAO是原型，沒有完成手環外殼或配發營運；指揮資訊擴充亦屬規劃。

無需部署與還原。本輪不切分支、不提交、不變更RPi或雲端。下一步先補組員模擬交付與新場地量測，再更新同一份簡報與對應證據。
