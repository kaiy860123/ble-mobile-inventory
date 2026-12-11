# 已有無人機與 BLE 模擬的實際導入步驟

> 2026-12-03 讀到組員成果摘要後的適用性修正：本文件／範例只適用固定Target的GNSS接線與數值對照。組員實際採移動牛隻及格點貝氏濾波，不能直接拿本範例取代他的定位主線。應先保留其定位器、核對完整版與原始碼，再接收格子／機率輸出；詳見 `docs/reviews/2026-12-03-member-grid-bayes-summary.md`。舊PPT與程式保留作對照，不當成移動牛隻的完成接口。

2026-12-03。組員已完成飛行及 BLE 模型，目前資料只在模擬程式內（使用者回報，尚未收到程式與原始檔）。本指南與離線範例不要求重寫模擬。現有兩階段 `InventoryEngine` 與 `/api/observations` 仍採 Anchor 流程，不接受掃描器 XY；本輪沒有修改該 API 或 RPi。

## 組員先做的事：在兩個既有回呼輸出資料

若模擬使用 Python，把交付包 `integration/ble_inventory/` 放到模擬主程式同一層後匯入。以下回呼名稱為貼入位置說明，不是假設組員已有同名函式：

```python
from ble_inventory.gnss_target import SimulationRecorder
rec = SimulationRecorder('run01', origin='gazebo', position_kind='gnss')

# 貼在「GNSS／飛控位置更新」的程式位置，每筆位置呼叫一次。
rec.gnss(sim_time, east_m, north_m, up_m,
         fix=position_is_usable, sigma_m=gnss_axis_std_m)

# 貼在「成功接收到一筆 BLE 廣播」的程式位置。
rec.ble(receive_sim_time, device_id, received_rssi_dbm)

# 模擬結束，或放在 try/finally 內。
rec.close()
```

不要直接把上述範例當成迴圈：將兩行記錄呼叫分別放到模型既有事件中。兩者使用同一 simulation clock 秒。位置資料時間嚴格遞增，BLE 時間非遞減（同一時刻不同 ID 可並列）。每趟用新資料夾，避免覆蓋原始資料。回呼應序列執行；多執行緒先排入同一佇列。

GNSS 的 t 應是該位置估計對應的量測時間，BLE 的 t_rx 是接收 RSSI 的時間；若模型模擬延遲，不可把 GNSS 到達回呼的時間冒充量測時間。若只有到達時間，需先明記限制並補量測時戳，才能可靠對時。

若是 C++、MATLAB 或其他模擬語言，只需逐列寫出下列相同 CSV 與 metadata.json，不必把整個模擬改成 Python。

```csv
# gnss.csv（第一列只保留下方欄位名稱，不要寫此註解）
t_s,x_m,y_m,z_m,fix,sigma_m
0.0,0.0,0.0,5.0,1,0.5
1.0,1.0,0.0,5.0,1,0.5
```

```csv
# ble.csv
t_s,device_id,rssi_dbm
0.2,T01,-75.3
0.2,T02,-80.1
```

CSV 例為欄位示例，不是實驗資料。`sigma_m` 是各軸相同的 GNSS 位置標準差代理，單位公尺，不是變異數或 HDOP。若模型只提供 world pose 真值而沒有 GNSS 感測器，第一輪可宣告 `position_kind='ideal_reference'`、sigma=0，僅驗證接線，不能稱為帶誤差 GNSS 實驗。若使用飛控融合後位置，宣告 `fused`。不猜測 GNSS 誤差數值。

固定原點 ENU 公尺：x=東、y=北、z=向上。若模型是 NED，先轉 `(E,N,U)=(y_NED,x_NED,-z_NED)`；若模型是任意 Gazebo Local，先明定原點與旋轉，不因名稱為 x/y 就假定東北。WGS84 要先經 ECEF／ENU 轉換。Target 高度與掃描器 z 使用同一 Local 高度基準。

