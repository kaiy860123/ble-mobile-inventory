# 操作說明

2026-12-14核對：最後有實機驗收紀錄的RPi版本為v0.3 marker貼紙Demo（預設10秒，另可5秒／自動穩定），使用XIAO USB S01；舊完整頁在/legacy/分頁，原serial及ble整體模式也保留。其他BLE匿名開關與S01新韌體已驗，見[HW-010](handoffs/HW-010-marker-demo.md)。v0.4其他BLE定位已完成本地測試，尚未部署RPi，見[HW-011](handoffs/HW-011-other-ble-localization.md)。本輪無法連上已知主機，不將歷史版本視為即時狀態。切換執行`sudo bash scripts/switch-rpi-input.sh ble`或`serial`，細節及驗證範圍見[HW-009](handoffs/HW-009-xiao-production.md)。S01校正、天線位置與Anchor／Target定位仍待實測；完整缺口與驗收順序見[軟韌體自檢](reviews/RPi-XIAO-self-audit-20261214.md)。下方原BLE流程保留作安裝與歷史參考，不代表目前預設來源。

## Windows 本地展示

需要 Python 3.11+、Node.js 20+。首次執行：

```powershell
./scripts/setup.ps1 -PythonPath 'python'
./scripts/run-local.ps1
```

開啟 `http://127.0.0.1:8080`。預設是合成觀測（非硬體或 Gazebo），畫面會明確標示。可開始／結束任務、選設備、匯出 CSV／回放。切換實驗回放可載入包含範例 WGS84 原點與旋轉角的紀錄，僅示範底圖功能，不代表實際設備在該地點。

已有 Python 環境時：

```powershell
./.venv/Scripts/python.exe -m ble_inventory.cli serve --mode demo --port 8080
```

## Raspberry Pi

前置：RPi OS 已連網、Python 3.11+、venv、BlueZ 與藍牙可用。若缺少套件，使用 RPi 的套件管理工具安裝 `python3-venv`、`bluetooth`、`bluez`。

1. 在 RPi 的 Raspberry Pi Configuration／`raspi-config` 啟用 SSH，確認自己的使用者名稱與 IP，設定 SSH 金鑰。
2. 本機產生已建置網頁的部署套件：`python scripts/package-project.py`。
3. 執行 `python scripts/deploy-rpi.py <RPi-IP> --user <帳號> --install-service`，透過既有 SSH 驗證傳送並安裝。若使用密碼登入，加入 `--password-auth`，只在終端隱藏提示輸入，密碼不作命令參數或保存。首次需先以正常 SSH 完成主機金鑰信任，部署器拒絕未知或不符的主機金鑰。
4. 在 RPi 編輯 `config/site.local.json`，填入量測得到的座標、天線高度與校正參數。
5. 在 RPi 執行 `.venv/bin/python -m ble_inventory.cli serve --mode ble --host 0.0.0.0 --config config/site.local.json`。
6. 同 Wi-Fi 的手機／電腦開啟 `http://<RPi-IP>:8080`。

需開機自動執行時，在 RPi 執行 `bash scripts/install-service.sh`。若已存在 `config/private/site.cloud.json`，服務改用該設定。檢查 `journalctl -u ble-inventory -n 100 --no-pager`。不把本地 8080 埠直接公開到網際網路。

若 RPi 對外下載慢，可在 Windows 準備符合實機 Python 版本的離線套件：

```powershell
python scripts/download-rpi-wheels.py --python-version 313
python scripts/package-project.py --wheelhouse deliverables/04_程式與部署/rpi-wheels
python scripts/deploy-rpi.py <RPi-IP> --user <帳號> --password-auth --install-service
```

`313` 代表 CPython 3.13，其他版本需改為實機版本。套件在 `deliverables/` 本地保存，不提交 GitHub。範例設定 `configuration_status=example` 會提示場地尚待實測；完成座標與校正後再改為 `measured`。

## XIAO 刷機

一次只連接並辨識要刷的設備；腳本不猜 COM port：

```powershell
./.venv/Scripts/python.exe scripts/flash-device.py A01 --port COM5
```

