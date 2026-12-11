# 共同開發任務

## CDX-FINAL-SAR-DECK — 山難搜救主軸與期末簡報（2026-12-08）

- 第二版依九點使用者回饋完成：24頁取代原34頁，新聞先行、概念插圖＋原生資料流、多點定位／室內配置圖解，Gazebo兩頁、室內每階段兩頁；刪原p8與p26，NABCDR壓縮三頁，量化估值NT$120,000／年明示假設與成本／敏感度。TEST-059與同任務交接記錄新版；下列34頁／41格為第一版歷史。

- 使用者指定將整體題目改為山難搜救，Codex優化為「無人機輔助山難搜救定位與指揮系統」，副標題限定BLE手環、模擬與室內驗證；需求R38–R40。
- 狀態：verified僅限34頁可編輯簡報初稿、研究來源與逐頁版面檢查；不是六Anchor新實測、Gazebo整合或山區性能驗收。
- 順序：問題／徒步與直升機、BLE搜尋方案、Gazebo與室內分階段方法／數據／小結、NABCDR與Value Creation。未知結果41格留白；既有四Anchor、環境RSSI與合成延遲分開。
- 本輪未修改其他負責人核心／Gazebo檔案或部署；保留既有未提交內容，新增需求主軸與報告入口，進度新增獨立任務，不將既有實驗狀態改為完成。
- 交接：`docs/handoffs/CDX-FINAL-SAR-DECK.md`；逐頁內容與待補：`docs/report/final-presentation-20261208.md`／同名JSON；TEST-058。

2026-11-28 最新協作：AG-005 已交付並驗收，比較11案／完整非browser167案通過；TEST-042／043新增A05／A06刷入與各別BLE驗證完成。使用者決定全部位置重新設定、下次實測，本輪不更新RPi配置或繼續要求接線。品質改善建議見[roadmap](../design/localization-quality-roadmap.md)，尚未部署；下列舊項目保留歷程。分工見[six-anchor-plan.md](six-anchor-plan.md)。

以下是可交接的任務規劃，不代表另一工具已開始執行。

最新：AG-002 的本機交付 `28d61d6dd4e82002d53e17a4119c54aba061c679` 已找到並匯入專用 ref 待審；AG-001 已由官方 CLI 自動派工。實際執行狀態以 bridge status 與交接為準，不再要求使用者代貼。

## CDX-AUTO-REVIEW — Antigravity 變更後自動審查

- 使用者指定：兩工具使用同一專題資料夾。
- 狀態：已建立本聊天 ACTIVE heartbeat（`ble-antigravity`），每 5 分鐘檢查；指紋穩定後自動審查與測試，規則見 `auto-review.md`。
- 偵測：已追蹤檔案與未忽略新檔；新增／修改／刪除、未提交變更皆涵蓋。共用 checkout 依內容而非作者推測判斷。
- 寫檔：開發中唯讀審查，交接最後標記 ready_for_review 後再修正與整合。審查途中變更保留新版待審。
- 證據：TEST-014；排程工具回傳建立 ACTIVE、view 可檢視；實際後續排程觸發仍須依第一筆執行紀錄確認。

## CDX-SETTINGS — 本地座標設定介面

- 負責：Codex。
- 狀態：本地實作／API／桌面操作已驗證；RPi 新版部署 blocked（SSH connect 逾時，尚未傳檔）。
- 範圍：Anchor Local／WGS84、場地範圍、天線高度、WGS84 原點／旋轉角、預覽與持久保存。
- 契約：`docs/design/site-settings.md`。
- 驗收：非法值與過期版本不改檔；雲端設定不被覆寫；成功保存後開始新巡查，舊紀錄可追溯；公開頁不提供遠端修改。
- 程式交接基準：`9225d6be262071ab8ad31d6fb1f8b76526a5b04e`（啟動前回報 checkout 完整 SHA）；驗證見 TEST-011／TEST-012／TEST-013。Antigravity 只在指定新增測試檔驗證，不改相同核心檔案。

## AG-001 — 座標設定獨立驗證

