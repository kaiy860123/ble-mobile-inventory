# HW-006：新場地靜態RSSI測試與優化交接

- 來源／責任：使用者提供位置與靜止狀態，Codex採集／離線比較／審查；無Antigravity或Gazebo變更。
- 狀態：原始資料保存與六流程離線比較完成；RSSI波動改善可重現，定位候選拒絕部署，非整體定位驗收通過。
- 前置：TEST-060六Anchor新XYZ與SSH，TEST-061 RPi固定(1.1,1.0,1.0)m首輪基準。
- 最新真值：T02(2.8,2.0,0.95)可用於前輪／新輪；T01(2.35,0.95,0.85)只用新輪。舊檔唯讀加addendum，不倒填移動前T01真值。
- 實作／設定：僅Target已知高度更新並備份重啟，RSSI參數仍−59dBm／n=2，M3＋EMA(.65)；平面真值未進定位器。Cloud與原觀測保留，未部署新核心。
- 命令：`artifacts/test-rssi-six-anchor-20261209.py`錄180秒；`artifacts/compare-project-rssi-static-20261209.py`處理兩輪；`artifacts/package-rssi-static-optimization-20261209.py`封裝、`artifacts/finalize-rssi-static-20261209.py`重繪缺字並核hash。
- 驗收／測試：TEST-062；102相關測試通過、CSV統計與ZIP每payload重算相符。完整數值／限制見 `../report/rssi-static-optimization-20261209.md`。
- 結論：新輪M9＋EMA(.25)的六Anchor std中位2.143→1.291dB（−39.8%），T02測距RMSE1.930→1.371m；RPi RMSE5.061→5.413m，共同時點亦更差。只保留離線候選。
- 交付：本地deliverables/03_實驗資料/RSSI靜態優化驗證_20261209/及ZIP（含原始回呼／觀測／狀態、真值、無cloud設定與逐點比較）；ZIP SHA256 `172c38e0aaab84b8cc2b3a91e6f2a5eadc26d17f7aced9487db519a0aa10cd47`。
- 下一步：使用者核對A01／A03實體標籤及朝向；多點校正與新位置驗證後再決定可回退部署。不使用本點真值把每設備測距硬調到正確答案。
