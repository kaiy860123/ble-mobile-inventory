# HW-016：移動目標原生範圍交接

Codex整合／審查；基準eb9a69e，使用者要求組員修改說明及可直接Web的公式／欄位／範例。主文件為Gazebo-移動目標定位範圍修改說明.md；TEST-093本地及正式接收端驗收通過，v0.2交接包已完成。

取得的組員online_ls.py是固定目標法，未修改原始ZIP。建議CV-RSSI EKF並列動態窗口LS替代，說明GNSS／高度誤差、NIS／Joseph、Q單位、可觀測／多峰、初始化與真值隔離、概率涵蓋率驗證。

Codex已新增moving-target-uncertainty-v1的tracking／uncertainty、欄位schema、嚴格converter與JS驗證、原生2D高斯橢圓呈現；native不走static補充，即使沒有區域也不代填。legacy檔與教室／原控制台相容，default340影格不改。converter可按原場域georeference自動產生WGS84；reference_ekf只提供數值函式，不是組員完整追蹤器。

416Python／23JS／build及真實browser通過；參考公式數值、schema、時間、對稱正定、失聯與異常拒收皆驗。合成4影格只是格式接線，不宣稱Gazebo或實機移動精度。分享包需保留src支援模組與完整範例；CLI隔離驗證後封存hash。

影響src/ble_inventory/gazebo_replay.py、新tracking_contract、src/contracts、web/state／tracking-contract／flight-geography／showcase及examples/tests；Codex統整接收介面，組員Gazebo工程與實際定位器不動。RPi／AWS／Antigravity不部署或啟動；新增組員模型todo，不能將契約完成當SIM-MOVING-ESTIMATOR完成。

回退只回本任務來源提交，保留原始資料與舊回放。下一步交給組員重跑動態定位器，再用新原始觀測與獨立真值驗收P／coverage。


TEST-093正式發布：來源54f4587＋b7a8797／d82af4f，Actions run34（48795167859）verify-build與publish成功。正式網站實際匯入交接4影格合成範例，原定位器covariance→原生區域、2D／3D呈現、更新／運動預測／失聯、最後量測6秒及停用static補充均通過，JS例外0、RPi API0。13個相關建置資產／模組SHA精確一致，入口／CSS／字型HTTP200。證據artifacts/moving-web-production.json、moving-assets-verification.json、moving-entry-verification.json。最後QA另補GeoJSON首尾頂點完全相同與未偵測T02標籤，Node23、native browser1重驗通過。範例是synthetic格式接線，不是組員動態Gazebo性能。

v0.2正式交接包保留v0.1草稿不改寫；加入發布驗收並同步文件中GNSS／固定高度誤差相關性說明，未改演算法計算。實際組員動態定位器與真值涵蓋驗證仍是todo，不因接收端完成而升級。
