# 組員修改說明：移動 BLE 目標定位與原生範圍輸出

2026-12-11 · 無人機輔助山難搜救定位與指揮系統

**請修改的是定位器的動態模型與輸出，不是只在舊位置外面加一個圈。** 本儲存庫已提供接收契約、轉換器、可匯入 JSON 範例及網頁繪製；組員需完成實際 Gazebo 動態追蹤、輸出協方差，並以獨立真值驗證。範例是合成接線測試，沒有證明移動目標精度。

## 先做這六件事

1. 為每個 BLE ID 維護「位置、速度、完整狀態協方差」，不再把整趟 RSSI 當成同一個固定位置。
2. 用每筆新 RSSI 的接收時間，配對當時的 GNSS／融合航位；每筆觀測只更新一次。
3. 建議新增 `cv_ekf_rssi_v1` 路徑：有量測時更新，沒有量測時只預測；短暫斷訊時位置可移動、範圍通常擴大。
4. 輸出每個畫面時，將狀態推進到該畫面時間；分開記錄「狀態時間」「最後收到 BLE」「最後接受量測更新」。超過預測期限就標失聯，停止提供當下範圍。
5. 依本文的 `tracking`、`uncertainty` 欄位寫入原 `snapshots.jsonl`；用新版轉換器產生 replay JSON。**網頁會直接讀取定位器協方差，不執行靜止 RSSI 解算。**
6. 先交一趟可重現的移動／轉彎／斷訊紀錄、版本與參數、原始觀測、獨立真值及涵蓋率報告，再確認模型品質。

```mermaid
flowchart LR
  A[新 BLE 封包＋接收時間] --> C[配對 GNSS 航位與誤差]
  B[每個 ID 的位置／速度／P] --> D[依時間預測]
  C --> E[RSSI 更新與異常檢查]
  D --> E
  E --> F[狀態＋協方差＋真實更新時間]
  F --> G[snapshots.jsonl]
  G --> H[轉換器：時間與格式檢查]
  H --> I[網頁：原位置＋原生橢圓]
  J[獨立真值] --> K[離線誤差／涵蓋率評估]
  F --> K
```

## 1. 舊程式要改哪裡

依本地保存的 `組員程式審查_20261205/source/blesim/online_ls.py` 核對。這是取得的版本；請對照組員目前 checkout，本文不假定拿到最新原始碼。

| 現有接點 | 為什麼不適用移動目標 | 修改方式 |
| --- | --- | --- |
| 檔案說明／`run_online` | 明寫固定 Target；每次以到目前為止的全部資料重解同一個 XY | 保留當靜態 baseline；新增逐 ID 動態追蹤路徑 |
| `SupportBuilder` 依掃描位置合併支持點 | UAV 停在同一格時，目標仍可能移動；長時間合併會混合不同目標位置 | 使用短時間分箱與其時間戳；不能跨整段停留壓成固定位置量測 |
| `solve_update`／`dist3` | 每筆歷史距離共用同一個目標 p | 使用每個量測時刻的目標狀態；建議 EKF，或第 7 節動態窗口法 |
| `_cov` | 靜態 LS 局部協方差 proxy，沒有速度或運動過程噪聲 | 輸出動態狀態 P 的 XY 邊際區塊；不能直接搬用舊 C |
| `_axes` | 返回 1σ 軸且截到 99m；不是 95% 平面區域 | 匯出未截斷的 2×2 協方差及 probability，由網頁繪製 |
| `confirm_ok` 的 `stable_span_m` | 正常移動也會讓數次位置不同；不能再把「不動」當品質標準 | 用近期更新、可觀測性、創新一致性、範圍大小與模型適用性 |
| `confirmed` 曾經為真就一直保留 | 不能表示目前仍能定位 | 盤點累計可保留；追蹤狀態逐時點分 updated／predicted／lost |

