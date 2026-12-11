# 六 Anchor 新場地靜態基準（2026-12-09）

使用者指定開始測試。RPi 固定真值 (1.1,1.0,1.0) m；六 Anchor 座標依同日位置圖與 anchors-proposed.json。真值僅供評估；實際靜止／天線朝向依使用者描述，未獨立追蹤。

本輪保存 180 秒 BLE API 原始回呼（含 manufacturer payload、sequence、RSSI、UTC／相對時間）、原服務觀測批次及每秒左右狀態快照，另留前後設定與備份。六 Anchor 加入設定，RPi 只更新已知高度 1 m；不把 RPi 平面真值當輸入、不調 RSSI 模型或濾波參數。T01／T02 若收到仍保留，因目前真值未知不評精度。

統計逐 Anchor 回呼數、RSSI 分布與收包 gap；RPi 按唯一 position_at 與 valid 品質計算平面 MAE／RMSE／P50／P95 及靜止散布，並列全部快照品質／無效原因。不把原始回呼數當空中封包總數、不把有效子集誤差當正式成功率。單點資料只屬新場地基準，不能證明模型跨場地改善。

執行：`artifacts/test-six-anchor-static-20261209.py`；彙整：`artifacts/summarize-six-anchor-static-20261209.py`。原始主機與附近設備資料留忽略區；交付資料僅本地保存。若中斷，保留 partial 原始檔且不冒充完整 180 秒。