目前8塊配置為A01–A06六個Anchor、T01一個Target、S01一個USB掃描器；S01由原T02改刷，不能同時計作T02發射器。A05／A06已有先前刷機與六Anchor收訊紀錄。T02／T03編譯環境保留供其他配置，不代表另有兩塊設備。Anchor座標存在場地設定，沒有寫入XIAO。`firmware/platformio.ini`固定工具鏈與NimBLE版本；本輪11個環境編譯通過，但未重新刷機。若工具鏈下載失敗，保留錯誤並重試或改用CI編譯產物；不得把編譯成功當作實機驗收。

## 現場校正

1. 所有天線先採固定高度與方向，記錄外接天線擺放。
2. 量測 Anchor Local 座標及各設備高度；若有地理參考，設定 WGS84 原點與 `rotation_deg`。
3. 建立 CSV：`device_id,distance_m,rssi_dbm`；每設備至少六筆，距離至少涵蓋二倍範圍，建議多距離重複量測。
4. 執行 `python scripts/calibrate-rssi.py <樣本.csv>`，檢查結果並加入場地設定對應設備的 `rssi_at_1m_dbm`／`path_loss_exponent`。
5. Target保持靜止；移動S01掃描天線並保持USB連接，RPi作中央處理。12點法須先實測各貼紙天線XYZ；舊Anchor反向定位模式與12點法分開記錄。單一直線不足以穩定定位未知目標，不能沿用原RPi藍牙接收器的校正當作S01校正。
6. 量測 Target 參考位置另存評估資料，不放入定位器的 Target 設定。

## 紀錄與失敗處理

- 每任務自動分 run_id，原始觀測與 manifest 在 `data/raw/`，結果在 `data/processed/`。
- 未接 AWS 時本地照常運作；公開端超過 10 秒未收資料會提示中斷。
- 無效解保留最後有效位置與時間，顯示原因。
- 底圖需要網路；未地理對準時可用 Local，底圖失敗可切回 Local。
- 回放檔案目前限制 50 MB、20,000 影格；大型實驗請分任務記錄。完整原始 JSONL 仍保留在 RPi。
- 2026-11-28 實機紀錄已整理為可匯入 JSON，位於 `deliverables/03_實驗資料/實機實驗回放_20261128/`。先匯入 `01_移動巡查_當時記錄.json`，拉回時間軸起點再播放；完整檔案選擇與當時快照／歷史重算區別見 [實機回放說明](handoffs/HW-replay-howto.md)。不要用「載入示範」代替實機紀錄。
- 問題寫入 `docs/issues.md`，驗證寫入 `docs/test-log.md`，不得把合成測試當成實機精度報告。

AWS 操作另見 [aws-deployment.md](aws-deployment.md)，Gazebo 串接見 [contracts.md](contracts.md)。
# 場地／Anchor 座標設定（新版）

在 RPi 本地即時頁面按「場地／Anchor 座標設定」，依現場量測填入各 Anchor 的 Local X/Y/Z、公尺範圍及天線高度。有 WGS84 原點及方向時可開啟地理對準，設定緯經度、橢球高與 Local X 自正東逆時針旋轉角；Anchor 可改用 WGS84 輸入。

按「計算預覽」檢查 Local 與經緯度結果，再「保存並開始新巡查」。保存會備份原設定、寫入啟動時指定的設定檔，並建立新 run_id；舊紀錄保留。變更欄位後須重新預覽。遇到版本衝突先另行記錄修改，再重新載入。取消不保存。

GitHub Pages／AWS 觀看模式不提供遠端編輯。此功能須部署新版才會在 RPi 出現；本次部署狀態見 TEST-012。XIAO 封包沒有 Anchor 座標，移動 Anchor 後更新此介面即可，無須重刷韌體。

2026-11-28：TEST-031 已將新版部署至 RPi，座標欄位與不寫入預覽已實際開啟驗證；場地仍為示例值。開始實測前先量測四 Anchor 與天線高度，再保存新巡查。六設備接收已於 TEST-030 通過，詳見 docs/testing/physical-checklist.md。

## 靜止 RSSI 比較基準（2026-12-03）

後續測移動前先讀[靜止基準索引](testing/rssi-baseline-index.md)。三段180秒原始資料、固定六種pipeline、結果／參數與來源快照已封存在本地deliverables/03_實驗資料/靜止RSSI比較基準_20261203/及同名ZIP（TEST-055）。使用包內future-motion範本記錄條件、起停與獨立真值；移動資料含真實RSSI變化，不以整段std最低當最好。完整位址／主機證據留本地忽略區。
# 2026-12-10實驗配置與回退