`metadata.json` 由 recorder 自動產生，非 Python 請保留同樣欄位：

```json
{"kind":"gnss-ble-recording-v1","origin":"gazebo","source":"simulation","position_kind":"gnss","frame":"ENU_m","clock":"simulation_seconds","height_reference":"same_local_origin"}
```

## 每一步公式寫在哪裡

| 步驟 | 組員／Codex 動作 | 實際函式與公式 |
|---|---|---|
| 1 原模型 | 保留現有 BLE 雜訊／遮蔽模型 | 讀取模型最後的 received RSSI，不再加一次模擬雜訊 |
| 2 記錄 | 組員在兩個回呼呼叫 recorder | `SimulationRecorder.gnss()`、`.ble()`，只輸出觀測 |
| 3 時間配對 | 離線工具將 BLE 時刻配對 GNSS | `pair_pose()`：beta=(t−t0)/(t1−t0)，q(t)=(1−beta)q0+beta q1 |
| 4 測距 | 每個 Target 使用自身 P1m、n | `run_recording()`：dhat=10^((P1m−RSSI)/(10n)) m |
| 5 取樣 | 每個 ID 各自收集多個位置 | 同一點重複觀測不增加幾何，過期窗口移除 |
| 6 求解 | 固定 Target 高度，只求 XY | `solve_target()`：d_i(p)=sqrt((x−xi)^2+(y−yi)^2+(zT−zi)^2)，e_i=d_i−dhat_i |
| 7 品質 | 充分觀測、非退化幾何、殘差門檻 | `run_recording()`：不足標 insufficient，保留原位置與 position_at |
| 8 評估 | 另讀真值，計算誤差 | `evaluate-gnss-results.py`，真值不進求解器 |

此範例的時間配對是**離線有界插值**，會等下一筆 GNSS，輸出 matched-samples 的 interpolation_wait_s。超過 max_pose_gap_s、無包夾資料或任一端 fix 無效時拒絕，不外插。這不是零延遲即時方案。未來即時版須定義等待上限或使用過去位置／運動模型，另測延遲。

`interpolation_wait_s` 是下一筆 GNSS 量測時間與 BLE 時間之差，代表插值前瞻；不含傳輸／排程／運算延遲，不當成量得的端到端延遲。

## 不使用 Anchor 的定位核心

基準最小化 sum(e_i^2)。初始化以兩個三維斜距平方相減：

```
A_i = 2(q_i,XY − q_0,XY)
b_i = d_0² − d_i² + |q_i,XY|² − |q_0,XY|²
      + (zT−zi)² − (zT−z0)²
p0 = least_squares(A,b)
J_i = [(x−xi)/d_i(p), (y−yi)/d_i(p)]
step = (Jᵀ W J + λI)^−1 Jᵀ W e
p_next = p − step  （步長回溯，直到目標函數不增加）
```

實作使用斜距直接求解，不先把量測硬夾成水平零距離。至少 6 個取樣點、XY 中心化幾何非退化、基線至少 1.5m、條件數不超過100；這些是範例預設，不是戶外精度保證。高度未知需改三維求解與垂直航線，不能填錯 zT 讓 XY 補償。

## 誤差改善如何切換

`config.json` 的 algorithm 可設三種，先用同一原始資料比較：

- `baseline`：W=I，原始 RSSI，不加入額外濾波。
- `huber`：標準化尺度先取1m，殘差超過1.5後降低影響。效果須另驗。
- `weighted_huber`：s_i²=sigma_d,i²+sigma_GNSS,i²+0.75²，sigma_d≈ln(10)dhat sigma_RSSI/(10n)，W_i=min(1,1.5/|e_i/s_i|)/s_i²。

`sigma_GNSS` 採等方差三維各軸標準差，這才可把 uᵀΣu 簡化為 sigma_GNSS²。相關／共同偏差不能用此代理消除。只提供 HDOP 時不要直接填 sigma_m。無校正參數時先從 BLE 模型本身已使用的 P1m／n 取得，標為模型已知基準；後續用不同參數／新資料測模型偏差。不能拿評估 Target XY 回填調整。

