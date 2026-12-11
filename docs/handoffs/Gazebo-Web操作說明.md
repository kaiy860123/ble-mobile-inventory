# Gazebo 結果轉成 Web 回放：組員操作說明

這一版讓你把模擬算出的「無人機位置、各目標估計位置與狀態」匯入專題網頁播放。保留你現有的 GNSS／BLE 模型與定位器；不必接 RPi，不必申請 AWS，也不用提供帳密。此為離線回放，AWS 即時串接留待後續。

## 先跑一次附帶範例

需要 Python 3.11 以上，轉換器只用標準函式庫，不必安裝套件。解壓交付包，在最外層開啟終端機執行（Windows 也可把 python 換成 py）：

```bash
python examples/gazebo-web/generate-example.py
python scripts/convert-gazebo-replay.py examples/gazebo-web/synthetic-run --output example-replay.json
```

包內另附已產生的 `example-replay.json`，可直接觀看。範例是合成接線資料，未執行 Gazebo，不代表定位精度。產生器／轉換器不覆寫既有檔案；重跑請指定新的輸出檔，或為新模擬建立新的資料夾。

開啟專題 Web，按「匯入紀錄」，選擇 `example-replay.json`，將時間軸拖到開始，再按播放，可切換倍速、點選設備。範例 T01 依序為未偵測、資料不足、有效估計、過期；T02 一直未偵測。預期 Target 數是 2，盤點只會到 1，不會因位置估計或重複封包灌水。

- 公開網址：https://kaiy860123.github.io/ble-mobile-inventory/ 。現有回放格式相容；本次新增的 Gazebo／位置來源標示尚未發布至公開站。
- 要看到本次完整標示，可在專題原始碼根目錄執行 `npm ci`、`npm run build`、`python -m http.server 8090 --bind 127.0.0.1 --directory web/dist`，再開 `http://127.0.0.1:8090/`。此步才需要 Node.js／網頁套件；只執行轉換器不需要。
- 匯入檔案在瀏覽器內讀取，不會自動上傳 AWS。把 replay JSON 傳給其他組員，他也能匯入；只有你匯入時，不會讓所有人的畫面同步改變。

## 你實際需要輸出的兩個檔案

每趟建立新的 `run01/`，放入 `metadata.json` 與 `snapshots.jsonl`。使用 UTF-8，JSON 不可有註解、NaN 或 Infinity。範例值要換成實際設定。

`metadata.json`：

```json
{
  "kind": "gazebo-web-recording-v1",
  "origin": "gazebo",
  "run_id": "gazebo-S1-seed0-C-001",
  "frame_id": "ENU_m",
  "bounds_m": [-10, -10, 100, 100],
  "start_utc_s": 1796860800,
  "scanner_id": "UAV01",
  "target_ids": ["T01", "T02"],
  "ttl_s": 5,
  "position_kind": "gnss",
  "estimator": "online_ls-C-your-commit",
  "versions": {"gazebo": "填實際版本", "seed": 0, "scenario": "S1"}
}
```

| 欄位 | 怎麼填 |
| --- | --- |
| origin | 真正 Gazebo 執行填 gazebo；人工產生的接線範例填 synthetic，不能混稱 |
| run_id | 一趟、一個定位方法的唯一名稱；不同 seed／方法／重啟分檔 |
| frame_id／bounds_m | 全部位置同一座標框架、公尺；範圍順序 xmin,ymin,xmax,ymax，事先由場景定義，不從 Target 真值反推 |
| start_utc_s | 該次模擬 t=0 對應的 Unix UTC 秒，在開始時用 time.time() 記下；範例值勿照抄。回放 timestamp=start_utc_s+t_s，不代表實際處理延遲 |
| scanner_id／target_ids | 無人機 ID 與全部應有目標，含沒收到的目標；ID 不重複，最多 256 個 Target |
| ttl_s | 預先設定觀測／估計新鮮度秒數，正數；依實際更新間隔決定，不能看真值後調整 |
| position_kind | gnss=帶誤差 GNSS、fused=飛控融合位置、ideal_reference=理想參考位置；world pose 真值不能冒稱 GNSS |
| estimator／versions | 定位方法／程式版本、模擬版本、場景、seed；勿放主機資訊、密碼或私鑰 |

若使用 ENU，x 東、y 北、z 上；NED 先轉成 E=y_NED、N=x_NED、U=-z_NED。任意 Gazebo world 可用自己的 frame_id，但須附原點、軸向與高度基準說明，所有位置一致。本版只有 Local 網格，不會自行猜 WGS84 原點。

`snapshots.jsonl` 每行是一個時點的完整畫面，建議跟你的定位更新頻率輸出（例如每 1 或 2 秒），不是每包 BLE 都輸出一張畫面。以下為一行示例：