- 負責：Antigravity；狀態：自動交付 291f0d1 已完成 Codex 審查／accept；80 個獨立 API 案例重跑通過，四項發現已修正，browser／現場限制見審查報告。
- 前置：CDX-SETTINGS 交付可驗證版本（本次已完成本地驗證，見 `docs/handoffs/CDX-SETTINGS.md`；接手時回報完整 SHA）。
- 可新增：`tests/test_settings_independent.py`、`docs/handoffs/AG-001-result.md`，必要時新增 `tests/browser/` 的可重現案例。
- 只讀：核心、設定 API、既有前端程式。
- 逐項驗證：Local 儲存與重新載入、WGS84 含旋轉角、欄位空白／NaN／越界、Anchor 共線、過期 revision、雙頁面衝突、取消不改檔、預覽不改檔、保存失敗仍維持舊狀態、公開端不可修改、手機／鍵盤操作。
- 完成：提供預期／實際、執行命令與結果、失敗重現及證據；若全通過也寫清楚未測環境。
- 合併：Codex 審查、重跑後決定，不直接推 main 或部署 RPi。

## AG-002 — 報告四層圖與公式對照

- 負責：Antigravity；狀態：交付 28d61d6 已完成 Codex 文件整合審查與 accept，見 docs/reviews/2026-11-26-AG-002-codex.md。
- 可修改：`docs/report/diagrams/`、新增 `docs/report/diagram-review.md` 與 `docs/handoffs/AG-002-result.md`。
- 只讀核對：`docs/report/methods.md`、定位／座標程式、需求與測試紀錄。
- 驗收：四層圖一致、每條連線有資料／協定語意、現有與待部署標示一致；逐式檢查符號、單位、旋轉方向、殘差與真實誤差的區別。
- 完成：圖檔、圖說、修正清單；沒有實測資料的圖表保留空位，不代填數字。

## AG-003 — 實驗彙整工具開發（AG-001／AG-002 後）

- 負責：Antigravity 開發，Codex 審查；狀態：AG-001／AG-002 均 accept，已自動交付 febfb3e；Codex 修正三項發現後 21 個彙整／149 個非 browser 測試通過，接受範圍為離線工具，無新實測。
- 可新增：`scripts/summarize-experiments.py`、`tests/test_experiment_summary.py`、`docs/report/experiments-template.csv`、`docs/handoffs/AG-003-result.md`。既有定位核心、評估腳本與原始資料維持只讀。
- 輸入：既有評估 JSON，加上明確填寫的實驗 metadata（來源、場地、版本、run_id、應評估時點／應盤點集合、缺測原因）。
- 輸出：可比較的實驗表，列有效樣本、MAE／RMSE／P50／P95、定位成功率、盤點召回率及限制；若沒有分母／應盤點集合，輸出未提供，不猜測。
- 驗收：合成 fixture 可獨立手算；分母為零、缺值、混合來源／不同版本標示正確；不將未量測延遲填成一秒，不重複計分舊位置；紀錄來源可追溯。
- 邊界：此任務補足目前實驗彙整缺口，不代表已新增任何實機結果；欄位與 `methods.md` 定義衝突時列勘誤交 Codex 協調。

## CDX-CLOUD — AWS 登入後部署與整合

- 負責：Codex；狀態：verified（限 AWS Sydney 部署與合成 TLS→WSS 通路；CI 45974522232 及 Pages 已成功，公開登入入口已查核；RPi／BLE 尚未接入）。
- 已排除：CloudShell 失敗改官方 CLI 暫時登入；本帳號僅支援 ap-southeast-2，詳見 TEST-027／ISSUE-017。RPi 裝置憑證已產生，尚未傳至 RPi。
- 驗收：Free Plan 狀態核對、IoT／Cognito 部署、登入唯讀、RPi 發布與斷線恢復實測、0 元現金支出限制。

## HW-001 — 六個 XIAO 刷機與場地量測

