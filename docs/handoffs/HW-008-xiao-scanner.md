# HW-008：XIAO USB 掃描接收器第一版

2026-12-10；Codex負責韌體、來源轉接、整合與部署。implementation=done，deployment=pending，physical_validation=pending。目前未刷機或修改現場RPi服務，未派送Antigravity或重啟暫停排程。基於主區未提交版本工作，不冒稱GitHub已發布。

## 結果與版本

- firmware/src/scanner.cpp 與PlatformIO S01環境：被動掃描、接收重複廣播，不啟動Wi-Fi。原main.cpp／A01–A06、T01–T03廣播環境保留。
- src/ble_inventory/serial_input.py：USB輪詢、原始記錄、基本時鐘界線／新鮮度檢查、斷線重試；server／CLI新增serial模式。此模式不啟用RPi BleakScanner。
- 原有定位、盤點、RunStore、網頁及雲端發布管線共用。使用者有既有雲端配置時才依配置發布，不因切換來源自動啟用雲端。
- pyserial以選配套件serial提供。設定範例config/site.serial.example.json為未校正範例，不能覆寫現場site.local.json或宣稱精度有效。
- 調整網頁兩處「RPi天線／掃描器」用詞為「掃描器」，RPi伺服器稱呼保留。

## 使用方式

板子需接原廠外接天線及可傳資料USB線。刷機前先辨識晶片／COM並指定改作S01的板子；八塊全在用時，六Anchor＋一Target＋一Scanner，或五Anchor＋兩Target＋一Scanner。範例僅列T01，不代表已將T02改刷。

```text
# 電腦編譯；刷機時才另加 -t upload --upload-port <已辨識COM>
.venv\Scripts\python.exe -m platformio run -d firmware -e S01

# RPi 專案的 venv 內安裝 USB 選配套件
python -m pip install -e '.[serial]'

# 使用另建且經查核的 S01 場地設定；建議固定 by-id 路徑
ble-inventory serve --mode serial --serial-port /dev/serial/by-id/<XIAO裝置> --config config/site.serial.local.json --host 0.0.0.0 --port 8080
```

首次先用另一埠8081驗證；正式8080由Codex整合部署。服務帳號須可讀寫序列埠（RPi OS通常為dialout群組，變更群組後需重新登入）。同一USB埠僅供一個程式使用，避免serial monitor搶占。

S01設定須使用scanner_id=S01、實際掃描天線高度，保留實測Anchor座標及真正Target名單。另建S01接收器校正模型；本次RPi模型不移植成已校正結果。範例場地標example、cloud停用，使用前須量測核對。

## 協定 xiao-scan-v1

主機每約0.5秒送ASCII `POLL <uint32 request>\n`，接收一行JSON，包含protocol、request、boot隨機啟動識別、uptime_us、dropped、events。每個事件為age_us、rssi_dbm、manufacturer_hex；hex包含公司ID ffff與既有BI payload。只接收11bytes且BI版本／角色／序號有效的專題廣播，不記錄附近一般設備MAC。

韌體128事件定長緩衝，滿時丟棄後來事件並累計dropped，下一回應回報後清零；這個數字只表示韌體緩衝丟棄，不是空中封包遺失率。配合實測吞吐量決定是否調整。

主機核對request、格式、計數、RSSI、事件年齡；往返時間超過0.25秒拒用，超過1秒的事件不輸入定位；斷線／非法回應清空待處理資料並重連。原始回應、host sent/received UTC、RTT逐行保存至data/raw/usb/<啟動run_id>.jsonl。開始新巡查後此USB檔仍延續同次服務啟動檔，按UTC與RunStore資料連結，不假稱每次start都新建USB檔。

引擎每次publish取最新已完成回應，每ID保留最新RSSI，可能略過中間回應，但原始USB檔保留它們。批次timestamp使用主機送／收中點；事件age_us保存在原始檔，第一版未逐筆將不同age事件輸入引擎，仍有最高1秒的事件年齡及傳輸／取樣不確定性。這是粗時間聚合原型，不能當作精準GNSS時間同步或高速移動驗證。相同boot不是永久設備認證，USB連接視為可信本機輸入。

SerialSource以主機遞增批次序號對接既有physical schema，XIAO重啟不沿用其uptime作UTC或倒退引擎序號；RTT時段主機UTC跳動超過0.5秒會拒用。未進行長時間漂移／斷電實機驗證。

## 驗證與限制

TEST-072：S01與A01編譯通過（PlatformIO6.x、espressif32 6.10.0、NimBLE2.3.6）；S01 Flash506516 bytes、RAM29852 bytes。新13個Python案例含格式／RSSI／年齡／RTT拒用、假序列埠斷線重試／原始檔與過時資料、serial服務physical／任務重開；完整非browser343passed。假裝置不是實體USB驗證。

待測：指定板刷機／ID確認、RPi真實USB權限／拔插／重啟、六Anchor與剩餘Target收訊及盤點、長時間RAW寫入、佇列壅塞／USB實際RTT、螢幕開關控制比較、S01獨立校正與凍結後新位置驗證。現有cloud管線仍需實機上雲驗收，未因本版宣稱通過。

回退：停止測試serial服務，沿用原RPi設定與 --mode ble。原RPi模型／設定／歷史資料保持原樣；若已把Target刷為S01，恢復其廣播韌體需依真正原ID重新刷回並核對。

## 2026-12-10 實機進度更新（TEST-075／076）

原T02已核對晶片、完整備份後刷為S01，隔離USB服務驗證通過；因其他專題板沒通電且正式切換遭自動審查拒絕，未切systemd。使用者改做教室環境比較，完成3×120秒、正式03原始USB與分析可重現。測後已回一般S01（整幀JSON修正），10個USB回應有效，RPi仍ble模式。不能把文件前段「未刷機」歷史狀態當最新；原v0.1交付快照不覆寫，最新來源以本次實機證據SHA為準。參見testing/receiver-comparison.md、TEST-076及deliverables入口。

## 最新正式服務切換

2026-12-10使用者明確批准先切換、定位後測；正式已serial／S01，BLE備援來回切換通過。最新狀態與命令以[HW-009](HW-009-xiao-production.md)為準；上述未部署敘述保留作當時歷程。