```json
{"t_s":12,"scanner":{"id":"UAV01","quality":"valid","last_seen_t_s":12,"position_t_s":12,"position":{"x_m":4.2,"y_m":3.1,"z_m":5}},"targets":[{"id":"T01","quality":"valid","last_seen_t_s":11.8,"position_t_s":12,"position":{"x_m":8.1,"y_m":7.2,"z_m":1,"residual_m":0.8},"rssi_dbm":-67,"reason":"通過目前品質門檻，非精度保證"},{"id":"T02","quality":"unseen"}]}
```

| 欄位 | 語意 |
| --- | --- |
| t_s | 畫面的模擬秒數，非負且逐行嚴格增加；暫停模擬不重複寫相同時點 |
| scanner | 你使用的 GNSS／融合位置，不再用 Anchor 反算。last_seen_t_s 是最近可用定位來源量測時間，position_t_s 是該位置對應的時間 |
| targets | 每行必須包含 metadata 中的完整名單且各一次，沒收到也不能省略 |
| last_seen_t_s | Target 最近 BLE 接收的模擬時間；無新包就保留舊值，未收到填 null 或省略；不能填成每次畫面的 t_s |
| position_t_s | 產生這個位置估計的實際模擬時間；沿用舊解時保持舊值，無位置則省略／null。同時間改座標、時間倒退會被拒絕 |
| position | 估計值 x_m,y_m,z_m；尚無估計填 null 或省略，不能用 (0,0,0) 佔位。不得放 Target 真值 |
| residual_m | 選填，只有實際算出的公尺殘差才填；不是對真值的定位誤差，GNSS 精度也不能塞入這欄 |
| rssi_dbm | 選填，最後收到的 dBm，[-127,0]；沒收到不填 0 |
| reason | 選填文字，說明不足／品質失敗原因 |

quality 只接受以下四種：

- unseen：本趟尚未接收；無 last_seen 與 position。
- insufficient：已接收但尚不能定位，或本次品質未通過；可帶最後舊位置，不會被轉接器升級成有效。
- valid：定位器目前回報通過品質門檻，必須有位置及觀測／位置時間。轉接器還會檢查 TTL；超時自動降為 stale。
- stale：保留最後位置但已不新鮮。歷史 ever_confirmed 不等於目前 valid；不能直接輸出 confirmed。

所有時間同一 simulation clock，不可晚於該行 t_s。轉接器不內插、不增加樣本、不重新求解，也不替你驗證品質門檻是否足以保證精度。若定位器無新資料仍重複確認，須先修正定位器，不可刷新 position_t_s 掩蓋。

## 接在哪段程式

在你完成一輪定位更新後，將你目前維護的 GNSS、每個 Target 最新接收時間、定位結果與目前品質狀態整理成上述 snapshot，寫一行：

```python
import json

# 模擬開始前開新檔；metadata 的 start_utc_s 也在這時記錄。
with open('run01/snapshots.jsonl', 'x', encoding='utf-8') as output:
    for update in your_simulation_updates():  # 替換成你的更新迴圈
        snapshot = build_web_snapshot(update)  # 按上方欄位從現有狀態整理
        output.write(json.dumps(snapshot, ensure_ascii=False, allow_nan=False) + '\n')
        output.flush()
```

`your_simulation_updates`／`build_web_snapshot` 是貼入位置說明，並非已提供的組員 API。參照包內產生器看完整可執行的輸出範例。C++ 也可輸出相同 JSONL，無需改用 Python 模擬。

接著執行：

```bash
python scripts/convert-gazebo-replay.py run01 --output run01-replay.json
```

成功會列出影格數；失敗會指出欄位或時間問題，修正來源後改新輸出檔重跑。最多 20,000 影格、50 MB，超過請明確分趟；轉換不會默默截斷。產物附兩個輸入檔 SHA256，供核對來源。

## 交回什麼、驗收什麼

請交 `metadata.json`、`snapshots.jsonl`、產生的 replay JSON、執行方式與程式版本。另附同趟 GNSS／BLE 原始觀測、獨立 `truth.csv`、模型參數、場景與 seed，供後續核對及誤差評估；回放轉換器只讀前兩個檔案，完全不讀真值。觀測記錄範例見 GNSS-BLE-integration.md；組員已有原始格式時連同欄位說明提供，不必硬改模型。

第一趟先選你能重現的一個場景、一個 seed、一個方法，核對無人機航跡、T01 估計、T02 未偵測／失聯與原始輸出一致。多方法比較分開輸出，不把同一目標多個方法當多台設備。若不是實際 Gazebo 資料，就保留 synthetic 標記。

本次完成的是格式、轉換器與合成接線驗證；實際 Gazebo、起飛／返航、定位精度、錯誤確認率仍待組員真實交付驗收。未部署 RPi／公開站／AWS。之後再讓相同結果狀態經專用發布身分送 AWS，觀看帳號仍保持唯讀。
