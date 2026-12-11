# CDX-RSSI-DENOISING：固定設備 RSSI 候選實驗

- 交付／審查：Codex；狀態verified（限靜止RSSI實驗、獨立模組及回歸）；部署pending，未驗動態定位精度。
- 基準：main，`07420b9dd02c2c485eadae92619925d2bc52b3f7`；未提交，保留既有未提交品質／GNSS／文件成果。
- 使用者需求：實驗比較盡可能降噪、找出後續適合加入專題的演算法。驗收採靜止波動、相對偏移與合成延遲並列，不以平滑冒充位置精度。
- Codex修改範圍：新增rssi_denoising模組、benchmark CLI、獨立測試、協議／報告／本交接；追加requirements／tasks／methods／issues／test-log、更新progress。原inputs／engine／config與他人既有檔案差異維持原狀。
- 結果：32組設定含兩基準，凍結median9後新收180.139秒；66位址std中位數raw6.968、current4.133、candidate3.012dB，較現行降低27.13%，66位址逐一std均降低。合成無噪階躍延遲4秒、帶噪3／6秒，非現場保證。
- 證據：TEST-053、docs/report/rssi-denoising-experiment.md；完整來源／程式hash與raw在artifacts/hardware/rssi-denoising-20261203，附近位址及憑證不提交。
- 驗證：相關52案passed；沙箱完整回歸有失敗與停滯，確認程序後停止；正常升級執行非browser271案passed（4.54秒）。未將第一輪記為通過，未改測試來掩蓋環境問題。未跑browser／韌體／前端build（本次未改該範圍）。
- 介面：每設備一個CausalRssiFilter，add(timestamp_s,rssi_dbm)，與原add(value)不同；需要明確adapter／選項才可接入，勿雙重濾波，保留raw與實際last_seen。長gap重置，不產生缺測預測。
- 限制：只有同日同地下一段靜止資料，無獨立位置真值或受控發射功率；不報SNR、丟包率或公尺改善。合成動態不能替代移動RPi／牛隻測試，原Gazebo定位器未修改。
- 還原：沒有部署或改RPi設定，不需回退服務。模組預設未接引擎，不更動現行使用者行為。
- 下一步：依既有前瞻協議用專題設備、新靜態點與轉折路徑驗證精度／有效率／延遲；通過後才另做可回退的服務整合。