不要把「靜態 LS 結果再做平滑」直接宣稱為動態定位。舊位置已混合不同時間，後處理通常不能消除這個系統性偏差。

## 2. 演算法輸入：時間對齊與誤差

網頁不需要收到全部封包，但定位器與離線驗證需要保留：

| 欄位 | 單位／要求 |
| --- | --- |
| `device_id`、`sequence` | Tag ID 與可辨識重複封包的序號 |
| `t_s` | 真正接收的 simulation clock 秒，不是繪圖時刻 |
| `rssi_dbm` | 該筆新接收的 RSSI；失聯不可重複最後值作新量測 |
| `scanner_position` | 同時刻的 GNSS／融合 XYZ，公尺；不是 world pose 真值 |
| `scanner_position_t_s` | 配對航位的時間；如內插須記方法與可用誤差 |
| `scanner_cov_xyz_m2` | 3×3 GNSS／融合位置協方差；不是單一模糊「accuracy」數字 |
| 設定：P1、n、RSSI σ | 分開校正、單位明確、版本可追溯；不拿測試真值當線上參數 |
| 設定：目標高度及高度誤差 | 本版估 XY，Z 是已知／假設值；不是已完成 3D 目標定位 |

若 `h_acc` 是水平 95% 半徑，而不是單軸 1σ，不能直接填成 `diag(h_acc²,h_acc²,…)`。在各向同性二維高斯假設下，單軸 σ＝水平95%半徑／√5.991；高度的定義另確認。GNSS 有時間相關或共同偏差時，也不能把每包的 GNSS 誤差當完全獨立。

## 3. 建議方法：等速模型＋RSSI EKF

### 3.1 狀態與預測

每個 Tag 維護狀態與 4×4 協方差：

$$\mathbf{x}_k=[x_k,y_k,v_{x,k},v_{y,k}]^T,\qquad \mathbf{P}_k=\operatorname{Cov}(\mathbf{x}_k).$$

Δt 使用相鄰事件的實際時間差，不能假定每筆都剛好 2 秒：

$$\mathbf{F}(\Delta t)=\begin{bmatrix}1&0&\Delta t&0\\0&1&0&\Delta t\\0&0&1&0\\0&0&0&1\end{bmatrix}.$$

$$\hat{\mathbf{x}}^-_k=\mathbf{F}\hat{\mathbf{x}}^+_{k-1},\qquad
\mathbf{P}^-_k=\mathbf{F}\mathbf{P}^+_{k-1}\mathbf{F}^T+\mathbf{Q}(\Delta t).$$

採「連續白色加速度」過程模型：

$$\mathbf{Q}=q_a\begin{bmatrix}
\Delta t^3/3&0&\Delta t^2/2&0\\
0&\Delta t^3/3&0&\Delta t^2/2\\
\Delta t^2/2&0&\Delta t&0\\
0&\Delta t^2/2&0&\Delta t
\end{bmatrix}.$$

這裡的 $q_a$ 單位是 **m²/s³**，是加速度白噪聲功率密度；不要與離散常加速度模型的 $\sigma_a^2\Delta t^4/4$ 版本混用。轉彎多／加速度大時需要較大的過程噪聲，但參數須先決定或用獨立校正資料決定，不得看本趟真值後調到最好。

### 3.2 RSSI 量測與雅可比

在接收時刻 k，無人機航位 $\mathbf{s}_k=[s_x,s_y,s_z]^T$，目標高度 $z_T$：

$$d_k=\sqrt{(x-s_x)^2+(y-s_y)^2+(z_T-s_z)^2},$$
$$r_k=h(\mathbf{x}_k,\mathbf{s}_k)+\epsilon_k
=P_1-10n\log_{10}(d_k/1\mathrm{m})+\epsilon_k.$$

直接在 dBm 空間更新，避免先將高斯 RSSI 噪聲轉距離後當成無偏高斯距離。令 $c=10n/\ln10$：

