# 共用介面 v1.0

2026-12-10已實作獨立 `marker` 模式：`/api/marker/*` 使用 surveyed-marker 實體觀測路徑，掃描XYZ是量測輸入；發射器XY真值仍獨立。原v1.0觀測契約不放寬，GNSS離線入口仍限simulation。設定是 `marker-demo-settings-v1`，點位為 `id,x_m,y_m,z_m`；匯出維持組員 `points.csv(point,x_m,y_m,z_m)` 與 `Pxx/rssi.csv(timestamp,device_id,rssi_dbm)`。詳[操作及契約](handoffs/HW-010-marker-demo.md)。

`GET /api/bootstrap` 在本地提供控制token；所有變更及匯出帶 `X-Control-Token`，拒絕異Origin。設定POST要求settings、expected_revision、session_id；採樣POST要求action=start、point_id、session_id（中止為action=abort）；新輪次POST要求action=new、session_id；解算POST要求session_id、data_revision。過期操作409，非法／真值欄位400。唯讀state及results不要求token；採樣中不能保存、換輪、解算或匯出。服務重啟將未完成visit標interrupted，保留檔案但不解算。

只接受當前S01的physical觀測，序號、時間須遞增，時鐘偏差不超過2秒；採樣期之外不指定貼紙。預設30秒，前5秒／末2秒排除；有效RSSI先每秒取中位數，再每貼紙等權平均，每設備每點至少10個實收秒格。至少6個幾何合格點及已知高度才解XY；A字頭同樣視為未知發射器，不使用舊Anchor XY。結果 `surveyed-marker-estimates-v1` 提供MAP、原組員加權平均／徑向RMS與候選格點集合，附設定／資料／實作hash；不是實驗涵蓋率保證。

2026-12-03 GNSS 支線補充：舊 HTTP／schema v1.0 以下語意不變。已另提供離線 `gnss-ble-recording-v1` 的 CSV 轉接範例，詳見 `docs/handoffs/GNSS-BLE-integration.md`；輸入為 GNSS／融合位置及 BLE 觀測，明標 ENU、同模擬時鐘與位置來源，真值另檔。這不是放寬舊 `/api/observations` 接受 XY；正式 GNSS 服務／網頁支線尚待接入。離線結果也不是既有 replay 格式。

此文件交給 Gazebo 組員；模擬場景、飛控與 RSSI 觀測模型由組員實作。專題內的 `SyntheticSource` 僅是數學測試來源，不能當成 Gazebo 已驗證。

## 觀測輸入

JSON Schema：`src/contracts/observation.schema.json`。每批只含 RSSI、ID、時間及可選的掃描器已知高度，不接受掃描器 XY 位置、Target 座標或真值。

```json
{
  "schema_version":"1.0",
  "timestamp":1795651200.0,
  "source":"simulation",
  "scanner_id":"RPi01",
  "sequence":0,
  "scanner_height_m":1.2,
  "observations":[
    {"device_id":"A01","rssi_dbm":-70.5,"rssi_at_1m_dbm":-59},
    {"device_id":"T01","rssi_dbm":-65.2,"rssi_at_1m_dbm":-59}
  ]
}
```

- `timestamp`：Unix UTC 秒，可含小數；即時 API 要求距伺服器 UTC 30 秒內。模擬時間需映射至牆鐘時間，保留原始模擬時間於評估檔。
- `sequence`：同任務內遞增，不得重複或倒序；重開模擬且序號歸零時，先開始新巡查。
- 同一批每個設備只一筆，沒有收到的設備省略；空批次合法。
- RSSI 單位 dBm。`rssi_at_1m_dbm` 是一公尺接收訊號校正值，不是射頻發射功率。
- 設備的場地設定若有專屬校正值，優先使用該值，其次封包參考值，最後使用全域參考值。
- Anchor／Target 角色由場地名單決定；初始 A01–A04／T01–T02。新增設備需同步韌體 ID 與名單。
- `scanner_height_m` 是同 Local 框架的已知天線高度，可由固定配置或獨立高度來源提供，不得夾帶真值 XY。

## 即時接入

1. 設定環境變數 `BLE_INGEST_TOKEN`（自選長隨機值，勿放網址、公開檔案或聊天）。
2. 啟動 `ble-inventory serve --mode external --host 0.0.0.0 --config config/site.local.json`。
3. 向 `/api/observations` POST JSON，Header 為 `Authorization: Bearer <token>`。
4. 每批回應 `{"accepted":true}`。停止任務時為 false；無效、重複、倒序或過時資料回傳 400。

`scripts/send-observations.py tests/fixtures/observations.jsonl` 可驗證連線；它是檔案送出器，不是 Gazebo 模型。跨主機需先完成 RPi 網路及防火牆設定；本地 HTTP 介面只供可信任實驗區域網路，公共網路觀看使用 AWS 的加密通道。

## 真值與評估

真值另存檔，例如 `tests/fixtures/truth.jsonl`，由時間對齊後計算估計誤差。真值不能送進上述 API；`additionalProperties:false` 與程式驗證會拒絕未知欄位。