- 負責：使用者接線／標記，Codex 執行刷機與查核。
- 狀態：in_progress；2026-11-27 A01–A04、T01、T02 六塊皆已刷機、Windows BLE 各別收到並成功解碼；RPi SSH／HTTP 仍 timeout，收包及校正／定位尚未完成（TEST-021–026，交接 HW-001-flashing.md）。
- 最新排程：使用者指定同時通電實驗待處理，先完成 AWS；不自動要求接線或開始實體收包。
- 2026-11-28 更新：使用者要求準備實測。已建立 docs/testing/physical-checklist.md、座標量測空表與只讀收包檢查器；目前舊位址 SSH／HTTP 逾時，待確認目前 IP 與通電。尚未開始六塊同收或定位。
- 驗收：每個 ID 對應實體標籤、RPi 實際收到封包、Anchor 座標與天線高度實測、校正樣本完整。

## SIM-001 — Gazebo 觀測串接

- 負責：Gazebo 組員；Codex 整合。
- 狀態：等待外部交付，未掌握組員內部進度。
- 交付：程式版本、schema v1.0 觀測 JSONL、獨立真值、模擬時間對牆鐘方法、操作說明。
- 驗收：同一核心完成兩階段定位；真值未進入求解器；保留模擬場景、噪聲／漏收設定與誤差報告。
- 2026-12-03 需求更新：戶外模擬以帶誤差 GNSS／飛控位置直接提供掃描器位置，移除 Anchor 反算階段；既有室內實驗保留。新介面／定位路徑尚待實作。23 頁組員討論簡報與 PDF、計算例及分工見 `docs/handoffs/SIM-GNSS-discussion.md`，不得把文件交付當成模擬完成。
- 同日實際導入更新：使用者回報組員兩個模型完成但僅在程式內。Codex 新增獨立離線 `gnss_target.py`、recorder、求解／評分／可攜範例，15 個受影響測試通過；簡報重寫18頁操作版與原生PPTX，交付在 `deliverables/02_簡報與交接/GNSS_BLE_模擬導入操作版_20261203/`。組員先加兩個記錄呼叫，交出 run01 三檔與模型參數；Codex核對後接正式服務。原API與RPi未改，實際Gazebo資料仍待驗。
- 較新來源取代上一行的模型假設：已讀組員四頁PDF，確認其採移動牛隻與格點貝氏濾波。固定Target原型僅供對照，不要求組員照搬。下一步先取得完整版／定位與BLE程式／觀測與後驗樣本，保留原定位器，核對格子機率輸出契約；審查見 `docs/reviews/2026-12-03-member-grid-bayes-summary.md`。尚未核對實際公式或重現組員測試。

## CDX-REPORT — 實驗、報告與展示整合

- 負責：Codex 統整，Antigravity 圖表與勘誤，使用者／組員提供實測。
- 狀態：方法與架構草稿製作中；最終結果待 HW-001、SIM-001、CDX-CLOUD。
- 時程：12/10 主要功能、12/17 整合、12/24 展示／繳交。

## AG-004 — Gazebo 組員整合交接簡報

- 使用者指定 Antigravity 製作、Codex 驗收後交付；已由官方 CLI 自動交付 f7430b2；Codex 修訂後 TEST-028 通過，22 頁逐頁 QA 與 PowerPoint 匯出完成。此為交接教材完成，SIM-001 尚待組員資料。
- 範圍：22 頁繁體中文工程交接，含資料契約、時鐘／座標、RSSI 公式、可執行接入命令、真值評估、正常／異常測試、分工與交付清單。
- Antigravity 交付 slides JSON、操作指南與 handoff；Codex 逐項核對實作、執行必要命令、建立可編輯簡報並逐頁渲染驗收。
- 允許檔案見 queue/AG-004.json；禁止編造 Gazebo／實體／RPi 已串接。六塊同時通電實驗依使用者指示待辦。
- 2026-11-28 使用者回饋難理解，由 Codex 直接重寫同一份簡報：前 12 頁白話分工與開工、後 8 頁技術附錄。入口為 docs/handoffs/AG-004-start-here.md；原 22 頁工程版資料保留，未覆寫 Antigravity 原交付。新內容與版型保存為 AG-004-readable-*。

## HW-002 — RPi 同收與新版部署（2026-11-28）

