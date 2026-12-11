# AG-006 任務交接結果

- 任務 ID／標題：AG-006 — 定位品質模組獨立驗證測試與未來實測評估協議
- 交付者／審查者：Antigravity ／ Codex
- 狀態：ready_for_review
- 基準 commit：`07420b9dd02c2c485eadae92619925d2bc52b3f7`（保留既有 AG-002 等交付）
- 工作分支／交付 commit：Codex 預先建立之 AG-006 工作分支（本階段僅使用內建檔案讀寫工具，未執行任何 git／終端／命令／MCP／瀏覽器操作）

---

## 一、需求與驗收對應

- 背景與邊界：
  - 本任務對應 Codex 同步開發之定位品質核心模組（`ble_inventory.quality`）與 `InventoryEngine` 的可選 `localization_quality` 設定，由 Antigravity 依 API 契約撰寫獨立驗證測試與未來實測預先規劃協議。
  - worker 基準尚未包含 `src/ble_inventory/quality.py` 屬預期現象；測試直接匯入 `ble_inventory.quality` 四項承諾介面，未自行修改 API、未修改 `src/` 或 Codex 工作檔案，也未使用 `skip` 隱藏缺項。
  - 所有既有四 Anchor 實測資料均已用於診斷，於文件中明確標記為 `development_replay`，不再宣稱為未看過的保留集；六 Anchor 新布局尚無實測原始資料，所有合成幾何與故障注入測試皆明確標示 `synthetic`（`source = "simulation"`），絕不反算舊 RSSI 充當新實測，也不將舊場地座標套用至新布局或要求現在接線。
- 允許修改範圍（嚴格遵守，允許前綴為空）：
  - `tests/test_quality_independent.py`
  - `docs/testing/prospective-quality-protocol.md`
  - `docs/handoffs/AG-006-result.md`
- 實際新增／修改檔案（僅此 3 檔）：
  1. `tests/test_quality_independent.py` — 獨立數學驗證、故障注入與 `InventoryEngine` 旗標不變量 pytest 套件。
  2. `docs/testing/prospective-quality-protocol.md` — 白話版未來實測與定位品質消融預先評估協議。
  3. `docs/handoffs/AG-006-result.md` — 本交接報告。
- 介面或資料格式影響：未修改任何 `src/`、`config/`、`scripts/`、`firmware/`、`web/` 或既有 schema／測試檔案；僅依 Codex 承諾契約新增獨立驗證測試與協議文件。

---

## 二、交付內容摘要

### 2.1 `tests/test_quality_independent.py`
直接匯入 `ble_inventory.quality` 之 `range_sigma`、`solve_quality`、`PositionTracker`、`geometry_score` 及既有 `InventoryEngine`、`SyntheticSource`、`load_config`、`validate_batch`、`multilaterate`，共涵蓋 14 組測試函式（含參數化案例）：

1. **`range_sigma` 獨立手算與輸入驗證**：
   - `test_range_sigma_hand_calculated_first_order_propagation_and_height`：獨立手算 $d=10\text{ m}, n=2, \sigma_r=2\text{ dB}$ 之一階誤差傳遞值 $\ln(10)$，驗證極小正底限精確值、預設 `floor_m=0.75` 合理區間（相容 `max` 與 `hypot` 底限組合）、固定高度 3-4-5 三角形（$d=5, |\Delta h|=3 \Rightarrow \rho=4, \sigma_\rho = 0.625\ln 10$）與正負高度差對稱性、近高度退化放大、`rssi_sigma_db=0` 精確落於正底限，以及對距離／雜訊／路徑損耗指數之單調性。
   - `test_range_sigma_rejects_invalid_inputs`：以 21 組參數化案例驗證非正距離／指數／底限、負 `rssi_sigma_db`、非有限數值（`nan`/`inf`）以及未滿足 $d > |\Delta h|$（含等號與負高度差）皆拋出 `ValueError`。