$$\mathbf{H}_k=\frac{\partial h}{\partial\mathbf{x}}
=\left[-c\frac{x-s_x}{d_k^2},\;-c\frac{y-s_y}{d_k^2},\;0,\;0\right].$$

對無人機 XYZ 的雅可比：

$$\mathbf{J}_{s,k}=c\frac{[x-s_x,\;y-s_y,\;z_T-s_z]}{d_k^2}.$$

量測方差可先用：

$$R_k=\sigma_r^2+\mathbf{J}_{s,k}\mathbf{\Sigma}_{s,k}\mathbf{J}_{s,k}^T
+J_{z_T,k}^2\sigma_{z_T}^2+\sigma_{\mathrm{extra},k}^2.$$

其中 $J_{z_T,k}=-c(z_T-s_z)/d_k^2$。全部加項單位皆為 **dB²**。時間誤差若可估計，另加入 $(\dot h\,\sigma_t)^2$，其中 $\dot h=\mathbf{H}_{xy}\mathbf{v}_T+\mathbf{J}_s\mathbf{v}_{UAV}$。

這個 R 式使用誤差與狀態獨立的近似。若相同 GNSS 偏差持續多秒，應聯合估計 UAV bias／使用帶相關性的批次量測，或明確採保守協方差與降採樣，再驗證涵蓋率；不能只重複套這一式就聲稱完整處理共同偏差。固定的目標高度誤差也會跨時相關：反覆把同一個未知高度當獨立白噪聲加入R仍可能過度自信，需要時將高度納入聯合狀態／共用擾動，而不是宣稱上述簡化已完全處理它。

P1 與 n 需事先校正。本參考碼把它們視為固定；若 Tag 偏差未知，可擴增狀態為 $[x,y,v_x,v_y,b]^T$，令 $h=P_1+b-10n\log_{10}d$、$H_b=1$，另給 b 的先驗／過程噪聲。輸出時取**完整聯合 P 的 XY 邊際區塊**，不可把偏差當已知後忽略其不確定度。

### 3.3 更新、遮蔽與拒收

$$\nu_k=r_k-h(\hat{\mathbf{x}}^-_k),\quad S_k=\mathbf{H}_k\mathbf{P}^-_k\mathbf{H}_k^T+R_k,$$
$$\mathrm{NIS}_k=\nu_k^2/S_k.$$