- TEST-030：復連、原主機金鑰相符，60 秒六 ID 全收、66 批真實觀測。
- TEST-031：保留設定後部署 8aab2aa；重啟後全收，RPi 座標欄位／預覽可用，未保存示例值。
- 交接 docs/handoffs/HW-002-reception.md；位置、校正、斷電與 AWS physical 待驗。

## HW-003 — 量測與多距離校正

- 使用者已在網頁保存四 Anchor 與設備高度；RPi 高度 0.90 m 已套用，XY 真值分離。
- TEST-032：單點靜態未校正基準完成；TEST-033：第二點 (1.5,0,0.9) 已收；TEST-034 第三點 (2.3,3.7,0.78) 已收。A01 不合理參數被拒，第四點待到位，尚未套用 RSSI 校正。
- 不以訓練點重算精度當獨立改善；正式成功率需事先定義評估格點；T02 斷電仍待執行。

- HW-003 最新：TEST-037 完整移動路徑 176 批觀測比較，候選 T01 有效位置 156→19，因此拒絕候選並只回退 RSSI 參數；保留實測座標、最新已知高度 0.60 m 與全部資料。TEST-038 同一巡查 T02 斷電／復電及盤點去重通過；TEST-039 Anchor 不足保護通過，復電結果見 HW-003／test-log 最新紀錄。整體定位精度仍待改善，RPi physical 上雲未完成。

## AG-005 — 四／六 Anchor 公平比較

- 負責：Antigravity，Codex 執行測試、審查與整合；交付6cbd3d4，審查見 reviews/2026-11-28-AG-005-codex.md（位於docs）。離線工具驗收完成，不代表六Anchor實機精度通過。
- 只可新增 scripts/compare-anchor-subsets.py、tests/test_anchor_comparison.py、docs/testing/six-anchor-experiment.md、docs/handoffs/AG-005-result.md；完整規格見 queue/AG-005.json。
- 相同原始資料、模型、濾波及冷啟動，只改 Anchor 子集；保留 Target 觀測。拒絕缺 A05／A06 的資料冒充六 Anchor，真值只供評估。
- 同時輸出各組有效數、MAE／RMSE／P50／P95，以及共同有效時間比較；正式成功率缺預定分母則未提供。合成測試不冒充實機改善。
- Codex 負責韌體、刷機與CI，兩塊已刷入／各別解碼通過；新位置全待量測，目前RPi設定未改。加權／選點／追蹤提案另案，與四／六Anchor比較分開驗證。

## CDX-RSSI-DENOISING — 固定設備 RSSI 降噪比較（2026-12-03）

- 負責Codex；verified限32組離線比較、凍結後新180秒靜止資料與獨立模組／回歸，部署pending。
- median9對66位址std中位數較現行下降27.13%，合成無噪階躍延遲4秒。52相關案／271非browser案通過；非動態定位精度驗收。
- 協議testing/rssi-denoising.md、報告report/rssi-denoising-experiment.md（皆相對docs）；交接handoffs/CDX-RSSI-DENOISING.md。engine／config／Gazebo／RPi設定未改。

## CDX-RSSI-CASCADE — 多階段濾波（2026-12-03）

- Codex負責新增獨立串接模組／benchmark／測試，verified限42組比較、凍結三延遲門檻後新180秒RSSI觀察與回歸；無服務部署。
- 完整結果含改善不足與延遲代價見report/rssi-cascade-experiment.md、TEST-054；相關101案、非browser320案通過，舊凍結與原資料保留。
- 交接handoffs/CDX-RSSI-CASCADE.md；後續以真值驗證移動掃描器精度／延遲再整合，不修改其他品質／Gazebo負責範圍。

## CDX-RSSI-BASELINE — 靜止基準封存（2026-12-03）

- Codex verified限資料封存及完整性檢查，TEST-055；三段180秒／111103回呼、固定六pipeline與未執行移動範本，保存於本地deliverables。
- 索引testing/rssi-baseline-index.md、交接handoffs/CDX-RSSI-BASELINE.md（相對docs）；未開始移動測試、未部署或更動RPi。

### SIM-001 最新交付更新（2026-12-05）