2. **`solve_quality` 獨立幾何、權重、共識與異常驗證**：
   - `test_solve_quality_exact_geometry_fields_and_covariance_proxy`：檢查函式簽章不含真值參數、精確三角幾何回復已知座標、完整欄位契約（`x_m`/`y_m`/`residual_m`/`samples`/`geometry_condition`/`covariance_m2`/`selected_indices`/`excluded_indices`/`all_residual_m`/`link_weights`），並驗證 `covariance_m2` 為對稱半正定 2×2 局部代理矩陣且隨 `sigmas` 放大。
   - `test_solve_quality_weighted_and_age_weighted_beat_uniform_on_low_trust_outlier`：針對單一低可信（大 `sigma`）或過舊（低 `age_weight`）的 `+1.4 m` 偏離鏈路，驗證加權解與年齡加權解到已知真值的水平誤差皆顯著低於等權解及舊 `multilaterate`，且離群鏈路權重最低。
   - `test_solve_quality_consensus_excludes_single_outlier_with_five_or_six_anchors`：驗證六 Anchor 無異常時不排除；六 Anchor（5 支持＋1 個 `+8.0 m` 離群）與五 Anchor（4 支持＋1 個 `+8.0 m` 離群）於 `consensus=True` 時正確排除該單一離群點、`all_residual_m > residual_m`，且座標精確回復。
   - `test_solve_quality_consensus_guards_four_anchors_multi_outliers_and_collinear_subset`：驗證四 Anchor 即使含 `+8.0 m` 離群也絕不排除以防 3 點偽造低殘差；六 Anchor 含兩點大離群時至多排除 1 點（支持數 ≥ 5）；五 Anchor 中唯一打破共線之點不得被排除成退化共線子集。
   - `test_solve_quality_rejects_degenerate_and_invalid_inputs`：驗證少於 3 點、共線、低於 `min_baseline_m`、長度不符、非正／非有限距離或 `sigmas`、以及超出 `(0, 1]` 之 `age_weights` 皆拋出 `ValueError`。
3. **`PositionTracker` 平滑、拒絕、失聯重捕獲與時序驗證**：
   - `test_position_tracker_smoothing_rejection_and_gap_recapture`：驗證首筆量測必接受且回傳全部承諾欄位、零均值交替抖動下濾波後 RMS 散布低於原始量測且保留 `raw_x_m`/`raw_y_m`、大幅突跳被 `innovation_gate` 拒絕且不拉偏狀態、正常量測可接續、以及超過 `max_gap_s` 斷訊後重置（`reinitialized=True`）並成功重捕獲新位置。
   - `test_position_tracker_enforces_strict_timestamps_and_valid_inputs`：驗證非法建構參數、相同與倒序 `timestamp`、以及畸形／非有限 `xy`/`timestamp`/`variance_m2` 皆拋出 `ValueError`。
4. **`geometry_score` 獨立手算、包圍對比與退化檢查**：
   - `test_geometry_score_hand_calculated_and_layout_comparison`：獨立手算正方形中心（`1.0`）、8×6 矩形 3-4-5 中心（`25/24`）、正六邊形中心（`sqrt(2/3)`），並驗證六 Anchor 包圍布局分數顯著優於同側近共線布局。
   - `test_geometry_score_degenerate_returns_inf_and_invalid_raises_value_error`：驗證共線視線、重合 Anchor、以及格點與 Anchor 重合皆回傳 `+inf`；非有限或錯誤維度輸入皆拋出 `ValueError`。
5. **`InventoryEngine` 可選 `localization_quality` 等價性與安全不變量**：
   - `test_engine_default_and_explicit_disabled_quality_are_identical_on_existing_fixture`：使用既有 `tests/fixtures/observations.jsonl`（90 批）與 `config/site.example.json`，驗證「省略 `localization_quality`」、「`enabled=False`」與「`enabled=False` 但五個 flags 皆 `True`」三者在全部 90 批與超時 `stale` 快照的數值、計數與狀態完全等價。
   - `test_engine_quality_flags_preserve_source_counts_truth_rejection_and_stale_behavior`：對 `enabled=True` 單獨開啟各別 flag（`weighting`/`age_weighting`/`consensus`/`tracking`/`target_quality`）、全關與全開共 7 種組合，於合成六 Anchor 巡查（含單點尖峰、`T02` 停播、Anchor 不足失聯）下驗證 `source`、去重盤點計數、內嵌真值與亂序拒絕、失聯狀態以及**不因追蹤預測偽造新 `position_at`**，且不假定每項 flag 在所有場景下皆必降低真實誤差。
   - `test_synthetic_source_and_fixture_truth_isolation`：驗證 `SyntheticSource` 與既有 fixture 觀測皆標示 `simulation` 且與獨立真值完全分離。

