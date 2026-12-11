# SIM-WEB-REPLAY：Gazebo結果轉Web回放

- 交付／審查：Codex；2026-12-10；狀態verified僅限離線轉換與合成Web接線。基準07420b9dd02c2c485eadae92619925d2bc52b3f7，main工作樹未提交；保留既有差異。
- 需求：依使用者指示先回放與操作說明，再AWS；完整欄位與命令見[組員操作說明](Gazebo-Web操作說明.md)。
- 範圍：新增src/ble_inventory/gazebo_replay.py、scripts/convert-gazebo-replay.py、examples/gazebo-web/generate-example.py、tests/test_gazebo_replay.py、tests/browser/test_gazebo_replay_browser.py、兩份handoff；修改web/main.js與需求／契約／tasks／issues／test-log／progress及deliverables入口。無其他負責人模型或正式部署變更。
- 介面：新離線結果格式，不改舊observation v1.0。輸出現有replay 1.0，原Web可匯入；新增來源與模擬時間標示限本機新版。
- 驗證：TEST-079，16新增Python、381完整非browser、6JS、build、真實Chromium匯入／播放／拖曳／選取／stale皆通過。版本Python3.12.10／Node22.23.2；完整命令及先導失敗見test-log。ISSUE-050修正載入競態。
- 證據：artifacts/gazebo-web/example-replay.json、browser-stale.png、可攜交付validation.json。全部合成接線，不替代Gazebo精度驗收。
- 限制：20,000影格／50MB、單任務單定位方法、Local座標、無真值疊圖／協方差圖／Cloud歷史；TTL僅防舊資料冒充目前狀態，不驗證定位器品質門檻。
- 部署：未推GitHub／改公開站／RPi／AWS；執行轉換器不需套件或憑證。回復時移除本輪新增工具及精確Web差異，不回退整個已有其他工作的檔案。
- 下一步：組員交一個scenario／seed／estimator的兩檔、原始觀測／獨立真值／模型版本；Codex核對與Web畫面一致後，才接AWS專用發布通道。