收到程式ZIP四檔與三張圖，新版已明示固定牛隻／同步且不斷線GNSS，使用支持點／WLS／共識／偏差估計；取代上一份摘要對「本次版本」的移動牛隻Bayes假設，舊版紀錄保留。TEST-056隔離檢查揭露確認與繪圖問題，完整模擬尚缺核心依賴及CSV。組員補最小可重現包、修正與凍結後新seeds驗證；Codex先核對T01，再決定正式輸出整合。審查見 `docs/reviews/2026-12-05-member-online-ls.md`，交付本地 `deliverables/05_組員資料/組員程式審查_20261205/`。

## CDX-RSSI-VISUAL-REPORT — 四頁實測圖表摘要（2026-12-07）

- Codex verified限報告：成果總覽、六流程同段實測、合成延遲取捨、後續移動比對；TEST-057逐頁PDF／CJK／CSV數字驗證通過。
- 本地deliverables/01_成果摘要/RSSI_靜止實測_圖表報告_20261207/含PDF／PNG／CSV；入口report/rssi-visual-report.md，交接handoffs/CDX-RSSI-VISUAL-REPORT.md（相對docs）。沒有新掃描／移動測試或部署。

### HW-001／HW-003 新場地基準（2026-12-09）

TEST-061：六Anchor新量測配置與RPi高度1m已備份套用；RPi固定(1.1,1.0,1.0)錄180秒，原始回呼、服務觀測／狀態與真值獨立保存。六ID全收，但有效69／快照178、有效RMSE5.177m，精度待改善；不以單點調模型、不放寬門檻。後續先核對實體ID／朝向與多點校正／新保留點，Target真值待提供。本地交付六Anchor靜態測試_20261209；資料已看，不再充當未見驗證集。

### HW-006／RSSI靜態優化最新（2026-12-09）

TEST-062：T02真值可分析前輪，T01新真值只用新輪；新180秒2273專題回呼與8ID全收。12/03固定六pipeline回放：M9＋EMA(.25)使Anchor std中位下降39.8%，但RPi RMSE5.061→5.413m、共同時點也惡化，故正式定位部署拒絕，M3＋EMA(.65)保留。102相關測試及CSV/hash驗證通過；報告report/rssi-static-optimization-20261209.md、交接handoffs/HW-006-static-rssi-20261209.md（相對docs）。原始資料／失敗結果保留，多點校正與新位置驗證待現場操作。

### HW-001 A03方向確認（2026-12-10）

TEST-063兩段180秒同RPi位置驗證完成，A03 RSSI變化可重現但RMSE／波動未一致改善，未改濾波／模型／設定或將天線標記精度通過。使用者確認A01未動，訊號變化原因未查明。建議固定現方向後多距離校正，下一點約(2.50,3.50,1.00)m待實測XYZ，尚未開始換點；報告report/a03-orientation-20261210.md，原始資料與完整限制保留。

### HW-001多點校正（2026-12-10）

TEST-064第二點(2.3,3.35,1.0)、TEST-065第三點(2.7,0.45,0.78)皆完成180秒原始資料，原模型各179快照全無效，未以0RMSE掩蓋。只更新已知高度0.78m；A01/A02/T01候選未驗證、A03擬合拒絕、其餘四ID距離跨度不足。第四點靠A04待使用者實測XYZ，候選凍結後仍需另收保留點。交付本地deliverables/03_實驗資料/多點校正_20261210，原模型與所有失敗紀錄保留。

### RADIO-CAL-20261210 — 凍結模型獨立驗證

TEST-067第一新點(1.65,2.35,1.0)已完成：同179批，原六Anchor3有效／3.297m，校正五Anchor128有效／2.372m；共同僅3點，不宣稱全場精度。A05僅在離線候選排除，實機仍原六Anchor／八設備全收。第二新點(0.6,1.02,1.0)沿用同freeze驗證中；不調參或部署，正式接入須保留Target觀測，不將評分用Anchor-only輸入當盤點流程。

### RADIO-CAL-20261210實驗整合完成（TEST-068–070）

