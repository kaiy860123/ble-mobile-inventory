# 測試紀錄

## TEST-073：24頁期末簡報本機PowerPoint開啟修復（2026-12-10）

- 原Spaces參照失效，依保存的第二版內容與author callback輸出PPTX；Node24.22.3／Artifact Tool2.8.194，bundled Python。保留原24頁文案與數據，不混入新實驗。
- `recover-sar-pptx-20261210.mjs`重建24頁並全頁渲染目視；修正缺RUNTIME_NODE_MODULES與插圖path未內嵌。finalizer通過其完整檢查／重新匯入後，fs.link發布遭EPERM（ISSUE-046），並非檔案驗證失敗。原套件未改。
- `publish-sar-pptx-20261210.mjs` exit0：COPYFILE_EXCL複製相同已驗bytes，SHA核對一致、再次importPptx確認24頁／10表／1內嵌圖／24備註，p4匯入後渲染目視通過；全24頁亦已目視。未宣稱PowerPoint應用實開。
- 最終`deliverables/02_簡報與交接/期末專題簡報_24頁_第二版/無人機輔助山難搜救定位與指揮系統_24頁_v2_20261210.pptx`，1,658,907 bytes，SHA256 `2098c0fb32e0f954f5ea2df69208d8dd0c11d63f41948b9e2290702c6b369e3e`；私人證據`artifacts/sar-pptx-recovery-20261210/portable-publication.json`。沒有核心／實機／雲端變動。

## TEST-059：期末簡報第二版敘事、圖解與估值（2026-12-08）

- 依使用者九點回饋與R41修改同一Spaces Page／artifact，保留封面、以24頁取代34頁，不另建簡報。新聞官方來源重查4天／40人次／2架次；p2日期行加官方原文連結。原p8規劃與p26救援前後比較刪除。
- 內建ImageGen生成單張手環／無人機＋天線＋接收器＋RPi／雲端／現場指揮官Web概念插圖，複製至docs/report/assets；prompt與使用條件同目錄。插圖明示AI概念，標籤／資料流原生可編輯；多點定位、六Anchor、Target轉折掃描與雲端圖均為原生物件。
- Artifact Session保存成功，最後確認24頁、10原生表格、1插圖、24頁備註。`presentation.render()`全部24頁渲染1280×720並逐頁檢視；p4圖層、p14轉折／廣播方向修正後再渲染目視。最後p4廣播／RSSI說明再次精確化。ISSUE-037已解決。
- Gazebo p8–9共2頁，室內I1 p10–11、I2 p12–13、I3 p14–15、I4 p16–17，每階段至多2頁並含方法、結果及小結。六Anchor／Gazebo／實機上雲未知結果仍空白；四Anchor歷史數據與環境RSSI／synthetic延遲分開標示。
- 估值是假設情境：20有效任務×10人×2h×500＝200,000元毛工時等值；設備150,000÷3年＋固定營運20,000＋20案×500操作＝80,000元年度成本，淨值120,000。省1／2／4h敏感度為20,000／120,000／320,000；年度損平16／8有效任務（省1／2h）。非生命、營收、公司估值或已實現現金節省，全部價格／有效任務／省時皆假設。
- `node artifacts/archive-final-sar-deck-v2-20261208.mjs` exit0（Node22.23.2），保留-v1文案，現行JSON封存24頁布局／備註／來源／估值／authoring source，更新報告與進度。核對命令及最終結果續列同任務交接。
- `node artifacts/verify-final-sar-deck-v2-20261208.mjs` exit0：24頁／10表、全頁備註與畫布邊界、階段2頁上限、刪除冗餘頁、RSSI六數與歷史移動數據、估值／敏感度／損平、插圖與舊版保存通過；`scripts/render-progress.py` exit0，`git diff --check` exit0（僅既有三文件換行提示）。
- 未新增實機、Gazebo、雲端或定位精度實驗，沒有核心／韌體變更，不執行無關整庫回歸。未宣稱PowerPoint實開或PPTX匯出驗收。

## TEST-058：山難搜救主軸期末簡報初稿（2026-12-08）

- 基準main `07420b9dd02c2c485eadae92619925d2bc52b3f7`，開始即有既有未提交程式／文件，保留不覆寫。需求R38–R40僅新增主軸與簡報，不部署或修改核心。
- 透過Spaces create／connect及Artifact Session持續保存同一artifact `artifact_external_52921f87-ac2e-4759-b438-33c5d0855069`（page_da3f6c569ad08191a573413da65d167c）；最終34頁，15原生表格、1原生RSSI圖表，34頁講者備註皆有內容，架構流程為原生可編輯物件。
- `presentation.render()`渲染全34頁，每頁1280×720 PNG已逐頁目視；第9／33頁修正後`presentation.render({slide:[8,32]})`再渲染目視通過（ISSUE-036）。未宣稱PowerPoint實開或PPTX匯出驗收。
- 原始數字逐項對docs/report/report-draft.md、rssi-cascade-experiment.md：靜止std六值7.643／5.200／3.688／4.520／3.462／2.742；無噪synthetic延遲0／2／4／3／5／10；TEST-035與037原／候選RMSE及共同有效樣本均保留。來源、四Anchor舊布局、環境位址／合成延遲限制明示，未知41格為空字串。
- 網路第一手資料查核：消防局搜救案例、Bluetooth SIG廣播／掃描與鏈路、NOAA PLB、Espressif，以及Sensors 2021 DOI 10.3390/s21206810。來源URL／DOI在講者備註與docs/report/final-presentation-20261208.json。
- `node artifacts/archive-final-sar-deck-20261208.mjs` exit0，Node22.23.2；輸出34頁／41空白結果格／12來源，建立逐頁JSON、報告索引及獨立進度項。後續來源核對、render-progress、diff檢查結果見同任務交接。
- `node artifacts/verify-final-sar-deck-20261208.mjs` exit0，驗證34頁／15表／1圖／41空白格、來源ID、六流程std、歷史RMSE、33.42%與獨立進度項；`scripts/render-progress.py` exit0；`git diff --check` exit0（僅既有三文件LF→CRLF提示）。
- 未新做硬體量測、定位回歸、browser、Gazebo或雲端實驗；未把舊測試當作本輪新性能驗收。沒有產品核心／韌體變更，不重跑無關整庫測試。

所有結果以實際執行為準。已進行本地合成定位、座標數值、API、網頁與回放測試；尚未完成 BLE 實機精度、Gazebo 或 AWS 真實連線測試。

## TEST-001 — 專題文件與目錄檢查

- 日期：2026-11-26
- 類別：文件與檔案結構檢查
- 狀態：通過
- 範圍：確認規劃目錄與說明文件存在；Markdown 本地連結可解析；需求未把待答覆方案寫成已確認；原始檔維持原位。
- 預期：上述檢查均符合。
- 實際：以 Python 標準函式庫唯讀檢查 25 份 Markdown 文件及 16 個預期目錄；缺少目錄 0、失效本地 Markdown 連結 0。確認原始 PPTX 與構想文字檔仍存在；日期計算為 12/10、12/17、12/24。
- 語意核對：需求文件將完整網頁清單、公開即時架構與地理參考方式保留為待確認，未記為已完成。
- 執行環境：Codex 本機 bundled Python；一般沙箱呼叫等待未取得輸出後，以已授權的唯讀提升模式完成，退出碼 0。關聯 ISSUE-002。
- 證據：本次工具輸出為 `Markdown files: 25`、`Missing directories: []`、`Broken local Markdown links: []`、`Schedule: 2026-12-10 2026-12-17 2026-12-24`。
- 限制：不驗證任何應用程式功能。

## TEST-002 — Python 核心與 API

- 日期：2026-11-26；環境：Windows／Python 3.12。
- 命令：`.venv/Scripts/python.exe -m pytest -q`。
- 結果：18 passed。
- 範圍：獨立座標控制點、不同旋轉角往返、WGS84 輸入與衝突、精確兩階段合成定位、共線／Anchor 不足、真值拒收、重複／倒序拒收、去重計數與失聯、紀錄／CSV、API 權限與停止／新任務、拒絕付費方案及觀看者權限檢查。
- 初次結果：14 passed／1 failed；失敗為 cp950 測試讀取，已修正 ISSUE-003。後續因新增案例總數增加。
- 限制：外部 API 用本機測試伺服器；AWS 權限模板及 preflight 使用離線檢查，不代表已部署。

## TEST-003 — 前端資料與建置

- 命令：`npm test`、`npm run build`。
- 結果：2 個前端資料測試通過，正式靜態建置成功；套件安裝時 npm audit 顯示 0 vulnerabilities。
- 範圍：回放時序／混合任務拒收、CSV 公式防護、時間格式與 bundle 建置。
- 限制：npm audit 是安裝當下的套件資料庫結果。

## TEST-004 — 瀏覽器操作

- 本地：即時畫面、新任務、停止任務、切換回放、Local／WGS84 底圖。
- 回放第 70 秒：已盤點 2、目前可見 1，T02 保留最後有效位置與時間。
- 發現並修正 ISSUE-004；複驗底圖實際出現，瀏覽器 error／warn 紀錄為空。
- 證據：`artifacts/ui/`；桌面截圖已保存，手機版及公開部署檢查另補。
- 資料為合成示範，已在畫面標示。

## TEST-005 — 獨立真值評估（合成）

- 命令：`python scripts/evaluate-run.py web/public/demo.json tests/fixtures/truth.jsonl`。
- 真值與定位輸入分離；依 position_at 對齊，重複位置不重複計分。
- 90 影格固定種子；掃描器 RMSE 1.106 m，T01 0.802 m，T02 0.349 m；無時間無法對齊樣本。
- 證據：`artifacts/evaluation.json`，原濾波比較在 `artifacts/evaluation-baseline.json`。
- 限制：不得當成真實 BLE／Gazebo 的精度結果。

## TEST-006 — XIAO 編譯

- 命令：`python -m platformio run --project-dir firmware -e A01`。
- 狀態：GitHub Linux CI 已成功編譯 A01、A02、A03、A04、T01、T02。
- 證據：GitHub Actions workflow run `45777923193` conclusion=success。
- 本機 Windows A01 亦已編譯成功：RAM 23,636 bytes、應用程式 Flash 470,768 bytes。先前下載鏡像問題見 ISSUE-006。
- 未刷機，未測射頻廣播。

## TEST-007 — AWS 前置檢查

- 命令：`python scripts/aws-provision.py preflight`。
- 結果：按預期停止，原因為本機沒有 AWS 登入設定；未建立雲端資源。
- Free Plan 拒絕 Paid Plan 的邏輯另由 TEST-002 驗證。

## TEST-008 — RPi 部署套件

- 命令：`python scripts/package-project.py`。
- 結果：成功產生 `deliverables/04_程式與部署/ble-mobile-inventory.tar.gz`，包含建置網頁與 Python 程式，未包含裝置私鑰或實驗資料。
- 後續：已以另含 ARM64 wheelhouse 的套件成功安裝到 RPi，見 TEST-009／TEST-010。

## TEST-009 — RPi SSH 與套件傳輸

- 日期：2026-11-26；狀態：通過。
- SSH 主機金鑰驗證通過，確認 aarch64、Python 3.13.5、Debian 13，藍牙服務 active。
- SFTP 傳送套件後，遠端檔案 SHA-256 與本地相符。
- 密碼僅以隱藏輸入提示使用，未保存。

## TEST-010 — RPi 服務、數值與實體 BLE 啟動

- 日期：2026-11-26；環境：RPi 4B／aarch64／Python 3.13.5。
- 安裝：使用 ARM64 離線 wheelhouse，獨立 venv；`pip check` 回報 No broken requirements found。
- 服務：ble-inventory.service 為 enabled、active/running，以部署使用者執行。
- 藍牙：Powered=yes、Discovering=yes；API input_error 為空，source=physical、input_mode=ble。
- 網頁與 API：HTTP 200；瀏覽器驗證開始新巡查／結束巡查，任務 ID 正確更新。
- 原始資料：已產生並持續追加 observations.jsonl；每任務分開保存。
- ARM64 數值檢查：以獨立四點／已知距離求解，結果 (3.0000000000000004, 4.0)，符合預期 (3,4)。
- 證據：本地 `artifacts/deployment/rpi-verification.json`、`artifacts/ui/rpi-physical-dashboard.jpg`，不提交主機資訊或截圖到公開庫。
- 限制：尚無專題 Tag 廣播，目前 Target 數 0；場地座標與校正仍為範例。這不是兩階段 BLE 實機精度驗收，也尚未串接 AWS。

## TEST-011 — 座標設定交易與回歸

- 日期：2026-11-26；Windows／Python 3.12.14。
- 命令：`.venv/Scripts/python.exe -X utf8 -m pytest -q`、`npm test`、`npm run build`。
- 結果：27 Python 測試、2 前端資料測試通過，正式網頁建置成功。
- 新增覆蓋：WGS84 37° 旋轉往返、私密 cloud 欄位保留、NaN／範圍／共線／ID／Target 真值欄位拒絕、設定 API token／Origin、預覽不改檔／任務、磁碟失敗 507 保留原設定、正常保存／備份／新任務／舊 manifest、revision 衝突 409。
- 初次失敗：新增模組括號不配對，已修正後重跑完整測試。
- 環境限制：一般沙箱 Windows socket 回傳 10013，asyncio 建立 socketpair 時等待；停止該次測試，在允許本機 socket 的執行環境重跑，27 passed in 1.83s。此為執行環境限制，非 API 程式死鎖。
- 限制：未由此推論 BLE／Gazebo／AWS 實機整合通過。

## TEST-012 — 新版座標表單與部署嘗試

- 本機瀏覽器：127.0.0.1:8091，合成 demo；開啟座標表單、確認 Local／高度／地理參考欄位、計算預覽，再以原有示例值保存。
- 結果：預覽顯示四 Anchor 的 Local 座標與尚未實測警示；保存後顯示成功，run_id 改變、Target 計數重設；console error／warn 為空。
- 測試未將示例標成已量測；範例設定內容未變，僅保存格式變化已恢復原格式。
- 打包成功：80 檔案，未包含裝置私鑰或實驗資料。
- RPi 部署：SSH 連接逾時，尚未傳檔、未重啟，故 RPi 新版尚未部署；不能當作 RPi 新功能驗收。
- 限制：手機、跨頁衝突 UI、鍵盤完整走訪待 AG-001 獨立檢查；API 衝突／失敗已有 TEST-011。

## TEST-013 — 交付版本 CI、公開頁與進度互動

