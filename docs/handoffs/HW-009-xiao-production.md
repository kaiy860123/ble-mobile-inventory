# HW-009：正式XIAO接收與RPi BLE備援

2026-12-10。使用者明確要求現在切換正式服務，定位測試留待Anchor／Target上電後進行。implementation=done，deployment=done，service_switch_validation=passed，positioning_validation=pending。

## 現在怎麼運作

正式ble-inventory為`serial`模式、scanner_id=S01，使用原T02改刷的XIAO透過USB掃描，RPi做定位計算、網頁、資料保存及既有上拋管線。雲端仍停用，沒有建立費用或公開控制端。

系統服務enabled且active；新增`60-input-source.conf`的ExecStart覆寫，不改原unit。RPi Bluetooth／BlueZ保留，serial來源不啟動Bleak掃描。USB斷開時來源顯示錯誤並持續重連；需要時以手動命令切到BLE備援，避免將兩接收器不同模型混用。

兩模式皆保留六Anchor及T01。T02硬體已是S01，不再列入Target預期數。原`config/site.local.json`保留原樣，新增的兩份設定獨立保存：

|模式|設定|模型|
|---|---|---|
|serial／S01|`config/site.serial.local.json`|未校正預設P1=-59、n=2；六Anchor可求解，待實測|
|ble／RPi01|`config/site.ble-backup.local.json`|保留原RPi校正及Anchor開關，去除已改角色的T02；待現場複驗|

兩份標為example以提示尚待現場核對。Anchor座標保留前次配置，S01天線高度只是暫定值，不當本次實測；不得將兩接收器舊模型互套。沒有Anchor實收時不產生假有效位置。

## 一鍵切換（在RPi執行）

```bash
cd ~/ble-mobile-inventory

# RPi內建藍牙備援
sudo bash scripts/switch-rpi-input.sh ble

# 切回XIAO；USB需接上
sudo bash scripts/switch-rpi-input.sh serial
```

USB固定by-id路徑存在`config/private/usb-port.txt`，不依賴可能改號的ttyACM0。換板時明確指定新by-id路徑作第二參數，並更新本地port檔；不能把多塊XIAO任猜為S01。切換會重啟服務／建立新巡查，舊紀錄保留，正在進行的定位路徑須重新開始。

腳本切換前驗設定及裝置，備份既有unit資訊與本覆寫檔；啟動後要求mode、active、physical及input_error皆符合。健康檢查未過會恢復上一個服務命令；本次驗過手動來回切換，**未注入故障驗證自動回退**。無需更動RPi藍牙啟用狀態或重新刷S01來切換接收來源。

## 部署與驗證

僅整合已在RPi舊版後端上跑26案的server.py／cli.py／serial_input.py，新增切換腳本及獨立profile。原核心與其他本機尚未驗收品質提案未整包部署；網頁僅修改掃描器標籤。根目錄原配置與歷史資料保留，精確來源與服務備份在忽略證據`artifacts/hardware/xiao-service-switch/`。

- 實際執行serial→ble→serial，每次健康檢查通過；結束留serial／S01。
- 最後15個逐秒快照皆serial且input_error空，source=physical、expected Target=1；原始USB檔已寫入。
- systemctl enabled／active；從本機讀取正式網頁及API成功，掃描器一般化標籤已顯示。
- 本輪Anchor／T01未上電，visible／inventoried=0；不將服務健康當BLE專題盤點／定位通過。未實際拔插USB、重新開機或故障注入。
- 前次正式切換因僅USB驗證被自動審查拒絕；本次使用者已明確批准先切服務、定位後測，依新授權完成，沒有繞過先前審查。

## 下次定位實驗

確認六Anchor與T01通電、標籤／天線方向、實際Local座標與高度，再量S01天線位置／高度（不是RPi主機位置）。先核對七ID接收與T01盤點，再收多距離S01校正；凍結模型後用新位置驗證，最後用真正移動掃描路徑驗證Target。真值獨立保存，原RPi資料及校正模型保留作對照，不將本輪教室RSSI比較當定位精度結果。