## BLE 廣播封包

原型 Manufacturer ID `0xFFFF`（實驗用途，非已分配廠商 ID）。其後 9 bytes，little-endian：

| 欄位 | 大小 | 值 |
| --- | --- | --- |
| magic | 2 | ASCII BI |
| version | 1 | 1 |
| role | 1 | 1=Anchor，2=Target |
| ordinal | 2 | 1–999，產生 A01／T01 等 ID |
| rssi_at_1m | 1 signed | 初值 -59，需實測校正 |
| sequence | 2 | 首版 0，接收器不以此去重 |

韌體共用程式，PlatformIO environment 決定角色和 ordinal。預設 500 ms 廣播、+3 dBm 發射功率，無連線、無 Scan Response；發射功率與校正 RSSI 各自管理。

## 狀態輸出與回放

- `/api/state`／`/api/ws`：完整目前狀態，含來源、任務、計數、設備、品質、最後有效位置與場地框架。
- AWS：每秒最新狀態，省略重複的完整航跡；瀏覽器累積目前連線期間的航跡，不提供登入前的雲端歷史。
- `/api/export`：`kind=ble-inventory-replay` 的 JSON；`?format=csv` 為結果表。
- 完整原始觀測另存在 `data/raw/<run_id>/observations.jsonl`，不是從估計結果逆推。
- 新開公開頁面在下一筆每秒狀態取得當前畫面；尚無資料或逾 10 秒未收時明確提示。
# 2026-12-10：Anchor定位開關（不改觀測v1.0）

場地設定的Anchor可選 `positioning_enabled: true|false`，未提供預設true；Target不得使用此欄位，數字／字串不當成布林值。顯式開關須留下至少三個幾何非共線且條件合理的Anchor。此設定僅決定掃描器定位求解可用名單，實際參與仍受新鮮度及測距有效性限制。

停用定位的Anchor仍接收／保存完整BLE觀測、RSSI、已知座標與可見狀態，不改角色，也不影響Target盤點。`devices[].positioning_enabled`回報Anchor設定，`scanner.positioning_anchor_ids`回報設定名單（不是當下收訊數）。BLE／Gazebo觀測schema v1.0不新增此欄位；它屬場地設定而非封包輸入。網頁座標保存會保留此設定。


## Gazebo結果回放支線（2026-12-10）

新增獨立離線gazebo-web-recording-v1：metadata.json＋snapshots.jsonl轉ble-inventory-replay。保留組員定位器；接收GNSS／融合掃描器位置與Target估計，不讀真值、不經舊RSSI API、不重新求解。完整欄位、模擬時鐘／UTC映射、完整名單／TTL與來源標示見[組員操作說明](handoffs/Gazebo-Web操作說明.md)。本地合成接線與Web驗證完成，實際Gazebo／AWS即時待驗；不變更觀測v1.0。

### v0.3增補（TEST-083／084已部署）

`/legacy/`保留舊頁，`/legacy/api/*`維持舊契約；單個USB接收器分流專題觀測，貼紙解算不讀舊Anchor XY。`POST /api/marker/visibility`要求控制token、同Origin、精確JSON `{enabled: boolean}`；控制環境BLE顯示與ALL掃描，設定／採樣真值界線不變。state另含other_ble_enabled／supported及獨立other_ble清單，匿名BLE_*不是v1觀測ID。已知高度／固定身分未確認的環境設備不定位。

marker設定新增sampling_mode=fixed|auto、min_valid_seconds、stable_window_s、stable_std_db、stable_drift_db、stable_fraction；舊首版設定載入時補預設，仍保留其原duration／settle／tail，不偷偷改已保存的實驗參數。新預設10秒／安定1秒／尾0秒／至少4個實收秒格。auto最少5秒、依各設備近窗實收中位RSSI的std與前後漂移判斷，到duration上限保留未穩定狀態，缺測不補值。v0.3已部署，過程見TEST-082–084。

v0.3狀態更新：TEST-083／084已完成驗收／部署；以上「待部署」是先前階段紀錄。其他BLE是旁路顯示與分段原始證據，專題v1觀測及XY真值隔離不變。

### v0.4其他BLE定位（本地通過、尚未部署）

marker設定新增other_ble_static_assumed（本次授權假設預設true）、other_ble_height_m（預設工程假設1m），beacon_heights_m允許BLE_加12個十六進位匿名ID的高度覆寫，仍不接受發射器XY。舊設定補欄位，不改原座標／採樣時間，設定revision變更用新輪次保留舊資料。

開關開啟時，停留visit記錄include_environment、開始時的stability_ids；後者包含專題設備與當時可見其他BLE，不讓後來路過／新ID無限制改變自動結束分母。採樣／計算中切換其他BLE回409。環境事件按接收及事件時間共同判斷eligible，與專題RSSI存同visit合法分段；每點每設備實收秒格達門檻、至少6個幾何合格點後用同一profile RSSI求解。結果增加kind、height_source、static_assumed與other_ble_assumptions；原盤點API分母不含BLE_*。