四校正點→兩新點→可回退RPi最小補丁→原位新180秒確認完成。五Anchor校正保留點RMSE2.372／3.529m，導入後同新資料3.821m（原模型9.060m），有效數與無效數完整保留。330回歸與兩backend各358批等價、原凍結環境重現通過；A05仍收訊／顯示座標、兩Target盤點2。未把本機其他未完成品質原型整包部署，未推GitHub／改AWS／韌體。交接HW-007、報告report/radio-calibration-20261210.md，完整本地交付RSSI校正導入與驗證_20261210；精度／移動Target仍待後續。

LOC-QUALITY的舊審查額度阻塞已非當前阻塞：本次全非browser330案通過；來源快照重播／AG-006整體驗收與實際品質方案驗證仍待，旗標未啟用。不要把selector實驗部署混作全品質方案已部署。

### CDX-DAY-SUMMARY-20261210 — 當日成果摘要

Codex已整理TEST-063–070為四頁PDF及PNG／CSV，見deliverables/01_成果摘要/實驗成果摘要_20261210。TEST-071完成日期、來源hash、圖文與封裝核對；不新增採樣或將精度／干擾推論標記通過。

### HW-008 — XIAO USB移動接收器首版

Codex已完成S01韌體、serial來源與現有服務接入；TEST-072之343 Python／3 JS／前端建置及S01、A01編譯通過。詳handoffs/HW-008-xiao-scanner.md；implementation=done，deployment=pending、physical_validation=pending。指定改作S01的板子後再刷機核對，不自動改動現有RPi配置或沿用RPi校正模型宣稱精度。

### CDX-DELIVERABLES — 成果分類與存放規則（2026-12-10）

五類分類、入口、檔案清單／搬移對照、docs/deliverable-storage.md與檢查器已完成；TEST-074核對606檔hash與入口連結。22個現行引用與正式部署工具預設已更新。占用的成果摘要原資料夾及系統架構PPT待關閉後收尾，分類副本可讀；不啟動其他開發／部署。

### HW-008 教室比較更新（2026-12-10）

TEST-075：原T02刷S01、USB隔離驗證完成，正式服務未切。使用者確認其他專題板沒上電，改做靜止假設的環境比較。TEST-076完成3×120秒同步記錄、匿名分析與兩頁PDF，XIAO/RPi std比值中位0.41/0.37/0.37；不當成螢幕干擾或定位精度證明。原始幀／失敗先導／備份保留本地。測後一般S01回應正常，RPi仍ble，後續實體Target校正與正式USB部署待驗。

### HW-009 — 正式XIAO與RPi BLE備援（2026-12-10）

使用者已明確批准先部署、定位後測。TEST-077完成serial→ble→serial實際切換、15份健康狀態及本機HTTP；正式S01、BLE備援可手動切回，原unit／設定／歷史保留。詳handoffs/HW-009-xiao-production.md。S01校正、實際天線高度與七板BLE盤點／定位仍待上電測試。

### MARKER-DEMO — 兩列三桌12個已知掃描點

使用者規劃以貼紙座標取代Anchor反算，並提供locate_targets.zip。TEST-078完成規劃／原碼核對／3個合成函式探測與圖、12貼紙及CSV範本。規劃驗收完成，實作todo：點位／停留UI與RSSI轉接、每設備幾何、MAP熱圖／候選區域、校正真值隔離及實體驗收。Codex負責整合，原正式serial服務與BLE備援保留；未新派工或重啟Antigravity排程。詳design/classroom-marker-demo.md。


## SIM-WEB-REPLAY — Gazebo結果轉Web回放（2026-12-10）

Codex依使用者指示交付離線轉換器、組員操作說明與可攜範例，TEST-079通過。implementation=done；Gazebo實際資料驗收=pending；公開站／RPi／AWS部署未執行。組員輸出metadata.json與snapshots.jsonl，另保留原始觀測、獨立真值與版本。詳handoffs/Gazebo-Web操作說明.md及SIM-WEB-REPLAY.md；不取代SIM-001整體驗收、不派工或改組員模型。

### MARKER-DEMO 更新：首版部署及v0.3回饋（2026-12-10）

