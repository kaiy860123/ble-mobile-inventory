# XIAO 移動接收器與 RPi 中央服務分離

日期：2026-12-10。狀態：可行性已查核，以下為建議方案；接收韌體、傳輸轉接、實機比較尚未完成，尚未更換現場服務或硬體角色。

## 使用者需求與現有證據

使用者懷疑 RPi 螢幕或自身干擾造成 RSSI 不穩定，希望改以一塊既有 Target 的 XIAO 作為移動接收器，RPi 僅負責運算、網頁、聯網與上雲。既有資料呈現漂移與定位誤差，但沒有控制螢幕、Wi-Fi、天線位置等變因的實驗，不能據此認定干擾來源。

Seeed 官方提供 XIAO ESP32C3 BLE 掃描範例，並要求接好外接 Wi-Fi／Bluetooth 天線。此角色需主動掃描及新韌體，不是被動天線或原廣播 Target 直接轉送。現有 firmware/src/main.cpp 只有廣播，沒有掃描或轉送。

## 建議架構

```mermaid
flowchart LR
  A[固定 Anchors] -->|BLE 廣播| S[XIAO S01 移動接收器]
  T[固定 Target] -->|BLE 廣播| S
  S -->|第一階段 USB 序列資料| R[RPi 中央處理]
  R --> W[網頁與原始紀錄]
  R --> C[AWS 上拋：沿用既有成本限制]
```

八塊現有板可配置為六 Anchor、一 Target、一 Scanner。須於刷機前明確指定哪個 Target 改作 S01；不可仍把同一板算入待盤點 Target 數。若希望保留兩 Target，可改成五 Anchor、兩 Target、一 Scanner，或增加一塊板。

先以 USB 資料線接 RPi，XIAO 不啟用 Wi-Fi，讓天線與螢幕、RPi 本體及線材分離並固定方向；實際間距須記錄。USB 版本的移動範圍受線長限制。若需要 RPi 固定且掃描器自由移動，再加入獨立電源與 Wi-Fi 批次回傳。ESP32C3 的 Wi-Fi／BLE 共用射頻資源，批次傳輸仍須實測收包、延遲及排程影響，不保證完全避免競爭。

## 程式接點與資料要求

1. 新增 scanner 韌體，解析既有 0xFFFF／BI 廣播格式，保留每次收到的設備 ID、原始 RSSI、原始封包與接收時間；原始紀錄與送入引擎的聚合批次分開。
2. USB 轉接程式接收 JSONL，處理重連、啟動識別、序號與緩衝上限；記錄 XIAO 單調時鐘、RPi 接收 UTC 與時鐘對應。不可將補傳到達時間當作無延遲的觀測時間。
3. 轉成現有 observation schema v1.0：source=physical、scanner_id=S01、timestamp 為對應後 UTC，observations 僅含合法 ID／RSSI 等欄位。時鐘診斷、boot_id、原始封包另存，不直接塞入禁止額外欄位的 schema。
4. 可先由 RPi 上的轉接程式送入既有 external 模式 /api/observations；現有程式要求 Bearer token、伺服器 UTC 誤差不超過 30 秒。這是可重用接點，尚無現成 USB 轉接器；外部來源不等於 Gazebo，應修正目前錯誤訊息的 Gazebo 專用文字。
5. RPi 接收來源切換後只採用 S01 的觀測，避免把兩個接收器不同位置或 RSSI 刻度混合。沿用既有儲存、盤點、網頁與雲端處理；介面須把移動位置標成掃描器 S01，不能繼續稱為 RPi 位置。
6. scanner_height_m 及實測 XYZ 代表 S01 天線，與固定的 RPi 主機位置分開。室內依 Anchor 求 S01 位置，再以移動軌跡求 Target；戶外若有 GNSS，應接入掃描當下的 GNSS 位置，正式 GNSS 服務支線仍待整合，不能視為已部署。

## 校正與驗收

RPi 的 P1／n 參數與誤差結論保留原樣。新接收器建立獨立設定及校正資料，不能直接沿用 RPi 校正參數，也不能把封包內廣播的參考 RSSI 當成已為 S01 校正。

先做固定點比較，再做多點校正與凍結後的新位置驗證，最後測移動與 Target 位置：

- 固定發射器位置、方向、供電；以相同接收位置與天線高度進行 RPi／S01 交替重複測量，記錄硬體與時間，降低不同天線位置及環境時間漂移的混淆。
- 使用同一接收器，分別比較螢幕開／關；另行比較 RPi 聯網流量或有線網路條件，每次只改一個因素。僅換硬體的比較不能單獨證明螢幕是干擾來源。
- 比較各設備原始 RSSI 中位數、MAD／標準差、每秒收包數、長缺包比例及時間延遲；沒有可信且遞增的發射序號時，不宣稱量得精確封包遺失率。現有廣播序號固定 0，接收器自己的序號只適合檢查傳輸遺漏。
- 使用各自訓練資料校正，模型與參數凍結後，在相同獨立位置比較定位 RMSE、P95、有效位置比例；同時列全部時間的失敗率及共同有效時間比較，避免只比較成功樣本造成偏差。
- 斷線／復連、重啟／時鐘回跳、重複／過時資料、Anchor 不足及盤點去重須測試。RSSI 較平穩不直接等於定位精度較高。

## 查核來源

- [Seeed：XIAO ESP32C3 Bluetooth Usage](https://wiki.seeedstudio.com/XIAO_ESP32C3_Bluetooth_Usage/)，2026-12-10 查閱。
- [Espressif：ESP32-C3 RF Coexistence](https://docs.espressif.com/projects/esp-idf/en/stable/esp32c3/api-guides/coexist.html)，2026-12-10 查閱。
- 本地查核：firmware/src/main.cpp、src/ble_inventory/inputs.py、src/ble_inventory/server.py、src/contracts/observation.schema.json。此輪為唯讀程式查核與設計紀錄，沒有新的硬體測試結果。