TEST-068–070：四點RSSI校正候選通過兩個新位置的離線改善比較後，以最小補丁整合到RPi並完成原位180秒確認。定位可用名單為A01／A02／A03／A04／A06；A05僅設 `positioning_enabled=false`，仍收訊、記錄及顯示座標，沒有刪除或改成Target。兩Target盤點保留。濾波仍median3＋EMA(.65)，不是前輪median9候選。

此為可回退實驗配置，仍有數公尺誤差及無效解，不能標成最終精度驗收。原程式／設定備份及SHA、補丁／部署收據、原凍結環境在本地忽略的 `artifacts/hardware/selector-integration-20261210/`。只部署RPi原版上的三個最小Python檔與設定，未把本機其他未完成品質提案整包部署。補丁ID及精確來源以 `patch-manifest.json` 為準，不假稱GitHub主分支已同步。

需要回退時由Codex執行本地 `artifacts/rollback-selector-trial-20261210.py`，先核對目前來源／備份SHA才還原；若實機之後有新設定變更會拒絕覆寫，須先審查合併。密碼以getpass輸入、不保存。回退不刪除原始觀測／歷史run；本輪沒有演練故障回退，不將程式碼存在當成演練通過。

導入前凍結結果可執行 `artifacts/reproduce-frozen-holdouts-20261210.py` 在保存的舊程式環境重建；不須回退正在服務的程式，不覆寫原評分。完整資料／圖與限制見本地 `deliverables/03_實驗資料/RSSI校正導入與驗證_20261210/`。

## GitHub同步發布規則（2026-12-11）

使用者要求修改同步發布至GitHub。完成修改後先跑受影響檢查及建置、檢查秘密與發布清單，再提交／推送main；ci-pages.yml會驗證並部署Pages，需核對Actions結果與線上資產。未完成、失敗或未部署狀態如實保留；不得因同步而啟用實驗性功能、改RPi／AWS或上傳憑證及原始實驗／課程附件。公開程式、設定範例、測試及文件依gitignore同步；本地deliverables／artifacts維持原存放規則，另以明確挑選的合成圖片提供公開UI預覽。

公開網址：https://kaiy860123.github.io/ble-mobile-inventory/；教室可操作模擬為`?view=classroom`，marker-preview.html轉至該頁。現場採樣／私密設定仍在RPi，Pages不提供USB採樣控制。UI的GitHub發布不代表RPi已部署；RPi連線限制另見ISSUE-053及TEST-099。

## GitHub整合互動展示（2026-12-11）

首頁提供Gazebo流程與教室實驗兩分頁。`?view=classroom`可直達教室；原marker-preview.html轉至此頁。Gazebo預設讀取組員回放，合成12目標另可切換；教室互動採用瀏覽器合成資料，不需RPi、Web Bluetooth、AWS登入或額外服務。1／5／10倍為展示速度，採樣5／10秒是模擬時間；缺測不補值。

原控制台／一般回放為operations.html，RPi服務根路由優先送該檔以保留現場功能。新首頁只對獨立合成狀態提供互動，不放寬公開端對RPi設定的控制；CI先build再完整pytest。來源與操作詳docs/design/interactive-showcase.md。

本地可用`npm ci`、`npm run build`後，`python -m http.server 8085 --bind 127.0.0.1 --directory web/dist`開展示。原RPi配置／raw／salt與雲端憑證不參與公開模擬；實機部署仍另按既定驗收。


### 3D展示與組員回放

首頁按「組員回放（6目標）」載入340影格，播放／拖曳看座標更新。3D預設航照＋真實DEM，右鍵旋轉；無聯網或WebGL可切「Local平面圖」，資料不受影響。補充RSSI模型範圍開關不改原位置，缺prior／過期不出範圍。新內建飛行12目標、教室10設備；如果瀏覽器留有舊四設備紀錄，按「重設本輪」再自動採滿12點，舊匯出不被改寫。


### R47：預設來源／視角操作

現在無須手動按組員載入：開頁即讀340影格，按播放即可。資料來源選單可切合成12目標；重新開始保留目前來源，重新整理恢復組員預設。下載失敗會停在錯誤，可重試或自行選合成。2D航照和Local網格是不同選項；3D無WebGL先回2D航照。主要座標先WGS84，缺少才Local。進階靜止候選範圍預設關閉；可展開旁邊說明再決定使用。