config/private/ble-id-salt.bin維持同地址跨重啟匿名ID；salt不匯出。不同地址不合併；每輪最多128個其他BLE，非實體設備數保證。結果／session及匯出CSV可含BLE_*，舊v1 AT觀測契約未放寬。舊旁路只有RSSI原始檔不自動視為已驗證有效採樣。

### GitHub瀏覽器展示支線（2026-12-11）

獨立classroom-simulation-recording-v1，source=simulation、origin=browser-synthetic，含settings、合成points、visits／records、estimates與truth_used_by_solver=false；不接受或改標physical。真值只在生成／評估層，JSON預設不含真值。兩筆新觀測／模擬秒，前1秒排除，每點每設備≥4實收秒格、≥6個不同非退化位置才解。

本地保存sar-classroom-simulation-v1包含version、設定、visit與RNG狀態；重載中的sampling變interrupted。重採取最新完成visit，不給重採點額外權重。上限120visits／50000records；拒絕physical記錄、壞欄位值及不合設定。此格式不是原RPi或Gazebo錄製的替代。

飛行合成支線以已知模擬航位解算，不反算Anchor。Gazebo匯入限simulation且input_mode=gazebo-results、provenance.origin=gazebo|synthetic的標準回放；保留原演算法位置，缺區域不補造。舊一般回放／現場控制移至operations.html，實體API不變。


### R46：地圖與快照RSSI補充分析

web/public/replays/team-chiayi.json是附件的公開展示衍生檔：340影格，6個原目標，保留所有時間、位置／WGS84、RSSI、last_seen、quality與visible；移除敘述及重複版本字串，保留link_prior並記原檔SHA256。原附件留本地忽略位置。scripts/prepare-team-showcase.py可重現。

匯入位置保持原值。snapshot_rssi_static_model是另外的範圍來源：最多24筆／近60秒，僅visible且last_seen距影格0–2.5秒的新接收；同last_seen不重複計算，以該影格scanner座標近似接收位置。須有link_prior.n／sigma、原位置有效且≥6個非退化位置；高度取原位置，格點1m，90%模型權重。缺樣、共線、過期、缺prior時不產生補充範圍。模型MAP另放range_estimate，絕不取代原estimate。快照不是完整封包、時間對準近似，移動目標違反靜止假設，不能當原定位器誤差圈。匯入cache上限96影格。

WGS84優先用記錄的position.wgs84；範圍邊界／缺地理座標則用與coordinates.py同慣例的WGS84 ENU→ECEF反算及rotation_deg。無有效georeference只保留Local圖，不替匯入檔編造原點。合成示範原點明標展示對準。3D為真實DEM、倍率1×；航線與目標標記投影於地表，不是飛行高度的3D重建。


### R47展示選擇規則

資料預設team，選項synthetic／imported分開；重新開始保留選項與原紀錄，網頁重載預設team。下載以遞增請求編號辨識最新選擇，過期回覆不改畫面；下載失敗保持錯誤，無自動合成替代。補充分析是獨立靜止假設模型，UI預設false。

preferredCoordinates先驗有限且合法的position.wgs84（緯±90、經±180，0合法），再用有限Local XY。地圖positionLngLat優先原WGS84，缺少時僅能用有效場地地理原點換算；兩者皆無才Local網格。geographicBounds可由實際WGS84位置定界，無須編造georeference。資料原position不變。三種視角互斥；2D航照沒有DEM／透視，3D為高程1×、航線水平投影。


### R48：moving-target-uncertainty-v1

完整公式、欄位、更新／預測／失聯語意與輸出範例見[組員修改說明](handoffs/Gazebo-移動目標定位範圍修改說明.md)。欄位schema：src/contracts/moving-target-extension.schema.json；數值參考及四影格fixture：examples/moving-target。

metadata.extensions與replay.extensions宣告moving-target-uncertainty-v1。Target新增tracking（model、phase、state_t_s／state_at、last_update_t_s／last_update_at、prediction_horizon_s、velocity_mps），uncertainty（kind=gaussian_xy_covariance、probability、frame_id、at_t_s／at、covariance_xy_m2、method、calibration）。raw秒數以start_utc_s映射到UTC。範圍與位置／狀態同時刻；active狀態推進到snapshot時刻；last_seen與last_update不造假。預測只在期限內，不能quality=valid；lost保留最後狀態，uncertainty=null，不持續外推。

Covariance為Local XY公尺平方、有限對稱正定，0.5≤probability≤0.999；網頁由二自由度卡方繪製橢圓。這是繪圖，並不以RSSI重算位置。原生擴充即使未給範圍也不使用靜止模型補造。原始方法／時間／frame／positive-definite／歷史欄位一致性由converter與JS驗證；JSON Schema只負責型別／結構。metadata可提供simulation來源georeference，converter以同一WGS84旋轉換算位置，真值不讀入。

calibration=model_only是預設；validated_simulation只是生產者宣告，仍需獨立評估報告。概率數值不是精度／搜救成功率。新增欄位向後相容，舊檔保留原樣，不擅改原始來源。
