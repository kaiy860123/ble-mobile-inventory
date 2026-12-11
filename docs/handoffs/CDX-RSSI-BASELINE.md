# CDX-RSSI-BASELINE：靜止資料封存及移動比對入口

- 任務／驗收：使用者要求記錄實驗數據以供後續移動RSSI比對；Codex整理及驗證，狀態verified限封存，未開始移動測試。
- 基準：main `07420b9dd02c2c485eadae92619925d2bc52b3f7`，未提交；其他未提交變更保留。
- 修改範圍：新增docs/testing/rssi-baseline-index.md、本交接；追加runbook／tasks／test-log，更新progress；本地deliverables資料包及artifacts驗證腳本／收據。無核心／設定／部署介面變更。
- 交付：deliverables/03_實驗資料/靜止RSSI比較基準_20261203/及同名ZIP，基準ID static-rssi-20261203-v1。3段180秒、111103回呼、18列六流程×三run總表、187278筆有效秒窗濾波輸出，完整來源與參數／協議／原始資料保留。
- 檢查：TEST-055，原始byte不變、41複製來源hash相符，49payload全數SHA256、ZIP CRC與讀回hash通過；static_03重算與既有6種結果一致。Python3.12.10／NumPy2.5.5，未重跑全庫（無產品程式修改）。
- 證據：artifacts/hardware/rssi-baseline-archive-verification.json、包內manifest.json／SHA256SUMS.txt；ZIP hash b6bb1037b14168b3ed29ab84e5826fff2ab73a021fe1c794d0b977572308450d。
- 隱私／限制：含附近名稱、MAC、主機證據的完整包留既定忽略位置，未上傳。未含憑證檔；保存的是BLE回呼，不當空中封包／SNR／遺失率。全部已看過，往後作參考集，不再聲稱新holdout。
- 下一步：依索引及future-motion範本填誰移動、場地、天線、功率／廣播間隔、路線時點及獨立真值，收移動前後靜止段；同一新資料用固定六pipeline比對延遲與有效率。沒有真值就不填RSSI／位置RMSE，不以整段移動RSSI的std最低當最好。
- 還原：原始檔及RPi未改，不需服務回退。資料包已存在時封存器拒絕覆寫，後續另開版本。