可先用單一 RSSI、1 自由度的 99% 門檻 $\chi^2_{1,0.99}\approx6.635$ 做預先固定的異常檢查；門檻不是遮蔽物辨識器。初始化錯誤也會造成大創新，不能把所有量測拒絕後仍宣稱持續有效定位。[NIST 卡方表](https://www.itl.nist.gov/div898/handbook/eda/section3/eda3674.htm)

接受後：

$$\mathbf{K}_k=\mathbf{P}^-_k\mathbf{H}_k^T/S_k,\qquad
\hat{\mathbf{x}}^+_k=\hat{\mathbf{x}}^-_k+\mathbf{K}_k\nu_k.$$

用 Joseph 形式更新，降低數值非正定風險：

$$\mathbf{P}^+_k=(\mathbf{I}-\mathbf{K}\mathbf{H})\mathbf{P}^-_k(\mathbf{I}-\mathbf{K}\mathbf{H})^T+
\mathbf{K}R_k\mathbf{K}^T.$$

拒收時保留預測狀態／P，**不刷新 `last_update_t_s`**。最後收到封包的 `last_seen_t_s` 仍應更新，因為「有訊號」與「量測被接受」不同。持續 NLOS 應使用額外偏差模型、混合量測模型或更保守的不確定度；只用單次 gate 無法消除有偏遮蔽。

EKF／Joseph 推導參考：[FilterPy EKF](https://filterpy.readthedocs.io/en/latest/kalman/ExtendedKalmanFilter.html)、[NASA Navigation Filter Best Practices](https://soma.larc.nasa.gov/lws/pdf_files/14%20NASA_TP-2018-219822,%20Navigation%20Filter%20Best%20Practices.pdf)。本方案的 RSSI 雅可比、R 誤差投影與 Q 單位應逐項對照實作。

### 3.4 初始化與不能定位的情況

EKF 是局部單峰近似，**不是一個 RSSI 就能唯一決定移動目標**。目標沿 UAV 同向等速移動、幾何太集中、RSSI 太弱、校正偏差未知或存在鏡像解，都可能不可觀測。

- 先用搜尋區域先驗與短時間動態窗口／多起點初始化；位置先驗不能取 Target 真值，速度不可直接取模擬真實速度。
- 檢查局部動態觀測矩陣的秩／縮放後條件數；4狀態需要可辨識的位置與速度，不能只檢查舊2D幾何。
- 局部滿秩仍不保證全域單峰。多峰尚未排除時先輸出 `quality=insufficient`、`uncertainty=null`，或另實作粒子濾波／混合分布；不要把兩個峰平均後畫成很小的單一橢圓。
- 只有在初始化與品質條件通過後，才輸出下列追蹤狀態；開始前可維持原 unseen／insufficient 且不輸出 tracking。

## 4. 從協方差變成定位範圍

取目前時刻的 XY 邊際協方差，而不是速度 covariance 或已截斷的軸長：

$$\mathbf{C}_{xy}=\mathbf{P}_{0:2,0:2}.$$

指定機率 p（第一版用 0.95），二維高斯模型的橢圓為：

$$\mathcal E_p=\{\mathbf{z}:(\mathbf{z}-\hat{\mathbf p})^T\mathbf{C}_{xy}^{-1}
(\mathbf{z}-\hat{\mathbf p})\le c_p\},\qquad c_p=\chi^2_{2,p}=-2\ln(1-p).$$

對 $\mathbf{C}_{xy}=\mathbf V\operatorname{diag}(\lambda_1,\lambda_2)\mathbf V^T$，$\lambda_1\ge\lambda_2>0$：

$$a=\sqrt{c_p\lambda_1},\quad b=\sqrt{c_p\lambda_2},\quad
\theta=\operatorname{atan2}(V_{y,1},V_{x,1}),\quad A=\pi ab.$$

**a、b 是半長軸／半短軸，公尺；θ 是從 Local +X 逆時針角度，模180°等價。** 95% 時 $c_p=5.99146$，不是直接乘 2。2σ 二維橢圓只有 $1-e^{-2}\approx86.47\%$ 的高斯模型機率。[NIST 二自由度表](https://www.itl.nist.gov/div898/handbook/eda/section3/eda3674.htm)

數值自我檢查：若 C＝diag(4,1) m²，95% 半長軸約4.895m、半短軸約2.448m；若把兩個對角項交換，長軸方向由0°變90°。不要交換經緯度，也不要把公尺當度。

Web 只做這個協方差→橢圓的**繪圖轉換**，不再用 RSSI 解位置。真實底圖使用與場域相同的 WGS84 原點及旋轉角，把橢圓各頂點 Local→WGS84；單位仍以公尺計算。原點不明時保留 Local，不猜地理位置。

`probability=0.95` 是模型內的名目機率，只有 P 與誤差模型合理時才有相應涵蓋意義。未獨立驗證時填 `calibration=model_only`，不能將數字命名為「已證實95%搜救成功率」。

## 5. 必須新增的輸出欄位

仍使用 `metadata.json`＋`snapshots.jsonl`，不更動既有 `schema_version=1.0`；透過 `moving-target-uncertainty-v1` 宣告向後相容擴充。

### 5.1 metadata

新增 `extensions: ["moving-target-uncertainty-v1"]`。有真實底圖時加入 `georeference`：`latitude_deg, longitude_deg, height_m, rotation_deg, transform_id, source="simulation"`。Local X 由東向逆時針 rotation_deg；若已經是 ENU，填0。

保留 `versions` 記錄定位器 commit、場景／飛控／Gazebo版本、seed、P1／n／σ、q_a及單位、初始化方法、門檻、預測期限及涵蓋率報告位置／hash。不同方法／seed／重啟另開 run，不在同一趟換演算法。

### 5.2 每個 Target 的 tracking

| 原始 snapshots 欄位 | replay 欄位 | 語意 |
| --- | --- | --- |
| `tracking.model` | 同名 | 方法及版本，例如 cv_ekf_rssi_v1；不能一趟中途改方法 |
| `tracking.phase` | 同名 | updated／predicted／lost |
| `tracking.state_t_s` | `tracking.state_at` | 位置、速度及 P 對應的時間；replay 加 start_utc_s |
| `tracking.last_update_t_s` | `tracking.last_update_at` | 最近被接受的新 RSSI 更新時間；預測／拒收不刷新 |
| `tracking.prediction_horizon_s` | 同名 | 預先設定失聯預測期限，0–300秒內的正值；範例4秒只是接線參數 |
| `tracking.velocity_mps` | 同名 | `[vx,vy]`，同 Local 軸，m/s；不是模擬真值速度 |

原 `last_seen_t_s` 仍是最後收到 BLE 的時間；`position_t_s` 必須等於 state_t_s。**活動追蹤必須推進至 snapshot.t_s**；即使剛收到一包時間是11.8秒，而畫面是12秒，也要先更新11.8再預測到12。

| phase | 輸出規則 |
| --- | --- |
| updated | state_t_s＝last_update_t_s＝該影格t_s；品質通過才可 quality=valid |
| predicted | 最後更新早於目前狀態時間，且未超過期限；quality=stale 或 insufficient，不能 valid。可輸出當下預測均值與P |
| lost | 超過期限或追蹤不可靠；quality=stale／insufficient，保留最後狀態時間，uncertainty=null；不能持續宣稱新範圍 |

如無封包但仍預測，均值按速度移動、P按Q傳播；不能只放大圈而把均值固定。也不能把重播畫面的時間填成最後量測時間，讓舊資料永遠新鮮。

### 5.3 uncertainty

| 原始 snapshots 欄位 | replay 欄位 | 必填語意 |
| --- | --- | --- |
| `kind` | 同名 | `gaussian_xy_covariance` |
| `probability` | 同名 | 例如0.95；合法範圍0.5–0.999 |
| `frame_id` | 同名 | 與場域／position相同的 Local 框架 |
| `at_t_s` | `at` | 與 position_t_s／state_t_s 完全一致；轉換後為UTC |
| `covariance_xy_m2` | 同名 | 2×2、有限、對稱正定，單位m²；保留相關項，單項絕對值≤1e12 |
| `method` | 同名 | 與 tracking.model 一致 |
| `calibration` | 同名 | 先填 model_only；附獨立模擬涵蓋驗證才可 validated_simulation |

不用同時輸出容易互相矛盾的 angle／radius／axes；網頁由完整 C 唯一導出。協方差無效、初始化未完成或多峰時填 null，不填NaN／Infinity／零矩陣，也不搬用舊時刻協方差配新位置。狀態一旦開始，後續保留 tracking；失聯用 phase=lost，而不是突然刪欄位。

## 6. 可直接跑的完整範例與轉換

開啟 [完整 metadata](../../examples/moving-target/fixture/metadata.json)、[四行 snapshots](../../examples/moving-target/fixture/snapshots.jsonl)、[可匯入 replay](../../examples/moving-target/fixture/example-replay.json)。這是**人工指定初值後做解析CV預測的合成格式範例**；不是真實Gazebo／RSSI定位成果，不當精度證據。

第一個 Target 的原始欄位如下（必須放在完整 snapshot.targets 裡；不要將片段當整份回放匯入）：

```json
{
  "id": "T01", "quality": "valid", "last_seen_t_s": 0,
  "position_t_s": 0,
  "position": {"x_m": 20, "y_m": 20, "z_m": 1.45},
  "rssi_dbm": -70,
  "tracking": {
    "model": "cv_contract_fixture_v1", "phase": "updated",
    "state_t_s": 0, "last_update_t_s": 0,
    "prediction_horizon_s": 4, "velocity_mps": [0.4, 0.2]
  },
  "uncertainty": {
    "kind": "gaussian_xy_covariance", "probability": 0.95,
    "frame_id": "ENU_m_example", "at_t_s": 0,
    "covariance_xy_m2": [[4, 1.2], [1.2, 2.25]],
    "method": "cv_contract_fixture_v1", "calibration": "model_only"
  }
}
```

執行位置是儲存庫最外層；需要 Python3.11+ 與已安裝的 numpy。可用 `.venv/Scripts/python.exe` 或你的 Python：

```bash
python examples/moving-target/generate-example.py --output moving-example-new
python scripts/convert-gazebo-replay.py moving-example-new --output moving-example-new-replay.json
```

輸出路徑必須尚未存在，避免覆寫證據。直接匯入附帶的 `fixture/example-replay.json` 不需要執行 Python。專題首頁按「匯入Gazebo回放」，不是選合成示範。

| 影格 | 預期 |
| --- | --- |
| t=0 | T01 updated、原生95%橢圓、T02 unseen；累計盤點1／預期2 |
| t=2 | 無新RSSI；T01 predicted，位置移動且P擴大，last_seen／last_update保持0 |
| t=4 | 仍為期限內預測；候選區域繼續隨狀態傳播 |
| t=6 | lost；保留t=4最後位置，不畫當下橢圓；最近量測距今6秒 |

原始秒數在轉換時加 start_utc_s，成為 replay.timestamp、position_at、state_at、last_update_at、uncertainty.at。WGS84由同一場域原點／旋轉角換算。新版轉換器只驗證／搬運與換座標，**不做追蹤、不調P、不讀truth**。

參考數值函式：[reference_ekf.py](../../examples/moving-target/reference_ekf.py)，含 `cv_predict`、`rssi_observation`、`rssi_update`（Joseph／NIS）。這不是可直接取代整個組員定位器的套件：初始化、時鐘配對、Tag狀態管理、相關誤差、遮蔽／品質與失聯策略由組員完成。

主迴圈接法：

```python
for event in time_ordered_events:
    track.predict_to(event.t_s)  # F、Q，不能重複累加同一段dt
    if event.is_new_ble_packet:
        # 此時拿接收時刻配對航位，不用snapshot時刻的另一個位置。
        accepted = track.update_rssi(event.rssi, event.gnss_position, event.gnss_cov)
        track.last_seen_t_s = event.t_s
        if accepted:
            track.last_update_t_s = event.t_s
    if event.is_snapshot:
        # 由已初始化／可觀測／接受量測／期限決定quality及phase。
        # 輸出同一時刻的mean、velocity、P[:2,:2]；不讀真值。
        write_snapshot(build_native_snapshot(track, event.t_s))
```

上面是組員接點的偽碼，`track`／`build_native_snapshot` 不是已提供的API。多 Tag 封包先按接收時間處理，每個 ID 各自維護狀態；如果有亂序封包，先排序／有界緩衝，或實作固定滯後重播，不能把舊量測直接更新現在狀態。

## 7. 若要沿用現有 LS：另一條可行改法

可用短窗口的4狀態非線性最小平方法，而非整趟固定位置：

$$\mathbf p(t_i)=\mathbf p_k+\mathbf v_k(t_i-t_k),$$
$$\hat{\mathbf s}_k=\arg\min_{[x_k,y_k,v_x,v_y]}
\sum_{i\in\mathrm{window}}\left(\frac{d_i(\mathbf s_k)-\hat d_i}{s_i}\right)^2
+\|\mathbf s_k-\mathbf s_{prior}\|^2_{\mathbf P_{prior}^{-1}}.$$

range residual的一列雅可比是 $[u_x,u_y,\tau_i u_x,\tau_i u_y]/s_i$，$\tau_i=t_i-t_k$。需加入窗口內運動誤差／GNSS誤差、速度先驗、完整4×4 Hessian；XY協方差取完整反矩陣的邊際區塊。只有4筆資料並不保證可觀測／有剩餘自由度估噪聲；未知bias再多一個狀態。

限制：短窗口等速才適用；轉彎須更短窗口／更大過程誤差。連續重疊窗口的結果高度相關，**不要再當獨立位置量測送入另一個KF**，否則同一封包會被重算。若再濾波，必須處理相關性／不重複資訊。這條路徑也輸出同一 tracking／uncertainty 契約；模型名稱另取，例如 cv_window_wls_v1。

## 8. 驗收：怎樣才算移動範圍有效

先驗收格式，再驗收統計，兩者不能混稱：

1. 格式：updated／predicted／lost、時間不造假、原生區域不經靜止模型、1σ／95%／角度／框架／公尺單位一致；新JSON可直接匯入2D、3D及Local圖。
2. 情境：靜止、等速、轉彎、加減速、遮蔽、丟包、長時間失聯及重新取得；同時包含接收但NIS拒收的情況。
3. 真值獨立：同趟 `truth.csv` 用 `[t_s,device_id,x_m,y_m,z_m]`，只供離線評估；不可輸入濾波／初始化／線上參數。
4. 每個對齊時刻的真值誤差 $\mathbf e_k=\mathbf p_{true,k}-\hat{\mathbf p}_k$，區域內指標：

$$I_k=\mathbf1(\mathbf e_k^T\mathbf C_k^{-1}\mathbf e_k\le\chi^2_{2,p}),\qquad
\widehat{coverage}=\frac{\sum I_k}{N_{\mathrm{with\ region}}}.$$

另列 RMSE、P50／P95、平均／P95面積、區域可用率（有區域時刻／全部應評估時刻）、無效／失聯率、位置／速度誤差與延遲。分開列updated與predicted，不只挑有圈且誤差小的時段。

一致性可檢查 XY NEES＝$\mathbf e^T\mathbf C^{-1}\mathbf e$；理想一致高斯下2D期望為2，但相鄰時刻相關，不能把幾百個影格當幾百次獨立試驗。用多趟／多seed／新航線，先分趟報告再彙整；模型選擇／校正與最終評估資料分開。

若涵蓋率不足，先查同步、運動模型、GNSS共同偏差、P1／n、遮蔽與初始化；若要校正P，使用獨立資料估放大因子，再用未參與的資料驗證。不能在測試真值上縮放P後宣稱驗證成功。

## 9. 組員交回清單與責任

請提供一個新資料夾：metadata.json、snapshots.jsonl、轉換後replay、原BLE／GNSS觀測、獨立truth.csv、參數與commit／seed、執行指令、分情境評估表。輸出前自查：

- [ ] 沒有 Target 真值或真實速度進入估計／初始化。
- [ ] 每個新封包只更新一次；無新包只做predict。
- [ ] P與位置同一時刻，預測時間使用正確Δt；長斷訊變lost且不畫當下範圍。
- [ ] 輸出完整XY covariance，不是截斷軸長、RMS、殘差或2σ半徑。
- [ ] 新增欄位通過轉換器，範例可在網頁匯入；沒有手改JSON來掩蓋錯誤。
- [ ] 涵蓋率／可用率／面積與精度分開報告，未驗項目保留未驗。

組員負責動態定位器與實際Gazebo觀測／真值；Codex負責契約、轉換、網頁及整合審查。接收端通過不等於動態演算法驗證完成。目前舊的340影格回放沒有這些欄位，不能事後由網頁補成可信動態範圍；需要組員重新執行／由原始時間序列重跑動態定位器後輸出。