TEST-080／081已完成首版獨立marker UI／解算／匯出及RPi部署，原serial、ble可回切。最新三點回饋在本地v0.3完成雙頁共用USB、其他BLE匿名顯示與5–10秒／穩定判斷；TEST-082相容性55案、6JS及build通過。browser／韌體編譯及部署受核准審查額度／沙箱限制，ISSUE-052；RPi仍首版30秒，不把新版當上線。未動Antigravity暫停排程。詳HW-010與deliverables/04_程式與部署/教室12點貼紙Demo_20261210_v0.3。

### MARKER-DEMO v0.3已上線（2026-12-10）

TEST-083／084：完整388回歸、S01編譯、新版真實browser通過後，備份現有S01／RPi並最小更新；正式v0.3預設10秒、5秒／自動可選，兩頁共用USB，其他BLE實收及開關成功、最後關閉。三來源備援切換通過。ISSUE-052已排除；12點現場採樣與精度待驗，未啟用雲端／改Antigravity排程。

### MARKER-OTHER-BLE：非專題設備12點定位（2026-12-10）

使用者授權以教室皆靜止為假設，Codex完成v0.4核心／UI／同表區域／匯出／跨重啟匿名ID，TEST-085通過。implementation=done、deployment=pending：TEST-086兩個既知RPi IP皆逾時，未傳檔。不得把v0.3已上線或合成browser當v0.4實體部署通過。交接HW-011；不改雲端或Antigravity排程。

### SAR-UI：山難搜救視覺與用詞（2026-12-11）

Codex已完成兩頁統一品牌／主題、訊號目標詞彙、研究原型與來源標籤，保留現有設定／採樣／回放控制。TEST-087：6JS／build／19後端相關／真實Chromium12點及桌機手機主頁通過；RPi離線未部署，不啟動Antigravity或AWS變更。交接HW-012。

### GITHUB-SYNC：公開修改與Pages同步（2026-12-11）

使用者要求修改同步發布，runbook已記 standing規則。91064a1同步120檔公開來源／文件／UI，37c869d修CI順序；TEST-088：396 Linux／6JS／build／Pages、8發射器韌體及5公開資產HTTP／SHA通過。GitHub版已更新；SAR-UI與其他BLE程式在GitHub可閱，RPi v0.4實機部署仍因ISSUE-053待連線。原始實驗／憑證與課程附件保持本地；無AWS或RPi改動。

### SHOWCASE-INTERACTIVE：無RPi雙展示（2026-12-11）

使用者指定unslop＋重構Gazebo／教室兩部分；Codex完成共用工作台、純JS格點模型／已知航位合成、12點非XIAO互動、真值隔離、匯出／重載與原operations保留。TEST-089：397完整Python／15JS／build與真實browser通過；TEST-090待GitHub推送後核CI與公開內容。RPi／AWS／Antigravity不變。


### SHOWCASE-TERRAIN：3D圖資與多目標（2026-12-11）

Codex整合前端／數值轉接／組員公開衍生檔；未改組員Gazebo工程。TEST-091完整398Python、19JS、聯網3D與離線備援通過。R46與HW-014定義範圍、公式及限制；公開發布已由run27及正式網站驗收（1dd23d7）。實體與雲端不變，不恢復Antigravity排程。


### SHOWCASE-DEFAULTS：預設回放／地理資訊優先（2026-12-11）

Codex依R47整合，基準dba9614；TEST-092：399Python／20JS／build及聯網2D、失敗／競態browser通過，GitHub run30與正式網站已通過（857ac9f）。不改原Gazebo定位器／RPi／AWS或Antigravity排程。


### SIM-MOVING-CONTRACT：組員移動目標範圍交接（2026-12-11）

Codex完成說明／公式、reference primitives、raw與Web擴充、轉換／驗證、原生橢圓與合成fixture；TEST-093本地416Python／23JS／browser通過，GitHub run34／正式網站與v0.2隔離交接已通過。詳HW-016及Gazebo-移動目標定位範圍修改說明。組員負責實際動態定位器、原始封包／真值及新回放，未自動派工或重啟Antigravity。