### 2.2 `docs/testing/prospective-quality-protocol.md`
以白話與工程查核表完整規劃未來新場地實測與演算法消融流程，明確涵蓋：
- 舊四 Anchor 實測統一標記 `development_replay`（不再稱未看過保留集）；六 Anchor 新布局尚無實測，不套舊座標、不反算舊 RSSI、目前不要求接線或改 RPi。
- 固定同一唯讀原始觀測檔冷啟動重播之完整 12 組消融矩陣：`baseline-only`、5 組 `single-on`、`all-on`、5 組 `leave-one-off`（並與 AG-005 四／六 Anchor 數量消融分開）。
- 完整可追溯欄位：`raw_sha256`、`config_sha256`、`truth_sha256`、`code_commit_sha`、`source`、`dataset_role`、`layout_version`。
- 事前登記評估格點與新鮮度視窗（未登記則正式成功率標「未提供」，不拿原始批數當分母）。
- 六大指標（靜止抖動、移動誤差、有效率、轉彎延遲、恢復能力、盤點召回率）與防作弊規則，明確規定**無 RPi 動態真值即不報 RPi 移動誤差**。
- `development_replay` / `tuning_dev` / `prospective_holdout` 三段資料分離、凍結參數後才驗收獨立新資料、失敗紀錄完整保留且退化候選預設不自動啟用。

---

## 三、測試與驗證狀態

> **本階段測試未執行，由 Codex 接續。**

- 測試環境／版本：本階段屬純編輯交付階段（依派工規則禁止使用命令、終端、shell、MCP 或瀏覽器工具），且 worker 基準尚未包含 Codex 開發中之 `src/ble_inventory/quality.py` 與 `engine.py` 變更，因此未執行 `pytest`。所有匯入路徑、API 簽章、手算公式與邊界條件均已逐行靜態核對，不宣稱測試通過。
- 預計由 Codex 整合核心後執行之命令：

```powershell
# 1. 執行本次新增 AG-006 獨立驗證測試
python -X utf8 -m pytest -v tests/test_quality_independent.py

# 2. 執行全專案 Python 回歸測試
python -X utf8 -m pytest -q
```

- 未執行項目及原因：
  - `pytest` 單元測試與全專案回歸均未執行（編輯交付階段禁用終端／命令工具，且需與 Codex 實作的 `ble_inventory.quality` 及 `InventoryEngine` 整合後由 Codex 接續執行）。
  - 六 Anchor 實機收包、場地重排量測與未來獨立保留集實驗均未執行（依最新指示本輪不要求接線、不觸碰 RPi／AWS／帳號設定）。

---

## 四、限制、合併注意事項與後續動作

- 剩餘限制／阻塞：
  1. 本階段測試未執行，須待 Codex 將 `ble_inventory.quality` 與 `InventoryEngine` 的 `localization_quality` 整合後執行 `tests/test_quality_independent.py` 與全專案回歸。
  2. `tests/test_quality_independent.py` 中所有六 Anchor 幾何與故障注入資料均為 `synthetic`（`source = "simulation"`），僅驗證契約與數值性質，不代表任何實機或 Gazebo 精度改善。
  3. 關於 `range_sigma` 的底限合併方式，測試已以極小正底限精確核對純一階傳遞公式、以 `rssi_sigma_db=0` 精確核對底限，並以預設 `floor_m=0.75` 的上下界同時相容 `max(sigma_rho, floor_m)` 與 `hypot(sigma_rho, floor_m)` 兩種合理實作；若 Codex 實作有任何細部欄位型別（如 `all_residual_m`、`link_weights` 長度）或例外訊息差異，請於整合審查時核對契約。
- 合併注意事項與還原方式：
  - 僅新增 3 個白名單檔案，未更動任何既有程式、設定、韌體、AG-002 交付或實測資料，亦不涉及 RPi／AWS 部署。
  - 還原方式：刪除新增的 3 個檔案即可完整回到基準 `07420b9dd02c2c485eadae92619925d2bc52b3f7`。
- 報告／進度需更新處（交由 Codex 驗收後統一處理）：
  - `docs/progress/state.json`（並執行 `scripts/render-progress.py`）
  - `docs/test-log.md`（補記 Codex 執行 `tests/test_quality_independent.py` 與全專案回歸之實際結果）
- 下一個具體動作：
  - 由 Codex 合併其 `ble_inventory.quality` 與 `engine.py` 變更後，執行 `tests/test_quality_independent.py` 與全專案回歸並進行審查；待後續使用者完成六 Anchor 新場地實測錄製後，再依 `docs/testing/prospective-quality-protocol.md` 執行選參與獨立新資料驗證。

狀態：ready_for_review
