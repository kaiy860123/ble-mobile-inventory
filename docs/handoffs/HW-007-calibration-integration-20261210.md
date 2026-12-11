# HW-007：四點校正、兩個獨立驗證與RPi整合

- 狀態：資料／最小實作／RPi實驗部署與導入後確認完成；定位精度仍有限，Target平面定位／實際移動尚待驗。
- 負責：Codex；使用者提供實際XYZ／接電與天線操作。沒有啟動暫停的Antigravity heartbeat，也未改Gazebo組員程式。
- 訓練／真值：見report/radio-calibration-20261210.md；T01移動前不評分、A03調整前資料不進本輪擬合、保留點不回流訓練。
- 交付：本地deliverables/03_實驗資料/RSSI校正導入與驗證_20261210及ZIP，SHA256 `3774a52d49b403af896d26b063fe1940b721dcdf2ce90beeb3caba2c8e56a986`，68payload hash／ZIP讀回／CRC通過。
- 模型凍結：b4209a27d639ed9ea7c73b9d6faf689330d2347e03f512b3f7232867c9eb7af2。原評分程式保存於忽略的selector-integration-20261210/frozen-reproduction，可執行reproduce-frozen-holdouts-20261210.py重建，已實際完全重現兩點。
- 新功能：Anchor可選positioning_enabled bool預設true；不丟原始觀測／角色／座標，不影響Target盤點。顯式選擇至少3且非共線；設定頁保存保留此欄位，API回報名單與每Anchor開關。
- 整合驗收：10新案例／完整330非browser通過；本機新實作與RPi舊版最小補丁各358批一致。部署只傳三個最小Python檔與設定，來源SHA鎖定、私密cloud保留。未將其他本機未完成品質原型整包部署。
- 實機：A01/A02/A03/A04/A06求解，A05仍收包／顯示固定座標；兩Target可見與盤點2。驗證點RMSE2.372／3.529m，導入後新資料重播3.821m，實機快照3.886m，缺失數完整保留。
- 回退：artifacts/rollback-selector-trial-20261210.py，先核對目前及備份SHA，遇後續變更拒絕覆寫；getpass不存密碼。原檔／備份路徑／部署明細存忽略的deployment.json。未做故障回退演練。
- 不要直接部署評分腳本的Anchor-only過濾：那是隔離scanner評分；正式實作已在求解層選Anchor，完整保留Target觀測。
- 限制／下一步：仍數公尺誤差／無效解，不標精準完成；品質權重／共識及真實移動路線需另案凍結、新資料驗證。主工作區已有其他未提交修改，未推GitHub／改AWS／韌體；以patch-manifest及來源SHA追溯RPi熱修補，不冒充主分支版本。