RSSI 中位數／EMA、GNSS EKF、時間樣本共識與即時 HTTP／網頁接入**沒有在本範例啟用**。先確認基準接線與真值隔離，再逐項新增／比較，避免同時改動無法追因。

## 實際命令（在交付包 integration 目錄）

需要 Python 3.11+、NumPy。先安裝 `requirements.txt`（若環境已有 NumPy 可省略），不要更動模擬主環境版本：

```text
python -m pip install -r requirements.txt
python generate-gnss-integration-demo.py demo01
python localize.py demo01/recording --config demo01/config.json --output result01
python evaluate-gnss-results.py result01 --truth demo01/truth.json --output metrics01.json
```

`demo01` 是**無噪聲數學接線測試**，不是組員 Gazebo 模擬結果。T01=(3,4)、T02=(5,3)、高度0.5m只在生成器與 truth.json；定位 config 只有 Target 高度及通道參數。通過後，把 recording 改成組員實際錄製的 run01，config 填實際模型參數與已知高度；不要把 demo 真值帶入新場景。

交付包 `integration/examples/` 保留已跑過的合成範例與輸出；上面的命令會在 integration 根目錄建立另一份新 demo01／result01，不覆寫 examples。`localize.py` 是呼叫 `ble_inventory.gnss_target.main()` 的短入口。

輸出依序檢查：

1. `matched-samples.csv`：是否每個 RSSI 對到合理位置／高度／等待時間，先修單位與時間再談演算法。
2. `estimates.jsonl`：是否由不足6點變 valid；position_at 只在新有效解時更新。
3. `summary.json`：來源、position_kind、有效狀態與輸入 SHA-256。這不是舊前端 replay 格式。
4. `metrics01.json`：真值僅供評分，RMSE／P95和N並列；沒有預定評估格點，成功率為null。

## 最小驗收與問題定位

| 測試／症狀 | 判斷與處理 |
|---|---|
| 理想接線測試 | 非共線、多高度、至少6點，應重建已知固定 Target；純公式驗證 |
| No bracketing GNSS poses | 補齊首尾位置，兩個回呼用同一時鐘，不調大門檻掩蓋錯配 |
| GNSS gap／fix invalid | 核對真實定位輸出與時間；仍應盤點到 ID，位置保持 insufficient |
| Collinear geometry | 改 L 型或包圍式航線，增加不同方向觀測 |
| residual above limit | 查 P1m/n、高度、座標與持續遮蔽；不能只放寬門檻宣稱成功 |
| 圖上很平滑卻不準 | 與獨立真值算誤差，同時報有效N與首次定位時間 |

## 分工與下一次交付

組員：在現有程式加兩個資料輸出，提供一趟 `gnss.csv`、`ble.csv`、`metadata.json`、實際 P1m/n／Target高度、模擬版本與執行方式，另給獨立真值（評估用）。沒有收到這些檔前，不宣稱組員資料已接入。

Codex：提供本離線轉接／定位／評估與範例、核對組員資料、獨立驗證公式，再安排 GNSS 支線接到正式服務／網頁。**組員不需要實作 Anchor 定位，也不必先修改 AWS 或舊 API。** 若組員要把求解整合進自己的程式，可直接呼叫 `solve_target()`，但仍需照前面步驟處理時間、座標與取樣。

公式來源：既有專題位置模型、[SciPy least_squares](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.least_squares.html)、[Huber](https://docs.scipy.org/doc/scipy/reference/generated/scipy.special.huber.html)、[ESA ECEF/ENU](https://gssc.esa.int/navipedia/index.php/Transformations_between_ECEF_and_ENU_coordinates)。範例用 NumPy 自行求解，並未引入 SciPy 依賴。