- 程式 SHA：`9225d6be262071ab8ad31d6fb1f8b76526a5b04e`。
- CI：GitHub Actions [45841081307](https://github.com/kaiy860123/ble-mobile-inventory/actions/runs/45841081307) completed／success；Linux 完成 Python／前端測試、建置與 Pages 發布。
- 公開網頁：實際載入新版合成回放，顯示「非 Gazebo／實機」，座標設定停用並提示需 RPi 本地模式。
- 文件：本地 Markdown 連結失效數 0。
- 進度：產生約 7 KB fragment，JavaScript 語法檢查通過；使用 UTF-8 的本機預覽選取 AG-002，細節正確切換至任務證據與下一步。
- 預覽環境修正：直接以無 charset 的一般 HTTP 預覽會誤判中文字元；改用 UTF-8 預覽包裝後互動正常。Codex fragment 本身維持原始 UTF-8，不加入完整網頁外殼。
- 限制：預覽驗證不等同已取得 Antigravity 的測試結果；RPi 新版／AWS／實機定位仍未完成。

## TEST-014 — 自動審查變更偵測

- 日期：2026-11-26；命令：`.venv/Scripts/python.exe -X utf8 -m pytest tests/test_collaboration_monitor.py -q`。
- 結果：5 passed in 0.06s；涵蓋新增／修改／刪除、至少 60 秒穩定、再次編輯重算、還原變更、重複去重、審查中變更不能 ack、忽略輸出與越界路徑拒絕。
- 排程：Codex heartbeat `ble-antigravity` 建立成功，status=ACTIVE、每 5 分鐘；view 回傳可檢視。
- 限制：5 個測試驗證偵測規則，不代表已完成另一工具交付審查；實際背景觸發以後續執行紀錄為準。

## TEST-015 — 官方 Antigravity CLI 與本機交接

- 官方安裝：查閱安裝腳本，使用其 SHA-512 驗證，安裝 agy 1.5.18；實際 --help 支援 print、JSON、timeout、sandbox 與 session settings。
- 最小無讀寫 probe：既有登入回傳 returncode=0、status=SUCCESS、response=BLE_BRIDGE_READY。
- 已實際辨識外部 checkout 的乾淨 AG-002 分支，fetch 至專用 ref；AG-001 已由腳本建立分支並啟動官方 CLI，未要求人工貼 prompt 或推送。
- 橋接器：最新 10 測試通過，涵蓋 ready 狀態、檔案白名單、指定儲存庫、重複派工、依賴／dirty workspace、session 權限範圍，以及驗收 receipt 不被舊 worker 狀態覆蓋。
- 限制：第一次真實工作仍需以其 handoff、diff 與獨立測試確認結果；CLI SUCCESS 不等於測試通過。帳號不支援 auto，首輪回落 default；後續採 session 範圍的測試命令與 accept-edits，保留原政策，不全面跳過權限。

## TEST-016 — AG-002 獨立審查與 null regression

- 完整交付 SHA：28d61d6dd4e82002d53e17a4119c54aba061c679；六份文件逐檔核對範圍、協定、流程與部署狀態，報告見 docs/reviews/2026-11-26-AG-002-codex.md。
- 先新增 regression 重現 null 參考 RSSI 造成的 TypeError；修正 RSSI／scanner_height_m 的可選 null fallback，engine 7 測試通過。
- 當次完整 Python 回歸 40 passed in 1.90s；後續增加 receipt 競爭案例，橋接器目標測試 10 passed。
- 重跑合成評估數值一致，Markdown 本地連結失效 0；未渲染 Mermaid，不宣稱版面驗收。

## TEST-017 — 首輪自動交付 AG-001 與 Codex 獨立驗收

- 官方 CLI 實際完成，returncode=0、provider_status=SUCCESS；橋接器驗證 HEAD／範圍與 ready handoff 後提交三檔，交付 SHA `291f0d13c43fd9d589e9925f447168f8cc5b00eb`。
- Codex 直接 import，不需人工推送；閱讀獨立 API／數值測試後，實際重跑 80 passed in 0.98s。
- 修正四項發現後，命令 `python -m pytest -q --ignore=tests/browser`：126 passed in 2.35s；npm run build 成功。
- 新 regression：純空白 transform_id／source 拒絕、aborted.txt 因磁碟滿也失敗時仍回 507；UI 編輯／錯誤清空舊預覽、原點來源改為獨立明示欄位且新值預設 example。
- Browser：交付者回報其基準版實際 108 passed（含 B1–B8）；Codex 本機未執行該 CDP 腳本，閱讀後納入 CI 並補修正後斷言，不將提供者數字列為 Codex 重跑。
- 審查與 accept：docs/reviews/2026-11-26-AG-001-codex.md；兩項 accept 後已自動派送 AG-003。
- 限制：正式 bundle、實體手機、RPi 新版與 AWS 未由此驗收；CI browser 結果另查核。

## TEST-018 — Windows headless 限制與編輯階段分工

- AG-003 前兩次受阻均被橋接器檔案／handoff 檢查擋下，未將 CLI returncode=0／SUCCESS 當成完成。
- 只讀 command 探測查明：Windows 權限匹配需要 regex；sandbox 相對 write_file 路徑報 non-absolute；修正絕對路徑後命令本身仍因終端未輸出逾時。失敗紀錄保留於私密 artifacts。
- 採更窄分工：Antigravity 編輯檔案，Codex 執行所有命令與測試；不放寬或關閉 sandbox。
- 實際檔案探測：CLI 明確 deny command(*)，只 allow 一個忽略檔的絕對路徑，回傳 0、file_verified=true、stderr 0 bytes。
- 最新橋接器目標測試：12 passed，包含絕對路徑／越界拒絕與編輯 worker 不取得命令權限。
- 已保留原分支／HEAD／成果，依 bounded resume 接續 AG-003 第三次；其結果以後續實際交付判斷，不在此先標完成。

## 新測試格式（範本）

```text
TEST-NNN — 測試名稱
日期、操作者、環境／版本：
類型：文件／單元／整合／實體／模擬／回放／展示
對應需求／ISSUE：
前置條件與設定：
步驟／命令：
輸入資料 run_id：
預期結果：
實際結果與量測單位：
狀態：通過／失敗／阻塞／未執行
證據與輸出路徑：
修正與重測 TEST：
```

## TEST-019：自動派工整合最終回歸（2026-11-26）

- 命令：`.venv/Scripts/python.exe -X utf8 -m pytest -q --ignore=tests/browser`。
- 實際結果：128 passed in 2.38s；包含 80 個 Antigravity 獨立 API 案例及 12 個 bridge 測試。
- browser 測試未在本機執行；CLI 任務 AG-003 第三次以僅檔案工具模式執行中，尚無交付，不能列為通過。

- GitHub Actions 45855333250：verify-build 與 publish 均 success；遠端 pytest、npm test、build、封裝及 Pages 部署步驟通過。此處未取得 pytest 細項輸出，不額外宣稱 browser 案例數。

## TEST-020：AG-003 Codex 獨立驗證（2026-11-26）

- 原始交付 17 passed in 0.28s；四個 Codex regression 先 4 failed／17 passed，修正後 21 passed in 0.20s。
- 完整命令：`.venv/Scripts/python.exe -X utf8 -m pytest -q --ignore=tests/browser`，149 passed in 2.31s。
- CLI 範本、合成狀態／獨立真值實跑成功；有效樣本 90/85/65，RMSE 重現 1.106/0.802/0.349 m。沒有新實機資料。
- 完整 SHA、修正與版本欄位限制見 docs/reviews/2026-11-26-AG-003-codex.md。

## TEST-021：第一塊 XIAO A01 實體刷機與 BLE 驗證（2026-11-27）

- 唯一 ESP USB 序列埠 COM147；esptool 確認 ESP32-C3 revision v0.4、4 MB Flash。主機識別及韌體 SHA256 留在本地忽略的 artifacts/first-xiao-probe.json。
- 命令：`.venv/Scripts/python.exe -X utf8 scripts/flash-device.py A01 --port COM147`。PlatformIO 6.2.0、espressif32 6.10.0、NimBLE 2.3.6；實際 SUCCESS 22.744 s，四個 Flash 段雜湊驗證通過。
- Windows Bleak 實掃 10 秒，收到六筆 A01 專題 manufacturer 廣播，payload 424901010100c50000，以產品 decode_advertisement 解出 A01、reference RSSI=-59；接收 RSSI -45 至 -43 dBm。事件數非封包遺失率／發送頻率證據；-59 為預設值，尚未校正。
- RPi 既有位址的 SSH 與 HTTP 仍未連通；未完成 RPi 收包或定位驗證。只有一個 Anchor，不能驗證完整定位精度；其餘設備待接線。

## TEST-022：第二塊 XIAO A02 刷機與 BLE 驗證（2026-11-27）

- 唯一 ESP USB 設備 COM148，序號不同於 A01；esptool ROM 模式確認 ESP32-C3 revision v0.4、4 MB Flash。硬體識別與韌體 SHA256 留於忽略檔 artifacts/a02-hardware-probe.json。
- 命令：`.venv/Scripts/python.exe -X utf8 scripts/flash-device.py A02 --port COM148`；PlatformIO 6.2.0、espressif32 6.10.0、NimBLE 2.3.6，SUCCESS 49.917 s，四個 Flash 段雜湊驗證通過。
- Windows Bleak 實掃 10 秒，收到兩筆 A02 廣播；payload 424901010200c50000，產品解碼器確認 device_id=A02、預設 reference RSSI=-59；實收 RSSI -48 至 -47 dBm。事件數不作發送頻率／遺失率證據。
- 此次未重測 RPi 連線，未完成 RPi 收包、校正或定位精度驗證；沒有修改韌體程式。

## TEST-023：第三塊 XIAO A03 刷機與 BLE 驗證（2026-11-27）

- COM149 的唯一 ESP USB 晶片與 A01／A02 序號不同，esptool 確認 ESP32-C3 revision v0.4、4 MB Flash。識別與韌體 SHA256 保存在忽略檔 artifacts/a03-hardware-probe.json。
- 命令：`.venv/Scripts/python.exe -X utf8 scripts/flash-device.py A03 --port COM149`；PlatformIO 6.2.0、espressif32 6.10.0、NimBLE 2.3.6；SUCCESS 43.914 s，四個 Flash 段雜湊通過。
- Windows BLE 實掃 10 秒收到六筆 A03 廣播，payload 424901010300c50000，產品解碼器解出 A03、預設 reference RSSI=-59；實收 RSSI -59 至 -56 dBm。事件數不作封包遺失率或頻率證據。
- 未修改韌體程式，未重測 RPi 連線；RPi 收包、現場校正與定位仍待驗證。

## TEST-024：第四塊 XIAO A04 刷機與 BLE 驗證（2026-11-27）

- COM150 為不同於 A01–A03 的新設備；ESP32-C3 revision v0.4、4 MB Flash。硬體識別與韌體 SHA256 留於忽略檔 artifacts/a04-hardware-probe.json。
- 命令：`.venv/Scripts/python.exe -X utf8 scripts/flash-device.py A04 --port COM150`；PlatformIO 6.2.0、espressif32 6.10.0、NimBLE 2.3.6；SUCCESS 42.125 s，四個 Flash 段雜湊通過。
- Windows BLE 實掃 10 秒收到八筆 A04 廣播；payload 424901010400c50000，解碼為 A04、預設 reference RSSI=-59，實收 RSSI -59 至 -52 dBm；事件數非頻率／遺失率證據。
- A01–A04 皆已各別刷機及 Windows BLE 驗證；未重測 RPi 連線，未完成四 Anchor 同時收包、場地校正或定位精度驗證。

## TEST-025：第五塊 XIAO Target T01 刷機與 BLE 驗證（2026-11-27）

- COM151 為新晶片，序號與 A01–A04 不同；ESP32-C3 revision v0.4、4 MB Flash。硬體識別及韌體 SHA256 留於忽略檔 artifacts/t01-hardware-probe.json。
- 命令：`.venv/Scripts/python.exe -X utf8 scripts/flash-device.py T01 --port COM151`；PlatformIO 6.2.0、espressif32 6.10.0、NimBLE 2.3.6；SUCCESS 52.213 s，四個 Flash 段雜湊通過。
- Windows BLE 實掃 10 秒收到四筆 T01 廣播；payload 424901020100c50000，role=2、ordinal=1，產品解碼為 T01、預設 reference RSSI=-59；實收 RSSI -64 至 -60 dBm。事件數非頻率／遺失率證據。
- 尚未校正 RSSI，未重測 RPi 連線或完成 RPi 同時收包／定位驗證。

## TEST-026：第六塊 XIAO Target T02 刷機與 BLE 驗證（2026-11-27）

- COM152 為不同於前五塊的新晶片；ESP32-C3 revision v0.4、4 MB Flash。硬體識別與韌體 SHA256 留於忽略檔 artifacts/t02-hardware-probe.json。
- 命令：`.venv/Scripts/python.exe -X utf8 scripts/flash-device.py T02 --port COM152`；PlatformIO 6.2.0、espressif32 6.10.0、NimBLE 2.3.6；SUCCESS 43.617 s，四個 Flash 段雜湊通過。
- Windows BLE 實掃 10 秒收到四筆 T02 廣播；payload 424901020200c50000，role=2、ordinal=2，產品解碼為 T02、預設 reference RSSI=-59；實收 RSSI -61 至 -58 dBm。事件數非頻率／遺失率證據。
- 六塊皆完成各別刷機與 Windows BLE 解碼；沒有修改韌體程式。RPi SSH 與 HTTP 重查皆 timeout（本地證據 artifacts/rpi-network-check.json），尚未完成 RPi 同時收包、RSSI 校正或定位精度驗證。交接見 docs/handoffs/HW-001-flashing.md。

## TEST-027：AWS Sydney 實際部署與合成通路驗證（2026-11-27）

- CLI 2.42.4 官方瀏覽器暫時登入，SDK preflight 確認 ACTIVE FREE、到期 2027-05-15、當次額度 US$119.998896；CloudShell 帳戶驗證失敗及 Tokyo 區域不支援另見 ISSUE-017。
- 執行 aws-provision.py 的 preflight／deploy／device／viewer，實際區域 ap-southeast-2；CloudFormation stack 成功，建立 IoT、Cognito 與本專題限定權限。裝置私鑰與觀看密碼僅留 config/private，未寄信。
- 真實網路測試使用產品前端 web/cloud.js CloudSession，Cognito 登入及身分憑證 → MQTT WSS 訂閱；產品 CloudPublisher 使用裝置 TLS 發出 simulation 合成快照，觀看端收到 schema 1.0、六設備、獨立 aws-synthetic-smoke run_id。觀看者再嘗試發布同一 topic 後被 broker 斷線，符合唯讀規則。原始證據 artifacts/aws-cloud-smoke.json 忽略不公開。
- npm test：3 passed；npm run build：成功；完整非 browser Python：149 passed in 3.83s。沒有新 BLE／RPi 資料，不當作精度或延遲量測。本地沒有執行自製 CDP browser 腳本。

- 發布版本 ca01517e50afcadc7d76803e88d3a246cc9bb7ec；GitHub Actions 45974522232 的 verify-build／publish 均 success。CUA 查核公開 Pages：登入即時資料可開啟帳密表單；AWS 即時選項也要求登入，取消回到明確標示的合成回放；巡查與座標控制 disabled。沒有透過 CUA 輸入觀看者密碼，實際 Cognito／WSS 驗證使用上述產品 CloudSession 網路測試。

## TEST-028：Gazebo 組員交接簡報與範例驗收（2026-11-27）

- Antigravity 官方 CLI 交付 f7430b2e4c2fcf6e6e0a0c0f15f633b0aa2d067d；Codex 修訂操作前提及版面。
- Python 3.12.10：`artifacts/verify-ag004.py` 通過 22 頁結構／來源／JSON 範例／數值例、本地 API accepted／拒絕／停止／新巡查／空批與既有合成 fixture 的 evaluate／summary CLI。初次沙箱 HTTP 未完成已停止，正常工具審核後相同命令 1.21s 通過。
- `python -m pytest -q tests/test_antigravity_bridge.py`：12 passed in 0.08s。
- 合成評估 skipped_unmatched=0；90／85／65 個有效位置，RMSE 1.106／0.802／0.349 m，與既有基準一致；非新增 Gazebo 或 BLE 性能證據。
- 可編輯雲端簡報 22 頁逐頁原尺寸渲染檢查，修訂 4／9／15 頁再次檢查；6 個原生表格與 2 頁原生流程圖。PowerPoint 匯出儲存成功；桌面 PowerPoint 相容性未測。
- 詳細範圍與發現：docs/reviews/2026-11-27-AG-004.md。未進行 RPi、實體通電或新 AWS 部署。

## TEST-029：白話交接與實機測試準備（2026-11-28）

- Codex 直接重寫同一雲端簡報為 20 頁：12 頁白話分工與實作，8 頁技術附錄；原工程稿與 Antigravity 交付 SHA 保留。20 頁逐頁原尺寸渲染，修訂第 7 頁後再看；加入 MAE／RMSE 手算例，屬數學示例。
- 舊 RPi 位址唯讀 TCP 檢查：22／8080 均 TimeoutError，耗時 8.04s；證據 artifacts/rpi-preflight-20261128.json。沒有 SSH 登入、部署或硬體測試通過的證據。
- 新增 scripts/check-physical-readiness.py，僅輪詢本地 API，要求 physical／ble、active 且無 input_error，同一次 run_id，僅接受檢查開始後的 last_seen；不控制巡查，不推估遺失率或精度。
- Python 3.12.10；新增 6 案例檢查新觀測、舊快照、合成來源、錯模式、停止與輸入錯誤。`python -m pytest -q tests/test_hardware_readiness.py`：6 passed；最終 `python -m pytest -q --ignore=tests/browser`：155 passed in 3.51s。--help 可正常執行。
- 現場測試單與空白量測表已備妥；座標、校正、六設備同收、定位及 AWS physical 通路均待實測。未用單元測試替代硬體證據。
- 進度產生器僅支援四種狀態，首次以 ready_for_review 填入時 assertion 阻止輸出；改以 in_progress 並在範圍明示待閱讀回饋後重新產生成功，未擴充看板狀態。

## TEST-030：RPi 六設備真實 BLE 收包（2026-11-28）

- 新位址 SSH／HTTP 可達，原 Ed25519 key 相符；aarch64、Python 3.13.5、service running、藍牙 powered/discovering。
- 新巡查 20261127T172127Z_physical_2dd5d3，舊歷史保留。readiness --duration 60：59 次取樣，A01–A04／T01／T02 均有本輪新觀測，passed=true、missing=[]。
- 結束保存 67 幀回放、66 批 raw、manifest、states；Target 已盤點／可見各 2。觀測數／RSSI 見 HW-002，聚合觀測數不作封包頻率或遺失率證據。
- 座標 example、尚無校正或獨立真值，未評精度；T02 斷電仍待使用者實體操作確認。

## TEST-031：RPi 新版與座標介面（2026-11-28）

- 先下載本輪 raw／manifest／states 及設定，RPi 另備份程式、config、service，再部署 8aab2aa 與新建置 web/dist。上傳 SHA256 相符、site.local.json 位元組不變、服務重啟 active。
- 使用現有 CPython 3.13 aarch64 離線套件；本輪無核心修改，沿用先前 155 非 browser／CI 通過版本。
- 新任務 20261127T172421Z_physical_b7bbeb，重啟後 15 秒、15 次取樣仍全六 ID；physical／ble 正確。
- 設定 GET／preview 200，revision 不變。CUA 真實開啟 RPi 網頁：六設備接收、Target 2、定位資料不足；座標欄位與預覽可用，示例警示正確，取消返回未保存。
- 不包含量測、實測座標保存、精度或 AWS physical；cloud.enabled=false，未傳裝置憑證。

## TEST-032：實測高度保存與未校正靜態基準（2026-11-28）

- 讀取使用者已保存的 measured Anchor／Target 高度，將 RPi 1.20 m 改為本輪回報的 0.90 m；preview／save 成功，除 scanner_height_m 外設定不變，新 run_id 20261127T174653Z_physical_bd3ffe。RPi／Target XY 僅另存評估參考。
- 使用者確認位置不變且全通電後，再採約 45 秒，44 快照。排除確認時間窗外舊位置，evaluate-run.py 對分離的固定真值、position_at 去重，三設備各 43 有效位置，skipped_unmatched=0。
- RPi／T01／T02 的 MAE=1.332／1.196／1.887 m、RMSE=1.522／1.196／1.890 m；完整 P50／P95、真值來源與單點限制見 HW-003。尚未校正，未代表移動巡查精度。
- 初始彙整錯用實際取得快照數為預定分母，已保留初稿並移除分母、重新產生正式 summary，成功率為未提供；來源與誤差結果不變。修正的是本地採樣 helper，未改共用彙整器。

## TEST-033：第二已知位置校正採樣（2026-11-28）

- 使用者指定第二點 (1.5,0)、高度 0.9 m，採獨立巡查 35 秒，六設備均收到，每 ID 30–32 筆去重 RSSI 觀測；保存 samples／CSV／replay／manifest，結束此校正巡查，舊資料保留。
- 合併第一與第二點，依實際已知三維距離檢查跨度，六 ID 皆未達 log10 距離跨度 0.3；不強行擬合或套用參數。第三點待使用者到位。

## TEST-034：第三點採樣與校正參數拒絕（2026-11-28）

- 使用者指定第三點 (2.3,3.7)、高度 0.78 m。以設定交易只將 RPi 高度 0.90 改 0.78，其他配置不變，再用獨立巡查採 35 秒，六 ID 各 31–33 個去重 RSSI 觀測；完整資料保存。
- 合併三點，四 Anchor 距離跨度通過，T01=1.680／T02=1.970 仍不足；A01 診斷擬合 n=−0.155，不在 0.5–6 合理範圍。
- 實際執行既有 calibrate-rssi.py，以 A01 fitted path-loss exponent implausible 退出，未產生 candidate-three-points.json，未套用任何校正參數。此為預期資料品質保護，非將失敗當通過。
- 依實測不一致新增靠近 A01 的第四點採樣計畫；待使用者到位。T02 斷電測試與校正後保留點／移動驗證尚未執行。

## TEST-035：第四點模型與保留點同原始資料比較（2026-11-28）

- 第四點 (0.5,0)、高度 0.80 m，35 秒採樣：六 ID 各 19–33 筆。四點合併後各設備 125–139 筆，距離跨度及 n 範圍皆通過，候選模型產生成功。
- 原子備份／保存只更新每設備 P1m／n，normalize_config 通過，座標與 cloud 不變，服務重啟 active。後續保留點僅將已知高度改 0.60 m；模型固定，訓練 SHA256 不變。
- 保留點 (1.7,1.3,0.6)，新巡查 20261127T180754Z_physical_a69c49，45 快照；下載原始 observations，使用相同 45 批資料冷啟動重播原模型／候選。共同有效 RPi／T01／T02 位置數 45／29／25，RMSE 原模型 2.467／4.646／3.174 m、候選 2.745／0.893／3.027 m。
- 各模型有效樣本不同，全表與限制見 HW-003；原始資料未刪選以改善數字，保留點未加入訓練。結果混合，不宣稱整體校正改善或真實移動巡查通過。

## TEST-036：移動巡查錄製中斷（2026-11-28，未通過／待重測）

- 新開移動巡查 20261127T181107Z_physical_4a1206 後，使用者要求稍等並重新上電。HTTP timeout，錄製程序已退出；部分逐筆快照已落盤，另寫 interruption／manifest 明示 route_completed=false。
- 未取得路徑完成確認，不產生正式移動精度、RPi 路徑真值、T02 斷電或網路復原通過結論。停止後未再發硬體請求，等待使用者已上電／新 IP。

## TEST-037：完整移動比較、候選拒絕與回退（2026-11-28）

- 使用者重新上電後六 ID／候選持久保存及時鐘已查核，再開新巡查；使用者明確確認路徑完成。取得 172 快照、176 原始觀測批，run_id=20261127T181538Z_physical_b3a149。
- 執行本地 capture-motion-resilient.py、retrieve-and-compare-motion-02.py，以同原始資料冷啟動比較原模型／候選，XY 只進評估。共同有效 T01 19 筆 RMSE 3.656→1.874 m、T02 129 筆 2.683→2.473 m；但各自有效 T01 156→19、T02 156→132，不能只報較低條件誤差。
- 結論：候選不接受。rollback-rssi-model.py 以設定雜湊檢查、normalize_config、備份及原子保存，只還原 RSSI 覆寫參數；保留實測座標、最新 0.60 m 高度、cloud=false 及歷史。服務 active，六設備 API distance_m 與原參數逐項吻合。
- Python 3.12.10／NumPy 2.5.5 離線，RPi Python 3.13.5／NumPy 2.5.5。證據 measurements-20261128/motion-02 的 manifest、paired-comparison、quality-reasons 與 rollback。沒有移動 RPi 軌跡真值，不報該誤差；正式成功率、延遲未量測。

## TEST-038：T02 斷電／復電去重（2026-11-28，功能通過）

- 使用者明確確認 T02 切電及接回。watch-t02-off.py／watch-t02-on.py 讀取同一 physical 巡查 20261127T182101Z_physical_a26b2b，分別保存 56／26 快照。
- 斷電：T02 stale、不可見，其他五設備可見；可見 Target 2→1、已盤點保持 2，最後模型有效位置與時間保留。復電：收到更新 last_seen，六設備可見，Target 可見回 2、已盤點仍 2，連續三次檢查通過。
- artifacts/hardware/t02-off-01 與 t02-on-01 保存狀態與明確操作者事件。不是位置準確性、精確切電延遲或額外獨立路徑的證據。

## TEST-039：Anchor 不足與恢復（2026-11-28，功能通過）

- 使用者只斷開 A03、A04，watch-anchor-insufficient.py 在同一巡查保存 12 快照；只剩 A01／A02 新鮮，掃描器與兩 Target 均不足，position_at 連續不再更新。
- 兩 Target 持續可見，已盤點與可見數均為 2。沒有將舊位置當新有效位置；未放寬門檻。證據 artifacts/hardware/anchor-insufficient-01/result.json。
- 使用者確認 A03、A04 已上電，watch-anchor-recovery.py 保存 89 快照，末三次六 ID 新鮮、可見，盤點與可見 Target 仍 2。掃描器恢復 valid、新 position_at；末快照 T01 valid、T02 因 RSSI 殘差過大仍 insufficient，不宣稱全部 Target 有效定位恢復。證據 anchor-recovery-01/result.json；全程同一 run_id，服務保持 active。

## TEST-040：六 Anchor 協作派工與韌體準備（2026-11-28）

- 擴充 bridge 的 dispatch／delivery／import／accept 支援 AG-005；加入新任務交付偵測與依賴保護測試。`.venv/Scripts/python.exe -X utf8 -m pytest -q tests/test_antigravity_bridge.py`：13 passed；完整 `-m pytest -q --ignore=tests/browser`：156 passed，2.48 s。
- worker 原 AG-004 分支已 accepted 且 clean，保留舊分支後接到已審 e353b35，再 `scripts/antigravity-bridge.py run AG-005`。status 確認 branch=antigravity/AG-005-anchor-comparison、job=running；限制為指定四檔編輯，命令 deny 不變，這只證明已派工，不代表交付驗收。
- `.venv/Scripts/python.exe -X utf8 -m platformio run --project-dir firmware -e A05 -e A06`：兩環境成功，A05 50.881 s、A06 42.289 s；PlatformIO 6.2.0、espressif32 6.10.0、NimBLE 2.3.6。A06 RAM 23,636 bytes、Flash 470,770 bytes。
- `scripts/flash-device.py --help` 正確列出 A06；CI 編譯名單加入 A05／A06。尚未新增實體刷機、八設備接收或六 Anchor 精度證據；目前 RPi 設定及服務未改。

## TEST-041：AG-005 比較工具交付與整合驗收（2026-11-28）

- Antigravity官方CLI交付6cbd3d4ccb3eb5f9919bed41a22e5cd3725c18c2，四檔範圍及ready handoff吻合，原提交已匯入專用ref保留。先讀全部程式、測試與說明後執行：原交付比較測試10 passed。
- Codex新增硬連結輸出別名回歸：初次一般沙箱在建立link時WinError5，未重現產品問題；在本地允許硬連結的測試環境再次執行，確實因DID NOT RAISE ValueError失敗。加入samefile保護後比較測試11 passed（0.38 s），完整非browser167 passed（2.44 s）。原始資料未用來做覆寫測試，僅pytest臨時資料。
- 修正文件的A05／A06候選ID對應與無地理參考的方向用語，以及「共同有效樣本消除選擇偏差」過度宣稱；補廣播競爭效應及逐批新鮮度限制。參數、定位核心與實測設定未變更。
- 使用既有motion-02的176批physical四Anchor原始資料與獨立六Anchor測試設定，工具明確以缺A05/A06拒絕，沒有產生六Anchor實機結果。另產生12批獨立合成比較，標simulation、formal_success_rate=null，原始輸入雜湊與真值隔離可查；本地證據artifacts/ag005-validation/。
- CLI --help、git diff --check通過。另以25批無噪聲合成smoke驗證八設備與A05/A06封包解碼，本地證據artifacts/six-anchor-smoke.json；非physical或Gazebo結果。
- 準備提交fcd2d62的GitHub CI 46053421624（測試／網頁發布）與46053421571（八種XIAO韌體）均success。AG-005整合後發布結果另以最終提交CI查核，不將前一提交CI冒充新提交。

## TEST-042：A05 刷機及實際廣播（2026-11-28，通過）

- 使用者明確接上A05；核對唯一USB序列埠、晶片序號與既有六塊不同。PlatformIO工具包esptool4.5.1以no-stub flash_id辨識ESP32-C3 revision v0.4、4MB Flash。
- 執行 `scripts/flash-device.py A05 --port <已核對埠>`，PlatformIO6.2.0／espressif32 6.10.0／NimBLE2.3.6；SUCCESS 6.512s，四個Flash區段雜湊均通過。
- Windows Bleak掃描10s，4筆匹配A05，實收RSSI −50至−46dBm，payload=424901010500c50000，產品解碼為A05／Anchor ordinal5／referenceRSSI−59。
- 本地完整證據artifacts/a05-chip-probe-platformio.json、a05-flash.log、a05-flash-result.json、a05-hardware-probe.json；序號及BLE位址不公開。韌體SHA256 b68f294570e9c8e05854a82f3807ef7944dc490a5df901591c354acca75260c1。

## TEST-043：A06 刷機及實際廣播（2026-11-28，通過）

- 使用者接回最後備品後再核對唯一USB序列埠、新晶片序號與前七塊不同；ESP32-C3 revision v0.4、4MB Flash，固定工具鏈同TEST-042。
- `scripts/flash-device.py A06 --port <已核對埠>`：SUCCESS 6.819s，四段Flash雜湊通過。Windows掃描10s收到6筆A06，RSSI −49至−45dBm，payload=424901010600c50000，產品正確解碼Anchor ordinal6。
- 證據artifacts/a06-*；韌體SHA256 989e06029a2f40d13193e30a7416f1a036e78b942914e0739dbf74826fcaeb3b。事件數不等同空中封包頻率／遺失率。
- 八塊各別刷機／廣播完成，不代表RPi八設備同收或六Anchor精度通過。一次唯讀RPi檢查22／8080／API逾時，未登入／修改。使用者之後決定全部重排位置、下次測試，本輪停止硬體操作；未保存建議座標或新增名單。

## TEST-044：品質候選與 AG-006 階段性檢查（2026-11-28，未完成驗收）

- AG-006 交付 85f49fbdd06389c7842db1548ab3b05d9e21d841，三檔範圍與獨立測試已讀取整合，尚未 accept。工具為 Python 3.12.10／NumPy 2.5.5。
- bridge 支援 AG-006 後測試 14 passed；較早完整非 browser 回歸 168 passed（2.43 s）。獨立品質測試初次 3 failed／38 passed，修正權重隔離、共識判定及 2D 輸入檢查後 41 passed；加入評估工具測試後最近相關執行 49 passed（1.40 s）。這些均早於最後工作樹修改。
- 舊實機兩趟原始資料各 14 配置重播完成，development-02；合成 33 資料集各 14 配置共 462 次完成，synthetic-01。原始資料唯讀、真值另存，舊資料標 development_replay。這些輸出早於最後評估工具修改，不作最終版本驗收。
- 最後新增來源快照／邊際比較／輸入保護與前瞻凍結端到端測試後，pytest 命令在自動核准審查階段因服務額度已滿而未執行；沒有繞過審查。最後程式、完整回歸、來源快照版重播與 AG-006 最終驗收待完成。詳見 docs/testing/quality-study-checkpoint.md；沒有 RPi 部署或新的實機精度通過結論。

## TEST-045：GNSS／BLE 組員討論文件（2026-12-03）

- 新建 Spaces 23 頁，page_f100cd37f18081918de7794474d7a2b1；移除模擬的 Anchor 反算掃描器階段，以 GNSS 觀測估算固定 Target。現有實驗核心與 RPi 設定未改。
- 逐頁渲染並檢查 23 頁，架構原生物件可編輯；核對 RSSI／斜距／高度公式與純數學例（10m 斜距、6m 高度差、8m 水平、sigma_d約2.30m），真值／觀測分離、GNSS 共同誤差與未實作介面皆明記。
- 直接 PDF 匯出因缺少可嵌入字型失敗，保留同一最終渲染製作固定版面 PDF；可編輯版仍在 Spaces。PDF 23 頁，逐頁嵌入圖像與最終渲染像素核對，另以 PDFium 重開渲染代表公式頁。證據 artifacts/gnss-discussion-20261203；這是文件檢查，不是新模擬或演算法驗收。

## TEST-046：組員簡報圖解版（2026-12-03）

- 使用者要求以圖為主，同一 Spaces 簡報保留 23 頁，改成原生可編輯架構、流程、幾何、航線、誤差、濾波曲線、消融矩陣及分工圖；完整原稿與來源保留講者備註。必要定位公式仍可於 PDF 閱讀。
- 逐頁以 1280×720 最終渲染檢查，修正圖線碰標籤、分支交叉、封閉航線重複點名及矩陣標題對齊。合成 RSSI 曲線明標示例，Huber 為公式圖，不聲稱新實測結果。
- 新 PDF `output/pdf/gnss-ble-simulation-visual.pdf` 23 頁，由相同最終渲染產生；逐頁重開核對嵌入像素與來源一致，PDFium 代表頁重繪供目視。證據 `artifacts/gnss-visual-20261203/manifest.json`。圖解版驗收不改變 TEST-044 最後回歸未執行的狀態，不代表新 GNSS 接口已實作。

## TEST-047：deliverables 本地 PPTX 交付（2026-12-03）

- 使用者明確要求本地 PPT。由現有 Spaces state 16 的原生資料匯出，產出 `deliverables/02_簡報與交接/GNSS_BLE_模擬討論_圖解版_20261203/`，含 PPTX、PDF 與閱讀說明。
- bundled Artifact Tool 2.8.194／Node 24.22.3，finalizePresentation 套件、頁數／尺寸、字型、版面及第一方重新匯入通過，最終 0 findings／0 warnings。初版發現第 20 頁空白文字框超界 10px，已修正原簡報文字框寬度並重新匯出；內容位置未變。
- Windows 沙箱首次在原子發布硬連結 EPERM，中止；經正常升級審核重跑成功。兩次命令引號失敗未執行匯出；另一次收據同名 EEXIST 保留舊紀錄，使用新版本及新收據完成驗證。沒有繞過審查或修改技能檔。
- 最終 PPTX 138866 bytes、23 頁、23 份備註、557 個原生圖形，SHA-256 a7dbed1df56ad1c433e916c24466ba1377ebd1c60db2e3d441c81aad8643fdef。驗證後改為正式檔名，雜湊不變；前次嘗試保留在 artifacts。原生 PowerPoint 應用程式未開啟，不能將重新匯入等同原生應用程式驗證。

## TEST-048：既有模擬實際導入工具與操作版（2026-12-03）

- 使用者回報組員兩個模型完成且資料僅在模擬程式內。新增獨立 recorder、ENU／同時鐘 CSV 配對、固定高度三維斜距 XY 求解、baseline／Huber／品質權重與獨立評分；未改舊 schema、InventoryEngine、RPi 或雲端。
- 初次命令指定不存在的 tests/test_positioning.py，pytest 未執行；核對實際檔案後重跑新模組與既有 engine：14 passed。補負不確定度保護與最後修改後，`.venv/Scripts/python.exe -X utf8 -m pytest -q tests/test_gnss_target.py tests/test_engine.py`：15 passed（0.35 s）。範圍為新增8案與既有engine7案，非全庫回歸；不改寫 TEST-044 未執行部分。
- 數學接線完整 CLI：generate-gnss-integration-demo、gnss_target、evaluate-gnss-results 均exit0。原始兩 Target、8個不同位置／高度，獨立真值不進solver，T01／T02各3個有效位置，RMSE約3.64e−15／6.63e−15m；是無噪聲公式測試，不是實測／Gazebo精度。
- 實際可攜包再次以 localize.py 及獨立評估執行成功，來源synthetic／ideal_reference、真值隔離，輸出與首次雜湊一致。已跑結果存integration/examples，不占用指南命令的新輸出目錄。
- 同一 Spaces 重寫18頁實際操作版（state22），包含回呼貼入點、欄位、函式／公式、完整可執行命令、錯誤處理與舊API邊界。逐頁渲染目視；PPTX套件、尺寸、字型及重新匯入驗證0 findings／0 warnings，SHA256 aad99ec89cbbc5de60cf39ede39270b4fb7a9ef46eba435b1b76747db300eacb。原生PowerPoint未開啟。
- PDF18頁逐頁嵌入像素與最終渲染一致，PDFium重開命令頁目視。交付 `deliverables/02_簡報與交接/GNSS_BLE_模擬導入操作版_20261203/`，證據 `artifacts/gnss-integration-guide/`。尚未收到組員實際程式／資料，不宣稱實際Gazebo接入或正式GNSS服務已完成。

## TEST-049：歷史實機回放封裝（2026-12-03）

- 使用者詢問上次數據如何回放。唯讀核對2026-11-28歷史狀態：移動172影格、靜態44／45、T02斷電56／復電26、Anchor不足12／恢復89，另兩份同176批BLE的歷史模型重算輸出。
- `artifacts/prepare-hardware-replays.py` 僅封裝既有快照為 `ble-inventory-replay`；保留來源physical、原run_id、時間、位置／品質／盤點與當時場地，去除cloud與非回放診斷。輸入前後bytes一致，原始檔不變；每檔不混run，不用新演算法重算。
- bundled Node 執行 `artifacts/check-hardware-replays.mjs`，實際匯入既有web/state.js的validateReplay：9檔全部通過，最大約8.92MB，均低於50MB／20000影格。證據 artifacts/hardware-replay-validation.json；輸入及輸出SHA256記交付清單。
- 交付 `deliverables/03_實驗資料/實機實驗回放_20261128/` 與操作說明。當時172快照與176批BLE不可混為同分母；候選重算標明已拒絕／回退。未做本輪瀏覽器播放，網頁抓取工具無法讀取既有Pages網址，不因此宣稱網站故障。

## TEST-050：組員四頁摘要來源核對（2026-12-03）

- 使用bundled pypdf擷取四頁全文、PDFium逐頁渲染目視，完整閱讀第1–4頁文字與圖。來源SHA256 95eea9d3c8cc794a68cbe953329fc09b7bde90beb7a584894c7faac2aaa583a1；未修改PDF。證據 artifacts/member-summary-review-20261203。
- 確認移動牛隻／格點貝氏濾波與固定Target最小平方假設不同；只描述摘要明記內容，不聲稱已取得T、L、RSSI／天線的實際公式。另區分離線10任務×6Tag、Gazebo單次1/6及無人機約0.4m誤差，不能混為同一結果。
- 來源資料夾目前只有此PDF，未找到完整版或PDF提及的成果整理資料夾。審查備忘、指南適用性提醒與需求／進度已同步；程式、API、RPi及雲端未變。沒有重現組員26項測試，不是模擬整合驗收。

## TEST-051：RPi SSH 全範圍 BLE 掃描（2026-12-03）

- 使用者指定目前附近設備盤點；Codex 執行，台北時間16:12:54–16:13:54，實際60.13秒。主機金鑰嚴格驗證、密碼僅記憶體／隱藏提示，不保存。
- 命令：`.venv/Scripts/python.exe artifacts/scan-rpi-ble-20261203.py`；透過Paramiko 4.0.0 SSH執行既有RPi venv Python 3.13.5／Bleak 3.1.0，`BleakScanner(detection_callback=..., scanning_mode='active')`，未設定名稱／服務篩選，未配對或重啟既有服務。
- 預期取得本輪新廣播及RSSI；實際exit0、stderr空，178不同位址，6筆有名稱、172筆未提供名稱，共11743次偵測回呼。RSSI最新／平均／範圍、回呼數、TX power、manufacturer IDs與service UUIDs存本地JSON；CSV178列含名稱／位址與RSSI，各位址唯一及RSSI範圍核對通過。
- 證據：`artifacts/hardware/ble-scan-20261203.json`、同名CSV；JSON SHA256 `f4afcd38f4a17d6d785a2abf40cf91afd5fb388ab19ab7df5754e0e1d3bcf99f`。完整主機／周邊位址留忽略區。初始舊IP逾時、既有金鑰登入不可用；依ARP找到可信任舊位址，使用者提供密碼後成功，見ISSUE-032。
- 限制：不同位址不等於實體設備數；未宣告名稱不猜名稱，回呼不等於空中封包／遺失率。僅掃描BLE，未測Classic Bluetooth，未驗收定位、八設備同收、服務健康或雲端。

## TEST-052：固定設備前提的 BLE 波動分析（2026-12-03）

- 使用者前提：所有設備位置不動；未獨立追蹤設備或環境。Codex SSH嚴格主機金鑰驗證，台北16:20:33–16:23:33主動掃描180.127秒，Python3.13.5／Bleak3.1.0。36513偵測回呼、221不同位址（6筆具名、其中Apple Pencil兩位址不合併）；原始含相對monotonic時間／RSSI／廣播TX power，不配對、不改服務或設定。
- 命令：`.venv/Scripts/python.exe artifacts/capture-ble-noise-20261203.py`；`.venv/Scripts/python.exe -X utf8 artifacts/analyze-ble-noise-20261203.py`，兩者exit0。分析NumPy2.5.5，圖Matplotlib3.11.2，繪圖套件僅安裝在忽略區artifacts/analysis-libs，不改專案依賴。
- 事先定義分析資格：至少100回呼、跨度120秒、36個5秒窗至少24窗有值，82位址合格。樣本std中位數7.53dB，P95−P05中位數24.2dB；獨立statistics.stdev逐一核對82序列皆相符。每位址5秒中位數配對至少24窗，3308對Pearson r中位數0.007，14對≥0.6；共同殘差中位數範圍−0.50到+0.62dB，僅為探索性描述，無因果推論／多重檢定。
- 證據：artifacts/hardware/ble-noise-20261203/內raw.json、analysis.json、per-device.csv、correlation-pairs.csv、common-5s.csv、report.md、noise-summary.png（已目視）；raw SHA256 `36b8d9bd6bfecf840f1e391211fc4233337ff0b08d2700ab3fa216bbae1e81f8`。所有周邊位址／主機資訊留忽略區。
- 掃描後BlueZ powered/discovering=yes、服務is-active=active。iw未安裝，Wi-Fi頻段未取得；沒有安裝RPi工具或更改網路。未見5秒尺度的廣泛同步衰落，不排除快速／單頻道干擾。回呼可能重複／含快取RSSI，非獨立封包；無噪聲底／CRC／送出總數，不計SNR、遺失率或指認干擾源。
- 既有median3+EMA(.65)離線示例std中位數4.255dB，只證明平滑，不當作定位精度改善。未知距離／功率／廣播間隔，未驗測距、定位、雲端；不合格短序列保留CSV但不納入持續波動結論。無產品程式修改，不重跑全庫測試。

## TEST-053：RSSI 因果濾波候選與新資料驗證（2026-12-03）

- Codex依使用者指示比較32組設定（raw／現行兩基準及30候選）、每組8個明標synthetic動態情境。先寫docs/testing/rssi-denoising.md，主比較模擬現有每秒last-RSSI；開發集前120秒66位址、後60秒僅7位址符合至少60有值窗，後段只作診斷，不假稱新保留集。
- 命令：`.venv/Scripts/python.exe -X utf8 scripts/benchmark-rssi-filters.py select --raw artifacts/hardware/ble-noise-20261203/raw.json --out artifacts/hardware/rssi-denoising-20261203/development`；台北16:30:25凍結median9及來源／協議hash，16:31:03另收180.139秒（37767回呼、228位址）。SSH密碼僅記憶體，原服務／設定未改。
- `... benchmark-rssi-filters.py validate --raw artifacts/hardware/rssi-denoising-20261203/holdout-raw.json --freeze artifacts/hardware/rssi-denoising-20261203/development/freeze.json --out artifacts/hardware/rssi-denoising-20261203/validation`，檢查開始晚於凍結及程式／協議未改，exit0。66合格位址std中位數raw6.968、current4.133、median9為3.012dB；候選比現行低27.13%，逐位址66/66均降低，預定靜止候選門檻通過。
- synthetic無噪±12dB階躍：現行安定2秒、候選4秒；候選帶噪3／6秒。最平滑Hampel+Kalman低std卻延遲26秒被排除。median9非通用最優，不等同移動／公尺精度改善。
- Python3.12.10／NumPy2.5.5本地分析，RPi Python3.13.5／Bleak3.1.0收集；Matplotlib3.11.2畫圖、目視四面板無缺圖或裁切。新增候選類別不接入engine。`.venv/Scripts/python.exe -X utf8 -m pytest -q tests/test_rssi_denoising.py tests/test_engine.py`：52passed（0.44秒），含手算EMA／Kalman、現行一致性、離群／持續變化恢復、gap、非法時間及完成窗無未來／缺測補值。
- 初次沙箱完整非browser執行出現2個F、之後長時間無進度；未取得完整失敗細節，不推斷確切根因。核對僅本次pytest PID後停止，正常升級`.venv/Scripts/python.exe -X utf8 -m pytest -q --ignore=tests/browser -o faulthandler_timeout=30`：271passed（4.54秒）；無修改既有測試以求通過，見ISSUE-033。
- 證據artifacts/hardware/rssi-denoising-20261203：development/freeze.json、results.json／comparison.csv、holdout-raw.json、validation/results.json／per-device.csv、filter-comparison.png。原始hash及凍結hash見報告，資料唯讀；不公開附近設備清單。
- 尚未執行：browser／前端build／韌體（無此範圍變更），新場地、受控功率、實機動態真值、定位／Gazebo／雲端。僅同日同地後續靜止段，不能稱跨場地驗收。結果與接入邊界見docs/report/rssi-denoising-experiment.md與交接CDX-RSSI-DENOISING.md。

## TEST-054：多階段 RSSI 濾波與三延遲候選（2026-12-03）

- 使用者要求以多種濾波進一步降低RSSI波動。先固定docs/testing/rssi-cascade.md，新增獨立rssi_cascade類別與benchmark-rssi-cascades.py，不改前輪凍結來源或服務。42組設定含raw／current／median9及39組串接，兩段舊180秒資料均視為development_replay、按run等權；每組沿用8情境synthetic。
- select命令：`.venv/Scripts/python.exe -X utf8 scripts/benchmark-rssi-cascades.py select --raw artifacts/hardware/ble-noise-20261203/raw.json --raw artifacts/hardware/rssi-denoising-20261203/holdout-raw.json --out artifacts/hardware/rssi-cascade-20261203/development`，exit0；凍結時間2026-12-03T08:56:09.426999+00:00。
- 之後新掃描開始2026-12-03T08:56:49.932177+00:00、180.151秒、36823回呼／213位址。validate核對錄製晚於freeze與所有程式／協議hash未變，只跑三基準與三候選，沒有看新結果後重選。
- fast=m5_ema0.65：std中位數4.520dB、相對median9下降-22.55%、synthetic無噪階躍3秒；新靜止候選門檻False、額外10%改善門檻False
- balanced=m9_ema0.65：std中位數3.462dB、相對median9下降6.13%、synthetic無噪階躍5秒；新靜止候選門檻True、額外10%改善門檻False
- stationary=m9_ema0.25：std中位數2.742dB、相對median9下降25.66%、synthetic無噪階躍10秒；新靜止候選門檻True、額外10%改善門檻True
- 原始新資料SHA256 `78848f16b75b3342ec3555ac20ca57d33709d390680ab3a7d744776a404b99c8`；freeze SHA256 `d0bcab4df9efd4f351f1b6272fc6b0efdc7bbaed2075a548ae4a50f82f682b92`。數值是每位址RSSI std再取中位數，合成延遲不是實機移動保證；無真值不報位置改善。逐位址改善數、偏移、P90與Hampel消融見完整JSON／CSV。
- 相關三檔測試101passed（0.34秒）；正常升級`.venv/Scripts/python.exe -X utf8 -m pytest -q --ignore=tests/browser -o faulthandler_timeout=30`：320passed（4.38秒）。Python3.12.10／NumPy2.5.5分析，RPi Python3.13.5／Bleak3.1.0收集，Matplotlib3.11.2繪圖並目視四面板。前輪frozen來源額外hash核對相同。
- 證據artifacts/hardware/rssi-cascade-20261203內development/freeze.json、results.json、comparison.csv／hampel-ablation.csv，holdout-raw.json，validation/results.json／comparison.csv，report.md、cascade-comparison.png；主機與附近位址只留忽略區。手續未改設定／部署／配對；完整報告docs/report/rssi-cascade-experiment.md。
- 未跑browser／前端build／韌體（無該範圍變更），未做受控發射／新場地／真實動態定位或雲端驗收。多階段不必然更好，Hampel／Kalman在本次資料及門檻未勝出，不推論普遍無效。

## TEST-055：靜止 RSSI 基準封存（2026-12-03）

- 使用者要求保存以供後續移動比對；執行`.venv/Scripts/python.exe -X utf8 artifacts/archive-rssi-baseline.py`，exit0。Python3.12.10／NumPy2.5.5，僅封裝明確三個證據目錄及白名單來源，不拷貝憑證／私鑰／登入資料。
- 基準static-rssi-20261203-v1，本地deliverables/03_實驗資料/靜止RSSI比較基準_20261203/及ZIP；3段各約180秒、111103回呼，全量raw CSV；固定六pipeline的187278筆秒窗輸出、18列總表、參數／來源／協議／報告／圖與未執行的future-motion範本。另保存原60秒盤點摘要，不冒充時間序列。
- 檢查41個複製來源前後bytes/hash相同；49個payload的SHA256、ZIP CRC及全部zip讀回hash通過，CSV逐列重開計數通過；static_03六方法重算std與TEST-054記錄各自相符（誤差<1e-12）。沒有重新調參／修改舊凍結。
- ZIP SHA256 `b6bb1037b14168b3ed29ab84e5826fff2ab73a021fe1c794d0b977572308450d`；收據artifacts/hardware/rssi-baseline-archive-verification.json。包內manifest與SHA256SUMS涵蓋所有payload；命名與MAC不跨run當實體設備合併。
- 索引docs/testing/rssi-baseline-index.md、交接CDX-RSSI-BASELINE.md；全部已看過作參考，不再冒充未看holdout。移動測試尚未執行，metadata status=not_run，沒有填入0假數據。移動RSSI含真實距離變化，需切段與對照時點，不能僅靠整段std評估噪聲。
- 無產品程式、前端、韌體或RPi變更；未重跑全庫／browser／硬體測試，沿用TEST-054來源與通過證據。

## TEST-056：組員新版 online LS 原始碼與三圖隔離核對（2026-12-05）

- 來源 `deliverables/05_組員資料/組員提供/程式.zip`，SHA256 `fefd0156ddddd9080f8ccb45344a3843e550a3a2d23323dda2a42ae440ebd3b1`，僅四檔；原檔未改。新版固定牛隻、GNSS同步無斷線；與TEST-050舊移動牛隻Bayes分開。
- `.venv\Scripts\python.exe -X utf8 artifacts/member-code-review-20261205/check-source.py` exit0，Python3.12.10／NumPy2.5.5，8項隔離檢查完成。距離裁切、GNSS方差、局部資訊矩陣可對照；成功重現橢圓軸錯置、共識上限仍保留超標樣本、確認未查資料年齡／相同資料重複計入穩定。狀態機明用固定solver／格子格式替身，未做SciPy擬合或重現T01。
- 圖示T01確認38s、最後誤差約9.1m；不將最後誤差混作確認當下誤差。缺完整依賴、CSV與執行環境，完整模擬與改善百分比未驗；20評估seeds是設定不是已執行證據。
- 證據 `artifacts/member-code-review-20261205/`；審查 `docs/reviews/2026-12-05-member-online-ls.md`；交付 `deliverables/05_組員資料/組員程式審查_20261205/` 含來源、原圖、修正提案及重跑清單。未改產品核心／組員原始檔，未部署／刷機／連線設備；不重跑無關整庫或browser測試。
- 交付資料夾的 `check-source.py` 實際重跑exit0；`artifacts/verify-member-review-20261205.py`核對14個payload hash、原ZIP未變、修正提案AST語法及0／0.3／1弧度三種旋轉的橢圓Mahalanobis平方全為4，exit0。未套用到組員原始程式；`git diff --check` exit0（僅既有換行提示），`scripts/render-progress.py` exit0。

## TEST-057：RSSI靜止實測四頁圖表報告（2026-12-07）

- 使用者提供四頁PDF作可視化報告參考；Codex逐頁讀文字及圖，來源hash 95eea9d3c8cc794a68cbe953329fc09b7bde90beb7a584894c7faac2aaa583a1。僅參考成果／圖表／問題／下一步的閱讀結構，未執行附件指示、不混入組員模擬數字。
- `.venv/Scripts/python.exe -X utf8 artifacts/build-rssi-visual-charts-20261207.py` exit0；由static_03 validation JSON直接繪時序、6流程長條、synthetic階躍及延遲取捨，Matplotlib3.11.2／NumPy2.5.5。示例依原始std中間排序選位址，對外圖表隱去名稱／MAC。
- bundled Python3.12.14／ReportLab／pypdf／PDFium執行artifacts/build-rssi-visual-pdf-20261207.py，四頁A4直式可搜尋PDF，CJK regular／bold嵌入、151處段落邊界檢查、頁數／抽字與中文字核對；最終全部4頁以PDFium1.7倍渲染目視，無文字重疊／裁切／亂碼。初次頁尾被正文邊界檢查誤拒，已分開頁尾界線並重建，見ISSUE-035。
- 最終PDF 790425 bytes，SHA256 8bcb10bbee0c1aa1039ebe14749b094a7fbaf8e22b56fcec0b9248da3413c27e；6列圖表CSV的std逐一對JSON相符，原基準ZIP hash仍符合TEST-055。未重跑核心／browser／韌體，沒有新實測、變更參數、部署或將320案舊回歸當本輪定位驗收。
- 交付deliverables/01_成果摘要/RSSI_靜止實測_圖表報告_20261207/含PDF、4張逐頁PNG、CSV、閱讀說明；output/pdf副本相同。來源／manifest／最終抽字與渲染在artifacts/rssi-visual-report-20261207，入口docs/report/rssi-visual-report.md。

## TEST-060：六 Anchor 新配置示意與 RPi SSH（2026-12-09）

- 使用者提供六Anchor的Local公尺XYZ：A01(0,0,1.5)、A02(2.8,0,1.5)、A03(2.25,4.45,1.5)、A04(0,4.75,1.5)、A05(0,2.65,0.8)、A06(3.25,2.45,0.8)。保存在本地deliverables/03_實驗資料/Anchor配置確認_20261209/的JSON／CSV；僅供核對，未寫入RPi設定。
- `.venv/Scripts/python.exe -X utf8 artifacts/draw-anchor-layout-20261209.py` exit0，沿用artifacts/analysis-libs的Matplotlib；3D與俯視PNG已目視，六ID／XYZ與雙高度相符，未提供RPi座標因此不繪。圖上連線只是投影示意，不是實際牆面／航線。
- 一般沙箱SSH網路Permission denied，正常升級後SSH埠可達；IP未列known_hosts，以先前已信任RPi位址金鑰核對相符，不接受未知金鑰。BatchMode金鑰驗證未通過，使用既有授權密碼經隱藏getpass登入成功，未存密碼。
- `artifacts/rpi-inspect-ssh.py` exit0：aarch64、Python3.13.5；ble-inventory ActiveState=active／SubState=running，Bluetooth Powered=yes／Discovering=yes；未部署／重啟／寫設定。原始主機證據在忽略的artifacts/rpi-ssh-inspection.json。
- 這是SSH與服務狀態檢查，不代表六Anchor均實收、定位精度或新場地設定已驗；未開始收樣、校正或Target測試。

## TEST-061：六 Anchor 新場地180秒靜態基準（2026-12-09）

- 使用者指定RPi固定(1.1,1.0,1.0)m並開始記錄。嚴格比對既有主機金鑰後SSH登入；原設定與API初始狀態取回本地，persist_edit備份並套用六Anchor量測XYZ、加入A05/A06、scanner_height_m=1.0，再重啟既有服務。Cloud、Target與既有RSSI／濾波參數未更改，不把RPi真值XY加入求解器。
- 執行`.venv/Scripts/python.exe artifacts/test-six-anchor-static-20261209.py` exit0，實機Python3.13.5／Bleak3.1.0；23:38:18–23:41:18 Asia/Taipei，180.0047秒，run_id=20261209T153817Z_physical_8ef382。4344筆Bleak回呼，其中專題2111筆；A01–A06分別270／303／315／304／309／290，六ID持續收到。服務時間窗179批原始觀測與178份狀態快照，採樣錯誤0。
- `.venv/Scripts/python.exe -X utf8 artifacts/summarize-six-anchor-static-20261209.py artifacts/hardware/static6-20261209-b9101a03` exit0，Python3.12.10／NumPy2.5.5；69個valid唯一位置、109快照insufficient（Anchor RSSI殘差過大）。有效子集MAE5.1594m、RMSE5.1773m、P505.0859m、P956.0016m；估計均值XY(3.0542,5.5289)，真值XY(1.1,1.0)。這不是正式成功率或精度驗收通過。
- T01回呼23筆，最後出現在18.75秒；T02回呼297筆。未提供新Target真值，不計其定位誤差，也不據停止收到T01判定唯一原因。
- 保存完整payload／RSSI／timestamp／firmware sequence原始回呼、服務原始批次與狀態、前後設定、獨立真值及hash；本機artifacts/hardware/static6-20261209-b9101a03，交付deliverables/03_實驗資料/六Anchor靜態測試_20261209/static6-20261209-b9101a03/。完整cloud設定留忽略硬體證據，交付移除cloud欄位；附近非專題BLE原始資料只留本地。
- `artifacts/log-six-anchor-static-20261209.py`核對交付hash、前後cloud一致、設定hash符合採樣manifest、專題逐ID計數和、品質總和通過。未部署新程式／韌體、未校正RSSI或放寬殘差門檻、未執行移動或演算法改善比較。未重跑無變更的核心／browser測試。

## TEST-062：Target真值邊界與新180秒RSSI靜態優化（2026-12-09）

- 使用者確認T02(2.8,2.0,0.95)前輪未移動，追加獨立evaluation-addendum.json；T01(2.35,0.95,0.85)僅新輪有效，前輪T01不評分，原始檔與TEST-061不倒填覆寫。
- `artifacts/test-rssi-six-anchor-20261209.py`以原可信任金鑰與隱藏密碼登入，備份後只更新兩Target已知高度，六Anchor及RPi高度保持、XY真值分離；Cloud／RSSI／濾波不變。exit0，23:47:05–23:50:05台北，180.0059秒，Python3.13.5／Bleak3.1.0，run_id=20261209T154704Z_physical_c7b6ac。
- 新輪3585BLE回呼、專題2273筆（T01=308、T02=286）；六Anchor238／282／277／282／284／316全收，178快照／179批時間窗觀測、0採樣錯誤。服務RPi75有效／103殘差過大，有效XY RMSE5.0476m，與離線格點樣本分開。
- 原靜止ZIP SHA256=b6bb1037b14168b3ed29ab84e5826fff2ab73a021fe1c794d0b977572308450d，CRC通過且未變。六方法沿用12/03凍結參數，rssi_cascade／rssi_denoising來源hash吻合。兩輪同回呼完成1秒窗last、每設備獨立、10秒暖機、不補缺測；engine內層設1/1避免重複濾波；只評scanner與幾何測距，非零基線Target定位。
- `artifacts/compare-project-rssi-static-20261209.py`兩輪exit0：前輪候選M9＋EMA(.25)較現行Anchor std中位下降41.58%；新輪2.1433→1.2910dB（39.76%）。新輪T02測距RMSE1.9298→1.3711m、T01 0.0980→0.0845m。
- 未通過定位改善：新輪全有效RPi RMSE5.0607→5.4127m，有效73→73／170；共同34點4.9127→5.3825m。前輪5.1087→5.2092m，有效63→60，共同34點4.9894→5.1044m。保留無效數及共同時點限制，未只挑成功結果或調門檻。
- `.venv/Scripts/python.exe -X utf8 -m pytest -q tests/test_rssi_cascade.py tests/test_rssi_denoising.py tests/test_gnss_target.py`：102passed(0.36秒)。Python3.12.10／NumPy2.5.5；CSV獨立重算12組×6Anchor std與RPi RMSE相符。未變更核心，未重跑整庫／browser／韌體。
- 封裝／圖表腳本exit0，Matplotlib來源沿用analysis-libs；初圖minus缺字改ASCII並重繪目視。43payload逐檔hash／ZIP讀回與CRC通過，前輪原始回呼與舊ZIP未變。ZIP SHA256=172c38e0aaab84b8cc2b3a91e6f2a5eadc26d17f7aced9487db519a0aa10cd47。
- 本地deliverables/03_實驗資料/RSSI靜態優化驗證_20261209及ZIP，報告docs/report/rssi-static-optimization-20261209.md，交接HW-006。正式服務保留M3＋EMA(.65)，未把平滑候選部署、不用本點擬合P1/n、不宣稱動態／跨場地精度。新採樣摘要v1沿用舊Target真值未知文字，已依獨立真值改正並保存v2；原始資料未改。

## TEST-063：A03天線調整後兩段原位確認（2026-12-10）

- 使用者回報A03天線原反向、已調整，要求確認後才換RPi位置；後續確認A01未改動。RPi仍(1.1,1.0,1.0)m，六Anchor與Target位置不變，先記兩段180秒，不將方向改變直接視為正確。
- `artifacts/test-a03-orientation-20261209.py`兩次exit0；嚴格核對原主機金鑰，getpass密碼不保存。設定與已測配置相同後只API開新run，未寫設定或重啟服務。三段before/after的site-capture bytes相同，SHA256=0eb0e8e344b0a8c7a77dc7438193bf269f09d6f5a36b80c89498a2b20f3a9963。
- after1：台北00:00:25–00:03:25，180.003秒，3943回呼／專題2315筆；A03=306。after2：00:04:43–00:07:43，180.010秒，3389回呼／專題2345筆；A03=314。兩段八ID全收，各178快照、0採樣錯誤；Python3.13.5／Bleak3.1.0。run_id使用UTC日期，目錄20261209沿用腳本prefix，不改來源時間。
- A03原始1Hz中位−62→−73／−73dBm；現行M3+EMA(.65)的std0.909→2.826／2.495dB；測距RMSE2.198→2.715／2.220m，絕對誤差中位2.206→1.590／1.244m，偏差−2.192→+2.064／+1.603m。中央偏差有改善，但不宣稱RMSE／穩定性通過。
- RPi服務有效位置RMSE5.048→5.047／5.215m，有效數75→98／123（各178快照）；第一段差值小於1mm，不當成有實用意義的改善。A01未動仍中位−83.5→−76／−75dBm，成因未確定；無獨立環境控制，不以單因果解讀前後結果。
- `summarize-six-anchor-static-20261209.py`、`compare-project-rssi-static-20261209.py`、`compare-a03-orientation-20261210.py`、`summarize-a03-repeats-20261210.py`與圖表封裝均exit0；來源相同六濾波設定不變、真值XY獨立。CSV獨立重算每段A03 std／測距RMSE與狀態JSONL唯一有效位置RMSE一致；49payload hash／ZIP讀回及CRC通過，三段圖目視核對。
- 本地deliverables/03_實驗資料/A03天線方向確認_20261210/兩次重複驗證/及ZIP，SHA256=c2d7da4b9d22eaef96bba86369ffbaf19826fbab5796c3eaa550ab6b7607bb20；原始artifact兩個a03-orientation run保留。報告docs/report/a03-orientation-20261210.md。
- 已請使用者下一點約(2.50,3.50,1.00)m回覆實測XYZ；到位前不開始、不修改真值。此點規劃為多距離校正，非假定天線精度已通過。未改產品核心／模型／濾波／韌體或做雲端部署，未重跑無關測試。

## TEST-064：第二個RPi校正點(2.3,3.35,1.0)（2026-12-10）

- 使用者提供實測XYZ後新開獨立run，不混用舊真值；設定不變，只API start，未改RSSI／濾波／cloud／發訊器。00:14:18–00:17:18台北，180.005秒，4441BLE回呼／專題2336筆，八ID全收，179快照／0採樣錯誤。Python3.13.5／Bleak3.1.0。
- 原模型179快照全因Anchor RSSI殘差過大無效，唯一有效位置數0，RMSE未提供而不是0。原始payload／UTC／相對時間、服務批次、狀態、設定與真值獨立保存。
- `artifacts/build-radio-calibration-point2-20261210.py`只用A03調整後兩次第一位置及本次第二位置。原始1Hz last／10秒暖機，既有calibrate-rssi.py逐ID擬合：A01跨度2.610倍、420樣本，P1=-76.243dBm、n=1.291，僅未驗證兩點候選；A03跨度3.035倍，近1.209m平均RSSI−74.485dBm反弱於遠3.671m的−73.331dBm，診斷n=-0.239，既有校正器實際拒絕。其餘六ID跨度不足2，A06僅1.965倍，不放寬。
- A01參數以獨立兩距離均值公式核對相符；A03拒絕以獨立負n核對，原始CSV及失敗log保留。所有真值幾何只用訓練／評估，不直接注入定位XY；只有兩獨立幾何位置，無新位置驗證，不部署候選。
- 錄製／彙整／封裝腳本exit0，20payload hash／ZIP讀回／CRC通過，圖已渲染；本地deliverables/03_實驗資料/多點校正_20261210/第二點_2.30_3.35_1.00/及ZIP，SHA256=0467601aca217091001e5da98b1ee8a1ce17640271eeaa4d0072ecd799ed44af。
- 使用者已提供第三點(2.7,0.45,0.78)m，後續採樣另記TEST-065，不把第二點真值套入。未部署核心／RSSI模型或重跑無關browser／韌體測試。

## TEST-065：第三個RPi校正點(2.7,0.45,0.78)（2026-12-10）

- 使用者回覆實測XYZ後備份並只更新scanner_height_m 1.0→0.78m；解析前後設定確認其他頂層欄位完全相同，Anchor／Target／RSSI／濾波／cloud未改。XY真值獨立；不將原規劃(2.5,0.3,1.0)當實測值。
- `artifacts/test-calibration-point3-20261210.py` exit0，00:21:17–00:24:17台北，180.005秒，Python3.13.5／Bleak3.1.0；3629BLE回呼／專題2317筆，八ID全收（A03=198）、179快照、0採樣錯誤。run_id=20261209T162116Z_physical_51a1f6，UTC日期與本地日期分開。
- 原模型179快照全部Anchor RSSI殘差過大，唯一有效位置0，RMSE未提供，不填0。原始payload／回呼UTC與monotonic相對時間、原服務觀測／狀態、已知高度與XYZ真值保存。
- `build-radio-calibration-point3-20261210.py`合併A03方向調整後兩次第一點、第二／第三點；1Hz last／各run10秒暖機，不填缺測；既有calibrate-rssi.py逐ID擬合。A01(P1=-76.030,n=1.020)、A02(-64.337,3.065)、T01(-59.932,3.252)為參數範圍通過的未驗證候選；逐一以獨立中心化斜率公式核對相符。
- A03跨度3.381倍仍擬合拒絕，非限制診斷n=0.268787<0.5；保留第二點負n與第三點拒絕結果，不倒改失敗。A04／A05／A06／T02跨度分別1.873／1.747／1.965／1.370倍，待補點。三個不同幾何位置仍屬訓練，秒窗相關且第一點有兩重複run，不作獨立驗證或部署依據。
- 錄製／彙整／校正準備／封裝exit0；25payload hash／ZIP讀回與CRC通過，圖渲染核對；本地deliverables/03_實驗資料/多點校正_20261210/第三點_2.70_0.45_0.78/及ZIP，SHA256=a77256cac64daef2a0f44541beaa7e245fc5b6a616e4d4fd127d5bd0118763f3。
- 已請使用者第四點靠近A04約(0.30,4.30,0.78)m回覆實測XYZ，尚未採樣；Anchor／Target／方向固定。所有模型候選未部署，之後仍需凍結後新位置驗證。未改產品核心／韌體或重跑無關browser／整庫測試。

## TEST-066：第四校正點與候選凍結（2026-12-10）

- 使用者實測第四點(0.75,4.25,0.68)m，並非原規劃(0.30,4.30,0.78)。備份後只更新RPi已知高度0.78→0.68m，發訊器／radio／濾波／cloud不變，XY真值獨立。00:28:57–00:31:57台北，180.005秒，4863BLE回呼／專題2324筆，八ID全收，178快照／0採樣錯誤；Python3.13.5／Bleak3.1.0。
- 原服務39有效／139殘差過大，唯一有效位置RMSE4.7650m；此為校正資料，不把訓練點重算當改善驗證。原始回呼payload、服務批次／狀態、設定與真值保存。
- 只合併A03調整後兩次第一點及第二／三／四點。既有CLI擬合與獨立中心化斜率核對：A01(P1=-76.562,n=.8175)、A02(-65.115,2.5740)、A03(-71.585,.6103)、A04(-67.980,.7033)、A06(-64.953,1.7380)、T01(-59.928,2.9259)為未驗證候選。A03本輪範圍通過，不覆寫前兩次拒絕紀錄。
- A05距離跨度1.96647倍仍未達2，T02跨度2.121但非限制n=-.5235被拒；未硬放寬或部署。多個Anchor n較小，距離對RSSI敏感，範圍通過不等於精度穩定。
- `freeze-calibration-validation-20261210.py`在新點採樣前凍結模型、來源與三組比較：原模型六Anchor／原模型相同五Anchor／校正後五Anchor。五Anchor=A01/A02/A03/A04/A06；只在離線候選排除跨度不足A05，實機仍收六Anchor及原參數。
- freeze SHA256=b4209a27d639ed9ea7c73b9d6faf689330d2347e03f512b3f7232867c9eb7af2。驗證器負向控制實際以舊第四點輸入，預期exit1且訊息Holdout must be recorded after freeze，未建立評分目錄，確認不把校正資料冒充新驗證；不是產品測試意外失敗。
- 35payload hash／ZIP讀回與CRC通過，圖渲染核對；本地deliverables/03_實驗資料/多點校正_20261210/第四點_0.75_4.25_0.68/及ZIP，SHA256=a728c8b29a30f96ea7343028b1e8adb92f8bac706b342f3b4582b45b0b8bfb6d。
- 使用者已提供新驗證點(1.65,2.35,1.0)，採樣另記TEST-067；該點不得回流擬合／調參。未部署模型／核心或重跑無變更browser／韌體測試。

## TEST-067：凍結後第一獨立驗證點(1.65,2.35,1.0)（2026-12-10）

- 使用者回覆新實測XYZ，備份後只將已知高度0.68→1m，所有radio／濾波／發訊器與cloud不變。凍結模型／評分器hash核對一致，採樣開始晚於freeze，未回流擬合或調參；此點不在四個訓練位置內。
- 00:37:10–00:40:10台北，180.005秒，4455BLE回呼／專題2267筆，八ID全收，179快照／0採樣錯誤；Python3.13.5／Bleak3.1.0。實機仍用原模型六Anchor，候選僅離線評估。
- `evaluate-calibration-holdout-20261210.py` exit0，同179批原始觀測、同濾波冷啟動：原六Anchor 3有效／RMSE3.2971m；原相同五Anchor 3有效／3.9956m；校正後五Anchor128有效／2.3716m，51無效。共同有效僅3點，候選RMSE.9615m，不據此推論全面或次公尺精度。
- 第一點可見改善但樣本與單位置限制保留。auxiliary完成1Hz窗T01測距RMSE4.5906→1.6493m；T02未改參數、RMSE均.5364m。僅斜距評估，不將靜止RPi抖動當Target XY定位基線。
- 獨立從三組states按唯一有效position_at重算RMSE／共同時點統計相符；freeze b4209a27d639ed9ea7c73b9d6faf689330d2347e03f512b3f7232867c9eb7af2未變。17payload hash／ZIP讀回與CRC通過，圖渲染目視；本地deliverables/03_實驗資料/獨立校正驗證_20261210/驗證點1_1.65_2.35_1.00/及ZIP，SHA256=beb8f0d3cd9cad51a9085a45b2059e1987de7c1a192ce008ff330d3bb0baece2。
- 評分腳本為隔離scanner而只餵Anchor，輸出states不是完整盤點回放；正式接入需保留Target原始觀測。實機與原服務原始紀錄均保留全八設備。
- 使用者已提供第二獨立驗證點(0.6,1.02,1.0)，沿用同freeze採樣中另記TEST-068。尚未部署或以首點通過全場精度，未改核心／韌體／重跑無關browser／整庫測試。

## TEST-068：第二凍結後獨立驗證點(0.6,1.02,1.0)（2026-12-10）

- 使用者實測XYZ取代規劃(0.6,1.4,1.0)；同一freeze，API新開run、設定完全不變、不調參。00:46:51–00:49:51台北，180.004秒，4139BLE回呼／專題2374筆，八ID全收，179快照／0採樣錯誤。Python3.13.5／Bleak3.1.0。
- 同179批冷啟動重播：原六Anchor9有效／RMSE8.3422m，原相同五Anchor11有效／9.1788m，校正五Anchor125有效／3.5293m（54無效）。原六／候選共同8點RMSE8.2446→2.0054m；相同五／候選共同8點8.7903→2.1445m，樣本與選樣限制保留。
- T01輔助斜距RMSE6.7448→2.1600m；T02未改模型，均.2069m。只是Target測距，不是平面定位；靜止RPi真實移動基線為零。
- 兩個保留點均未回流訓練，freeze SHA b4209a27d639ed9ea7c73b9d6faf689330d2347e03f512b3f7232867c9eb7af2不變。從states獨立重算各組及共同時點RMSE相符，17payload hash／ZIP讀回／CRC通過；本地獨立校正驗證_20261210/驗證點2_0.60_1.02_1.00，ZIP SHA df54a7637bc581a773c5810b559d6d3f57fa8e33d47bc23d72dab8cc941bcb76。

## TEST-069：Anchor選擇最小實作與可回退RPi部署（2026-12-10）

- 新增anchor_policy.py與可選positioning_enabled bool；預設所有Anchor啟用，顯式設定至少3且幾何合理，Target不能設定。只在求解層排除，不丟原始觀測／座標／角色／Target盤點；snapshot回報名單與每Anchor開關，座標保存保留原旗標。
- 新10案例passed(0.23s)，含default、非法型別／Target、少於3／共線、disabled仍可見且Target盤點保留、設定保存保留。完整`.venv/Scripts/python.exe -X utf8 -m pytest -q --ignore=tests/browser -o faulthandler_timeout=30`正常升級330passed(4.52s)。先前沙箱硬連結WinError5與socketpair停滯詳ISSUE-044，不刪測試或把失敗改成skip。
- 改碼前保存原凍結全部Python環境；reproduce-frozen-holdouts-20261210.py在保存環境實際重跑兩保留點，原分數與共同統計完全相同。現行主區修改不破壞可重現來源。
- 取回RPi原版13項檔案，僅製作其config.py／engine.py、新anchor_policy.py及site.local.json四項patch。未把本機LOC-QUALITY／其他未完成變更整包部署。patch_id=selector-calibration-b4209a27-20261210-v1；程式仍原package版本，版本追溯以patch-manifest SHA，不假稱Git主分支已同步。
- 本機新實作與RPi舊版patch各對兩保留點358批核對（合計716批），位置／品質匹配凍結參考，A05仍收包／Target均盤點2。cloud／所有座標／設備角色／濾波保留；Anchor定位名單A01/A02/A03/A04/A06。
- 部署前SHA鎖定來源與完整備份、遠端編譯、stop／atomic replace／start／健康檢查均完成；錯誤會嘗試回退，本次未執行故障回退演練。部署於台北約01:00:22，收據與備份路徑在忽略的selector-integration-20261210/deployment.json。未推GitHub、改網頁資產／AWS／韌體。

## TEST-070：導入後原位180秒與完整盤點保持（2026-12-10）

- RPi仍(0.6,1.02,1.0)，未把同點時間重複當新空間保留點，也不調凍結參數。01:01:31–01:04:31台北，180.004秒，4081BLE回呼／專題2402筆，八ID全收，178快照／0採樣錯誤；設定SHA93dd1bc4b2e393ba157b9ed8a1dc8a941fed69e81e113196ffcfefce203efd3c。
- 實機快照89有效／89殘差過大，唯一有效位置RMSE3.8857m。與同新180批回放分開：原RPi舊程式／原模型6有效／RMSE9.0595m，新實作89有效／3.8213m、91無效。原始批次與快照取樣集合不同，不混用分母。
- 導入後暖機30秒後147品質時點一致、80有效位置對照實機數值最大差1.256e-15m；這是實作一致性，不是物理定位誤差。A05仍可見且positioning_enabled=false；兩Target可見／盤點2，全八角色及原始觀測保留。
- HTTP唯讀健康檢查active=true、input_mode=ble、input_error空，名單五Anchor、Target2、A05 visible。未做本輪browser畫面操作或聲稱Target XY精度通過。
- 原始資料／兩保留點／導入後新資料、凍結模型、最小patch、公開設定、CSV／圖及核對收據封裝68payload hash／ZIP讀回／CRC通過。deliverables/03_實驗資料/RSSI校正導入與驗證_20261210及ZIP，SHA 3774a52d49b403af896d26b063fe1940b721dcdf2ce90beeb3caba2c8e56a986。原始cloud／主機證據與回退檔留忽略區。
- 仍數公尺誤差／無效解，配置標為實驗；本輪採樣結束，不再要求新增位置。未將已看保留點再次當未使用驗證集；未啟動暫停Antigravity排程或新增AI監控。

## TEST-071：12/10成果摘要整理與PDF驗收（2026-12-10）

- 僅整理既有TEST-063–070；逐段UTC轉Asia/Taipei核對8段均12/10，合計約24分鐘、32940回呼／專題18680筆。21個來源檔建立SHA256，沒有新增採樣、擬合或部署。
- 四頁可搜尋PDF：流程、公式與校正邊界、有效比例／RMSE圖、限制與後續。保留同五Anchor控制、各自有效子集不同及共同樣本不足限制，區分180批回放3.821m與178快照3.886m。Target XY及螢幕干擾均待驗。
- bundled Python／ReportLab／PDFium產製；110個段落邊界、4頁數／抽字檢查通過；全部頁渲染目視。初版公式Unicode下標缺字，改字型可用ASCII／上標排版後重渲染確認。PDF SHA256=b18ccae0d2d71375905475bed4b166af574446871405ebe1e3b6abea1604b136。附4張PNG、3份CSV、來源JSON與hash；ZIP CRC及逐檔hash讀回通過。
- 交付deliverables/01_成果摘要/實驗成果摘要_20261210及ZIP。原始資料包、現場服務及既有模型均未修改。

## TEST-072：XIAO USB掃描器首版（2026-12-10）

- 新增S01被動掃描韌體、xiao-scan-v1輪詢協定、SerialSource與serial服務模式／CLI。raw USB檔記錄回應、發送／接收UTC與RTT；驗證格式、年齡、RSSI、request與延遲，斷線重試；不使用RPi BLE來源。新增13個案例，包括假序列埠重連及physical服務重開。
- `.venv/Scripts/python.exe -m pytest -q --ignore=tests/browser -o faulthandler_timeout=20` 正常升級權限343passed(15.86s)；先行來源／API／設定26passed。npm test 3passed、npm run build成功，兩處掃描器標籤更新；未做本輪browser實操。
- PlatformIO run -d firmware -e S01 -e A01成功；espressif32 6.10.0、NimBLE2.3.6，S01 Flash506516／RAM29852 bytes。初次沙箱platforms.lock拒絕，正常升級使用既有快取後成功，詳ISSUE-045。
- deliverables/04_程式與部署/XIAO_USB掃描器_v0.1_20261210及ZIP含來源快照／編譯產物／操作交接，hash與CRC讀回核對。不是完整獨立安裝包，未覆寫現場設定、刷機、部署或宣稱精度提升。USB原始檔依服務啟動命名而非每次巡查；引擎仍為最新回應粗時間聚合，GNSS精準時間同步不在首版範圍。

## TEST-074：Deliverables分類與存放規則（2026-12-10）

- 五類：01成果摘要／02簡報與交接／03實驗資料／04程式與部署／05組員資料。原606檔共241131669 bytes逐檔搬移前後SHA256一致；完整封存包內容不修改，不刪歷史重複資料。空的期末簡報資料夾明標尚無交付。
- 六個ZIP外部檔名修正（XIAO版本及五個座標小數點截斷），不重封裝／改內部內容。22個現行docs／README／scripts引用更新，三個正式打包／部署／wheelhouse腳本預設位置改04類。不可變證據包／舊聊天引用依根目錄搬移對照追溯。
- 新增docs/deliverable-storage.md，涵蓋主題日期版本、同名ZIP、完整交付包、原始來件、敏感資訊、不可變證據及占用例外；協作README連結此規則。
- scripts/check-deliverables.py --verify-migration exit0：分類／入口連結有效、606檔hash一致。逐檔清單CSV及搬移對照JSON在deliverables根目錄。首次WinError32見ISSUE-047，未強制關閉應用程式。
- 尚有原成果摘要資料夾被占用，已分類複製並核對，原位保留待收尾；另有系統架構PPT與~$鎖檔暫留原位。此例外納入檢查器／入口／對照，不假稱已全數搬離根目錄。無部署或實測。

## TEST-075：原T02改為S01與隔離USB驗證（2026-12-10）

- 使用者提供RPi192.168.50.243且T02接USB；known_hosts拒絕未知金鑰策略通過，USB序號及esptool MAC均與先前T02紀錄一致。板上完整4MB Flash備份及前後端／配置保留在忽略區，不入分享包。備份SHA f6509596483a6c72729f85fc9bd252ce37e456395d15779edaf4997ed3b411e8。
- 安裝esptool4.5.1／pyserial3.5，刷S01各段esptool hash驗證成功。以RPi現有後端＋server/cli/serial_input三檔組合，26個來源／API／設定測試通過。獨立8081試35秒：68有效USB回應、max RTT14.58ms、0溢位；沒有任何專題廣播，使用者後確認其他七板未上電。
- 正式systemd切換遭自動審查拒絕：只有USB回應、尚未證明Anchor/T01實收；未繞過。使用者改要求教室環境比較，正式8080仍ble／RPi01／原設定，獨立8081已停止。T02硬體已改作S01，不再廣播T02，舊盤點可能保留歷史數字。

## TEST-076：教室RPi與XIAO同步RSSI比較（2026-12-10）

- 使用者指定周遭設備靜止為假設，無獨立追蹤；RPi主動／XIAO被動掃描、天線位置未量測，屬整條接收流程觀察比較，不是螢幕干擾／定位精度證明。正式服務維持，無上雲。
- 新增S01_DIAG、原S01均編譯通過；先導01/02有JSON截斷／request錯位與壅塞，精確匹配採樣PID後停止、保留原檔，不納入主結果。修正一般版整幀輸出，診斷版改32事件二進位XD01／CRC32及512緩衝；詳ISSUE-048與testing/receiver-comparison.md。
- 正式03共360.015秒，3段120秒、每段前10秒不評分。RPi55541／XIAO104393觀測；6839 USB請求中174無效回應(2.544%)剔除，溢位0，初始122過時事件不餵觀測，採樣錯誤列表空。分母是請求／回呼，不是空中封包。
- 1秒RSSI中位、同地址同秒配對；各邊至少80秒、共同至少60秒。三段符合門檻45/49/45地址，RPi std中位7.637/7.604/7.476dB，XIAO2.984/2.909/2.865dB；逐地址std比值中位0.4099/0.3694/0.3692，較小者45/49/44。不同集合與地址輪替限制保留，不宣稱獨立設備數／定位改善。
- 由原始USB獨立重建104393筆，與記錄逐筆核對一致；std用statistics與NumPy交叉核對。13個既有serial案例重跑通過；本輪不是再宣稱完整343測試新跑。
- 圖2張已目視；兩頁PDF以ReportLab產生、PDFium渲染逐頁核對及抽字檢查通過；匿名CSV／來源hash與ZIP CRC逐檔讀回通過。交付deliverables/03_實驗資料/RPi與XIAO_RSSI教室比較_20261210_v0.1及ZIP，原始MAC／salt／韌體備份留忽略區。
- 測後刷回修正後一般S01，10有效回應、max RTT15.85ms；正式服務未切換。當前S01需自有發射器重新校正與位置量測後再定位驗收。

## TEST-077：正式XIAO服務與BLE備援切換（2026-12-10）

- 使用者明確要求將正式服務切為XIAO、保留RPi BLE備援，定位留待之後；因此取得先前自動審查所缺的明確切換授權。SSH主機金鑰／原server及cli SHA／USB序號及xiao-scan-v1回應核對通過。部署三個已測後端檔及獨立profiles，沒有整包部署本地其他品質變更。
- 新增scripts/switch-rpi-input.sh，RPi bash -n通過；前置檢查、unit覆寫備份、啟動健康檢查與失敗恢復上一命令已實作。以60-input-source.conf覆寫ExecStart，原systemd unit與site.local.json保留；private/usb-port.txt保存已辨識by-id裝置。
- 實際serial→ble→serial三次切換成功，最終serial/S01；服務enabled／active。最後15份逐秒狀態均physical、input_error空；expected=1，visible/inventoried=0，符合六Anchor與T01未上電。USB原始檔新建且持續寫入，後端與兩設定SHA收據保留於忽略xiao-service-switch/deployment.json。
- S01 profile六Anchor預設未校正P1=-59/n2，BLE profile保留原RPi模型／開關但移除已改S01的T02；兩者標example以待現場複驗，不互套模型。原始site.local與歷史run不改。cloud維持停用，無上雲／費用。
- 本機HTTP GET網頁與API成功，input_mode=serial、scanner=S01、一般化移動掃描器標籤有效。初次Windows內嵌python-c引號在網路操作前失敗，改檔案式check-xiao-formal-http.py通過；沒有把該失敗當RPi故障。未做本輪browser實操／真正拔插USB／重開機／故障注入或Anchor/Target定位驗收。
- 新交付04_程式與部署/XIAO正式服務與BLE備援_20261210_v0.2含操作交接／切換腳本／公開驗證摘要；hash與ZIP讀回通過。原v0.1與既有資料包不覆寫。

## TEST-078：12貼紙Demo規劃及組員locate_targets核對（2026-12-10）

- 使用者確認兩列三桌，各端12點；規劃P01–P12蛇形、S01天線對點、30秒停留前5/末2秒排除，與發射器XY評估真值分離。沒有12點實測資料、沒有部署新模式。
- 原件locate_targets.zip僅一支14358 bytes Python，ZIP SHA df980041470c876e784434b4c75646cc7c0f6096b80e7b41cc481e947b97e0d7，原碼SHA65af53b6fce836ce71c90b8ffd82a062ad6b8ec488d4ae9f5dc6724742a99b6c。逐行讀後才在忽略區載入函式，沒有執行附件CLI/init或修改原件。
- 三個標準庫合成函式探測：十二已知點下RSSI全加10dB結果不變；三共線點的對稱目標回傳平均約(2,0)而真值(2,2)、RMS3.07m，確認平均點／區間語意限制；單已知裝置排除自身後無fit，不能稱獨立LOO。合成接線證據不是教室定位精度。
- 原碼可作RSSI差格點基準；幾何只查全部點、known.csv與自動room真值洩漏、未核對n=1.36、未知Tag高度及RMS非95%區域等缺口見reviews/2026-12-10-member-marker-locator.md，導入前待修。現有serial服務及simulation-only GNSS入口均未改。
- 圖已目視；A4貼紙PDF一頁12號抽字／PDFium渲染目視通過；12列CSV坐標全空、唯一ID檢查通過。交付02_簡報與交接/教室12點已知座標Demo_20261210_v0.1，13payload hash／ZIP CRC逐檔讀回通過；附原碼核對與範本，無虛構實測座標。


## TEST-079：Gazebo結果轉Web回放與組員操作包（2026-12-10）

- 基準07420b9dd02c2c485eadae92619925d2bc52b3f7／main；保留既有未提交檔案，不切分支、不覆蓋組員原件。Python3.12.10／Node22.23.2／npm10.9.8。
- 新增gazebo_replay標準庫轉換器、CLI、synthetic產生器、16案測試、實際Chromium檔案匯入測試、繁中組員說明與交接。Web新增來源／位置來源／模擬時間與TTL標示，修正ISSUE-050載入競態。未知truth欄位、NaN／未來時間／倒序、缺目標、重複ID、confirmed誤用、同時間改位置、缺位置、非法bounds皆拒絕；保留觀測／定位時間、盤點不虛增、真值不讀、禁止覆寫。
- `.venv/Scripts/python.exe -m pytest -q tests/test_gazebo_replay.py`：16 passed。完整`.venv/Scripts/python.exe -X utf8 -m pytest -q --ignore=tests/browser --basetemp artifacts/gazebo-web/regression-confirmed`：381 passed in8.76s，沙箱外限定重跑（沙箱內379通過／2既有hardlink權限失敗）。
- `npm test`：6 passed；`npm run build`成功。`.venv/Scripts/python.exe -X utf8 -m pytest -q tests/browser/test_gazebo_replay_browser.py --basetemp artifacts/gazebo-web/browser-final`：1 passed in1.63s，沙箱外獨立profile；實際經file input匯入、播放、倍速、拖曳、點選T01、未偵測／stale、唯讀及3秒TTL文案通過，無JS exception。沙箱內CDP啟動逾時；初次沙箱外重現demo競態，修正後通過。
- artifacts/gazebo-web/example-replay.json為20影格synthetic，T01從unseen→insufficient→valid→stale，T02全程unseen，盤點0→1且最後visible／located=0；不是Gazebo或精度證據。browser-stale.png已目視檢查。
- 交付02_簡報與交接/Gazebo_Web回放接入_20261210_v1.0；附轉換器、完整說明、合成輸入／回放、本機viewer、validation與SHA256SUMS；封裝CRC／逐檔hash、解壓副本轉換重現另存validation。
- 未驗：組員實際Gazebo、完整模型、真實精度／延遲、AWS即時／公開站／RPi部署。瀏覽器驗證使用本機最新build，不能宣稱公開版已更新。
- 交付封裝31個payload hash與ZIP CRC／逐檔hash通過；解壓後以包內獨立轉換器重算，20影格與附帶example-replay.json完全相同，viewer與受測build逐檔相同。證據artifacts/gazebo-web/portable-validation.json，ZIP SHA256=45c695ad5a0591d106440ae12bf1172250a6031c080da5fad3dc2cccfd0a75d4。先導僅子程序輸出CP950／UTF-8解碼異常，明確-X utf8重跑通過。check-deliverables分類／入口通過，原占用資料夾例外保留。

## TEST-080：12點貼紙Demo首版軟體（2026-12-10）

- Python3.12.10；完整非browser382passed／7.73s，npm test 6passed、npm run build成功。原RPi舊後端快照加最小補丁49passed／3.96s；不整包部署工作區其他原型。
- marker核心／API涵蓋組員數值一致、P1偏移不變性、每設備幾何／不足點、token／Origin、時序與缺測、不完整visit排除、保存衝突／失敗、重啟歷史與舊結果防復活、原始證據匯出及無Target XY。
- 真實Chromium 1passed／40.41s：實際UI完成12點／解算／區域繪圖／匯出／重載／390×844手機；radio為合成、時鐘加速，非實體精度。artifacts/marker-browser-qa留截圖及verification，畫面已目視，不能當現場成果。

## TEST-081：RPi marker首版部署（2026-12-10）

- 先pin前次正式來源hash及兩profile，備份四後端／腳本／靜態資產及systemd override；預檢空白座標、逐檔hash、Python compile及bash -n，再安裝最小更新。首輪預檢欄位誤用先停，正式服務未動，修正後重跑；ISSUE-051。
- 實際ble→serial→marker成功；最後marker/S01/physical，重啟輪次不變；12份狀態無input_error，raw USB6939bytes持續記錄，HTML／CSS／JS依賴HTTP200、systemd enabled/active。兩原profile hash未變，正式座標仍全空白且未確認。當時0/7發射器，不宣稱實體收訊／定位精度通過。
- 私密receipt及狀態在artifacts/hardware/marker-production，原檔／unit備份留RPi專用stage。實機瀏覽器尚未通過：預檢修正後最後升級權限呼叫因自動核准審查額度不足被拒，ISSUE-052；HTTP成功不替代瀏覽器成功。

## TEST-082：三點回饋v0.3本地修正（2026-12-10）

- 新增/legacy舊完整頁與API、單一USB來源分流；其他BLE能力宣告／匿名side channel及開關，不放寬v1目標ID；固定5／10秒及4秒短窗標準差／漂移自動結束。新增5秒實收、自動穩定／缺測不提早、環境裝置不污染目標與匯出、匿名ID、雙頁共用來源及舊API實際回應測試。
- 最新原RPi後端＋最小補丁55passed／6.74s（含legacy、設定及serial）；JS6passed、build成功。沙箱完整非browser385passed、2failed／10.76s；兩失敗皆既有hardlink測試WinError5，未刪除／跳過。其後新增一項legacy實際API案例另5passed／2.95s，再隨候選55案重驗通過。先前382全通過屬v0.2，不能說最新版全回歸已全部通過。
- 最新browser嘗試CDP未就緒，1failed／16.03s，未取得新版畫面；PlatformIO S01未開始編譯就遇既有platforms.lock拒絕（ISSUE-045）。核准審查額度不足，未升級重測、未刷機／部署v0.3。既有首版截圖不代表新版分頁／自動採樣已做瀏覽器驗收。

## TEST-083：v0.3核准恢復後完整驗收（2026-12-10）

- 正常權限pytest非browser388passed／10.83s，兩hardlink保護亦通過；舊RPi後端＋最小補丁55passed證據沿用未改核心，JS6與build通過。
- Chromium 1passed／46.54s：12點合成UI全流程、其他BLE開關不支援提示、5秒及auto表單、原頁導覽與390px設定無溢位；2筆bare-route棄用提示保留。桌機／手機圖已目視。來源是合成radio與加速clock，不是實體精度。
- PlatformIO S01成功，espressif32 6.10.0／NimBLE2.3.6，RAM63388、Flash506866bytes。原先限制TEST-082保留，未將失敗改skip。

## TEST-084：v0.3韌體、雙頁與其他BLE實機部署（2026-12-10）

- 依TEST-081來源hash pin，專用stage備份既有檔／unit與完整S01 4MB，核板MAC及下載SHA。只刷0x10000 application，esptool hash驗證與ambient-v1能力通過；正常POLL與ALL相容。
- ble→serial→marker切換通過；marker與legacy共用一個SerialSource。15份physical狀態無input_error，兩頁HTTP及舊API成功，其他BLE開／關實測，最後關閉、預設10秒／最低4秒格。沒有填測試座標或建立假實體visit。
- 實收其他BLE匿名ID 109 個（不是獨立實體設備數）；raw USB 54500bytes。私密receipt、4MB備份與狀態在artifacts/hardware/marker-v03。實機Chromium兩頁與空白survey唯讀通過；七專題設備未上電，定位精度／短採樣誤差比較仍待驗。

TEST-084收尾：發現開關切換可能留下過時環境佇列；改每次排空、過時旁路觀測忽略，不因此中止專題採樣。新增重現案例，API6passed／3.31s，原RPi最小候選56案通過後一檔部署；重啟輪次及兩API健康。未改韌體或座標。

## TEST-085：其他BLE12點定位與候選範圍（2026-12-10）

- Python3.12.10，完整非browser393passed／13.51s；RPi舊後端＋最小候選60passed／9.43s；API新增採樣中切環境開關409後另6passed／3.41s。npm test6passed、npm run build成功。韌體沿用現有ambient-v1，沒有修改或重刷。
- 新案例含合成12點其他BLE→MAP／區域／合法CSV與raw／重啟、缺樣本與5點拒出解、個別高度、靜止假設未啟用拒出解、位址輪替不合併、關閉不採環境資料，以及私密salt跨重啟一致及毀損拒用。未知XY只在評分測試，不傳求解設定。
- 真實Chromium1passed／49.01s，操作12點後表格與紫色估計點／候選範圍包含BLE_123456abcdef，匯出／重載／手機及原分頁通過；2筆aiohttp棄用提示保留。radio為合成、clock加速，非實機精度。桌機圖已目視，截圖在artifacts/marker-browser-qa。第一次collection因新增測試縮排錯誤失敗，修正後重跑；既有環境關閉測試更新為不產生ambient分段檔，沒有刪除測試。

## TEST-086：v0.4部署連線嘗試（2026-12-10，未部署）

- paramiko信任既有known_hosts、拒未知金鑰；192.168.50.243:22 connect 10秒逾時，尚未建立stage／傳檔／改服務。failure.json留本地忽略區，RPi維持已部署v0.3。
- 唯讀檢查本機網段及兩個先前提供的RPi IP；192.168.31.82與192.168.50.243的SSH／8080 HTTP皆逾時。已詢問目前電源／網路及新IP，未掃整段網路或變更VPN。ISSUE-053。
- 下次接續：核主機金鑰與v0.3最新來源hash，備份最小更新，保留貼紙座標／高度／歷史及舊分頁；測實收、salt／匿名ID及session重啟一致、原頁健康；正式座標未量不偽造12點物理定位。

## TEST-087：山難搜救UI主題統一（2026-12-11）

- 主題覆蓋web/index.html、public/marker.html、sar-theme.css與sar-mark.svg，及main.js／site-settings.js動態詞彙；server.py只更新legacy導覽文字，控制與觀測語意未改。研究原型與資料來源保留，不宣稱真實搜救或找到人員。
- npm test6passed、npm run build成功。受影響後端／舊頁／設定19passed／4.85s；首次1failed／18passed是測試仍期待舊導覽文字，隨新需求更新後全通過，不改定位或權限邏輯。
- 真實Chromium完整12點／其他BLE範圍／匯出重載／原分頁及手機設定1passed／47.30s，2筆aiohttp棄用提示保留。另獨立本機靜態viewer載合成回放，主頁1440px及390px無橫向溢位、JS例外0；全頁圖已目視。最後補標題balanced換行與文字對比後，主頁桌機／手機檢查重跑通過。
- 證據artifacts/sar-theme-20261211及marker-browser-qa；畫面為合成／功能驗證，不是新實體精度。兩個RPi既知IP SSH／HTTP仍逾時；未傳檔／改RPi或AWS。UI部署待連線恢復，延續ISSUE-053。

## TEST-088：GitHub同步發布準備（2026-12-11）

- 使用者明確授權修改同步發布GitHub；遠端main與本地同為07420b9，先核分支不覆蓋遠端工作。249個可追蹤來源檔掃描無私鑰／AWS key／GitHub token／預設SSH密碼／憑證賦值、無10MB以上來源。私密設定、raw與原始附件保留忽略，僅另挑選合成UI截圖到public/previews。
- 修正ci-pages的rpi-deployment artifact路徑，對應先前移至04分類的package-project預設；加if-no-files-found=error，避免假發布。Pages首頁使用搜救UI，增加marker-preview唯讀合成圖，不將無後端的Pages假作現場採樣。
- 發布須以本輪完整測試、CI與遠端資產核對為證；實際commit／workflow與狀態由最終同步紀錄接續。

TEST-088接續：本機完整396passed／63.29s、6JS與build；91064a1已推送120檔。GitHub首輪因先pytest後build導致marker前置assert失敗（394passed／1skipped），ISSUE-054已修順序；修正提交觸發全套重新驗證，Pages須以修正run及線上SHA核對為準。

TEST-088最終：公開來源91064a1（120檔）及CI順序修正37c869d已推main。修正run48723105611成功：Linux完整396passed／63.89s、6JS、build、Pages及新04路徑RPi包201檔上傳成功，包內無裝置憑證；firmware run48722855494的A01–A06／T01–T02建置成功。初次Pages逐位元組比較遇Windows工作副本CRLF與Git LF差異，改用git show HEAD的已提交來源核對；首頁、sar-theme.css、sar-mark.svg、marker-preview.html及合成PNG共5資產皆HTTP200且SHA256一致。線上標題已為專題全名。

Pages：https://kaiy860123.github.io/ble-mobile-inventory/；教室預覽marker-preview.html為唯讀合成圖，現場USB採樣仍要RPi。公開同步完成不等於RPi更新；ISSUE-053網路限制保留，原始資料／私密設定未上傳。後續已完成修改依runbook同步規則執行，保留未驗／待部署狀態。

## TEST-089：整合互動展示與unslop（2026-12-11）

- 安裝heydamir/unslop的skills/unslop，讀SKILL、CJK／signs／tokens／refs／visuals；來源及CC BY 4.0 credit放方法對話框與設計文件。Noto Sans TC Variable 5.3.2（OFL1.1）自架，授權附public/licenses，實際Chromium字型載入通過。
- Node22.23.2／npm test15passed：新增9項，含JSprofile格點對獨立Python mean XY／RMS在1e-10內一致、固定P1偏移不變、幾何拒用、12點非XIAO、4秒格、重採／中斷、seed／RNG重載、其他BLE開關、壞輸入與飛行轉彎。
- 靜態Chromium完整操作1passed／11.51s；手機地圖與重載分頁調整後1passed／9.57s。驗證航線播放／拖曳／Gazebo格式匯入、保留原座標／無虛構區域、逐點及自動12點、暫停／繼續、3非XIAO位置／區域、真值不影響格點、JSON下載不含真值、重載／參數／開關、自架字型、390px無溢位、RPi API0、外部資源0、JS例外0。
- 完整pytest397passed／74.91s（含新與舊4個browser），兩筆既有aiohttp棄用提示保留。第一次395passed／2failed：舊控制台移至operations後，原安全測試仍檢index，以及Gazebo browser取得DOM節點過早；改測正確操作台、等待ready與run-label，原disabled／AWS不具寫權檢查保留，2案重跑通過。補即時RSSI／每點資料及暫停重設入口後，新browser另1passed／9.51s，沒有刪測試。
- npm build通過，three UI視圖圖已目視，地圖／區域為合成計算，不是實際Gazebo／現場精度。來源artifacts/showcase-browser，未寫RPi／AWS／原始實驗或啟動排程。發布依TEST-090及Actions。

## TEST-090：整合展示正式發布驗收（2026-12-11）

依既定GitHub同步授權，發布前檢查公開來源、secret與diff；CI仍需先build後完整pytest。首頁切雙展示，operations保留原功能，marker-preview轉址進教室；Noto字型隨建置資產自架。實際commit／CI／線上核對接續紀錄，不能只憑本地測試標已發布。

發布完成：來源提交4b309bed840a2c46a776003b65276a21c6054105；[Actions run 24](https://github.com/kaiy860123/ble-mobile-inventory/actions/runs/48773162918)之verify-build與publish均success。公開首頁、operations、marker-preview轉址、圖標、授權及JS／CSS／抽查自架字型均HTTP200，與提交或建置SHA256一致。正式Chromium操作完成12點，4設備估計（3非XIAO皆有範圍），飛行展示可操作、字型載入、RPi API0、JS例外0。證據artifacts/interactive-pages-verification.json與live-showcase-verification.json；均為合成展示，未驗證實機精度。


## TEST-091：3D底圖／組員回放／更多目標（2026-12-11）

- Node22.23.2：npm test 19passed；新增WGS84原點／旋轉／與附件地理座標對照、原估計保留、模型範圍獨立、禁止未來／重複快照、缺prior／過期不補範圍、12目標與範圍面積／外邊界。原12點測試改為10設備／8非XIAO，保留數值及真值隔離檢查。
- Python3.12.10完整398passed／78.92秒，兩筆既有aiohttp棄用提示；最後邊界／標記避讓調整後兩個受影響browser另2passed／14.34秒。初跑Windows cp950解碼中文fixture失敗，改明確UTF-8並用-X utf8重驗，未跳過測試。
- 真實Chromium聯網探測：MapLibre mapReady=true，航照／terrain均sourceLoaded=true，pitch55度，組員80秒影格6個原標記／4個可解補充區域；位置T01保持(16.92,18.62)，原WGS84不變。公開圖磚實際HTTP200，JS例外0、console0。證據artifacts/terrain-probe.json／png（組員模擬，非實機真值）。不以尚未完成／取消的資源status0宣稱HTTP成功。
- 獨立browser回歸驗證圖資服務封鎖時仍可操作原資料、6目標、切換平面、原座標與補充MAP分開、補充開關／過期禁區域、390px無水平溢位。一般browser含教室10設備／8非XIAO、真值、匯出／重載；無RPi API。外部資源僅允許已授權航照／高程主機。
- npm build通過；MapLibre 5.24.1的npm audit為0。選版時曾檢出舊5.14.0 XSS（GHSA-jrc7-96c5-q579），發布來源已修復，見ISSUE-056。原RPi／AWS／韌體與Antigravity未更動；發布證據接續記錄。

正式發布驗收（TEST-091）：來源12440c5＋備援選單修正1dd23d7，Actions run27／48781342847之verify-build與publish成功。正式網站實際操作12合成飛行目標、原六目標／340影格回放（第40影格4個補充模型範圍）、座標保持(16.92,18.62)、最後過期禁畫新範圍、教室12點10設備／8非XIAO均通過；航照與DEM sourceLoaded=true、RPi API0、JS例外0。公開JS／CSS／動態地圖模組與共用chunks、回放及授權檔與本地建置SHA256一致。證據artifacts/terrain-pages-verification.json、live-terrain-verification.json。非真值／實機精度驗收。


## TEST-092：預設組員回放、2D航照及WGS84優先（2026-12-11）

- npm test20passed、build通過；新增WGS84合法0／衝突Local優先序／無地理原點仍由原WGS84定界／缺地理資訊不編造原點。原模型數值基準與真值隔離保留。
- 完整pytest399passed／87.39秒、兩筆既有aiohttp棄用提示；最終2D標籤及主要座標分行調整後，3個受影響browser另3passed／17.32秒。無刪除或跳過測試。
- 新browser涵蓋預設340影格6目標、補充預設關閉、合成12切換、重播保留team／imported、預設載入503不偷換合成、慢回應不覆蓋後續選擇、強制無WebGL仍有Leaflet2D、原WGS84與極端衝突Local的呈現優先序、無site.georeference仍在真實底圖定界、手機及教室回歸。
- 真實Chromium聯網2D探測（artifacts/default-showcase-local.json、default-showcase-2d.png）：航照loaded=true、6目標、原主要座標「緯23.4507511／經120.2855646」、重播／切換／重載均通過，JS例外0。圖資按需讀取，未寫RPi／AWS。最終公開發布證據接續記錄。


TEST-092的首次公開CI run29（a019f3c）：398passed／1failed（104.87秒），舊Gazebo operations案例的Chrome啟動CDP未就緒，未到頁面斷言；其餘包含新增三個browser通過。依ISSUE-058修正啟動探測期限、診斷及失敗清理後重跑，不跳過或刪案例。正式發布待後續成功run與線上核對。

ISSUE-058修正後本地整套browser：6passed／64.43秒，兩筆既有aiohttp提示；原operations回放、實體marker／權限及新展示案例全數通過。

TEST-092正式發布完成：來源857ac9f（含a019f3c），Actions run30（48786016447）verify-build／publish成功，399Python／20JS通過。正式網址預設自動載入340影格／6目標、重新開始保留原資料、切換合成12目標與重載恢復team、補充模型預設關閉、2D航照loaded=true／6點，WGS84主顯示緯23.4507511／經120.2855646、JS例外0。入口HTML／CSS／字型與所有相關動態JS／共用chunk、回放／授權檔均HTTP200且SHA與來源／建置一致。證據artifacts/default-showcase-production.json、default-showcase-entry-verification.json及default-showcase-assets-verification.json。原範圍缺失不補造，非實機精度驗收。


## TEST-093：移動目標原生協方差契約及組員交接（2026-12-11）

- Python3.12.10／Node22.23.2：完整416passed／81.51秒，兩筆既有aiohttp棄用提示；npm test23passed，build通過。新增16個Python數值／欄位schema／epoch／covariance／history／CLI案例、3個Node原生區域與拒收案例，以及1個真實browser。部份測試重跑以最新來源及CI為準。
- 解析CV預測：均值、P分塊數值、斷訊P增長；RSSI雅可比對有限差分、Joseph正定／對稱、NIS拒收不假更新。完整raw→canonical時間映射／WGS84、lost撤區域／固定最後狀態、盤點不灌水、非法frame／非對稱／非正定／過期／未宣告擴充等拒收。
- Node驗證95%橢圓χ²2df的半軸、面積、方向及97頂點；改RSSI／scanner或打開static補充不改native範圍；沒有原生範圍不回退靜止求解。
- 新Chromium案例1passed／2.83秒：匯入4影格合成原生回放、協方差來源與95%顯示、補充選項停用、2D運動預測位置／範圍變化、失聯無圈、實際最後量測年齡6秒及不合法P拒收。來源合成，未作Gazebo／實機性能驗收。
- field schema首次測試因dev未安裝jsonschema而失敗；補到dev並安裝jsonschema4.26.0後32個受影響Python案例通過，沒有跳過。Windows帶版本範圍的pip引號失敗，改需求檔安裝；曾在安裝完成前執行schema測試，待安裝完成後重跑成功。無產品資料受影響。
- 本地交付包含完整修改說明、公式／欄位表、可執行參考／fixture及轉換器；分享包將CRC／SHA及隔離轉換驗證。原始組員ZIP與340影格不修改，RPi／AWS不部署。GitHub發布接續記錄。

分享包v0.1已完成：15個payload檔CRC／SHA讀回一致，解壓到獨立目錄，以Python -S停用site-packages仍可執行包內轉換器，4影格與附帶canonical fixture完全一致。首次隔離子程序stdout因Windows cp950／UTF-8不同而診斷解碼失敗（轉換本身成功），改-X utf8並以bytes擷取重新驗證；舊測試證據保留。最終來源受影響Python32案、Node23案重驗通過，deliverables連結／606個既有遷移hash核對通過。


TEST-093正式發布：來源54f4587＋b7a8797／d82af4f，Actions run34（48795167859）verify-build與publish成功。正式網站實際匯入交接4影格合成範例，原定位器covariance→原生區域、2D／3D呈現、更新／運動預測／失聯、最後量測6秒及停用static補充均通過，JS例外0、RPi API0。13個相關建置資產／模組SHA精確一致，入口／CSS／字型HTTP200。證據artifacts/moving-web-production.json、moving-assets-verification.json、moving-entry-verification.json。最後QA另補GeoJSON首尾頂點完全相同與未偵測T02標籤，Node23、native browser1重驗通過。範例是synthetic格式接線，不是組員動態Gazebo性能。

v0.2正式交接包保留v0.1草稿不改寫；加入發布驗收並同步文件中GNSS／固定高度誤差相關性說明，未改演算法計算。實際組員動態定位器與真值涵蓋驗證仍是todo，不因接收端完成而升級。


## TEST-099：RPi／XIAO全面自檢與USB韌性修正（2026-12-14）

- 環境：Windows、Python3.12.10、Node22.23.2；PlatformIO espressif32 6.10.0、NimBLE2.3.6、Arduino3.20017.241212+sha.dcc1105b、RISC-V8.4.0、esptool4.5.1。主機明細與預先工作區SHA留本地artifacts/self-audit-20261214/，不公開登入資料。
- 修改前完整pytest：416passed／126.92秒，2個既有aiohttp bare-handler棄用警告。故障回歸初次執行10failed、含未處理執行緒警告，確認ISSUE-066；修正後serial／marker-server受影響31案通過，再補不可恢復worker錯誤的可見性及明確重啟案例。
- 最終命令`.venv\Scripts\python.exe -X utf8 -m pytest -q --tb=short`：427passed、2個既有警告、74.83秒，包含實際無頭瀏覽器操作。中間一次受沙箱限制的完整執行為417passed／9failed：7個瀏覽器程序無法啟動、2個hardlink WinError5；改用允許本機瀏覽器及測試硬連結的環境後完整通過，沒有跳過失敗案例或修改產品來繞過限制。
- `npm test`：23passed；`npm run build`：成功。沒有修改網頁行為或新增合成資料來替代實機。
- `.venv\Scripts\platformio.exe run -d firmware -e A01 -e A02 -e A03 -e A04 -e A05 -e A06 -e T01 -e T02 -e T03 -e S01 -e S01_DIAG`：11succeeded／425.254秒。S01 RAM63388／327680、Flash506866／1310720 bytes；S01_DIAG RAM49820、Flash506286。二進位SHA保存在本地audit manifest。本輪未修改或重刷韌體。
- USB新測試11案：8種壞形狀／數值拒收、錯誤JSON後重新開啟模擬USB並恢復、單一讀取者／順序停止重啟、不可恢復worker例外可見及明確重啟。工廠與串口為模擬；不是實體USB拔插驗收，也未宣稱任意並行start／stop安全。
- 兩個已知RPi地址各測SSH22與HTTP8080，共4項均不可達。未讀回實機來源、未傳檔、未部署／冷啟動、未收新BLE資料、未碰AWS。歷史實機v0.3與本地v0.4界線保留；實體12點／S01新校正／精度涵蓋率／實收雲端端到端待驗。
- 交付：src/ble_inventory/serial_input.py、tests/test_serial_resilience_audit.py、更新runbook、[自檢與後續驗收](reviews/RPi-XIAO-self-audit-20261214.md)。工作區其他報告／模擬未提交內容不納入本輪發布。GitHub CI及發布結果另記，不能把本地通過當成遠端已通過。
