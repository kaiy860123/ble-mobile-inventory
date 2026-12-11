# 多階段 RSSI 濾波：凍結後新資料結果

比較42組設定、兩段已看過資料等權選參；本輪新180秒資料只驗證三基準與三組凍結候選。只驗RSSI波動，不代表noise floor、SNR或定位精度改善。

|方法|std中位數dB|中央90%寬度dB|無噪階躍延遲s|
|---|---:|---:|---:|
|raw|7.643|23.100|0.0|
|current_m3_ema065|5.200|16.202|2.0|
|previous_median9|3.688|12.000|4.0|
|m9_ema0.65|3.462|11.577|5.0|
|m9_ema0.25|2.742|8.662|10.0|
|m5_ema0.65|4.520|14.706|3.0|

## 三種延遲門檻的判讀

- fast：m5_ema0.65，相對現行std中位數下降13.08%，相對median9下降-22.55%；新靜止候選門檻通過=False，再降低至少10%門檻通過=False。逐位址優於median9為1/66；相對中位數偏移絕對值中位數0.219dB；帶噪正負合成階躍延遲[3.0, 3.0]秒。
- balanced：m9_ema0.65，相對現行std中位數下降33.42%，相對median9下降6.13%；新靜止候選門檻通過=True，再降低至少10%門檻通過=False。逐位址優於median9為66/66；相對中位數偏移絕對值中位數0.191dB；帶噪正負合成階躍延遲[5.0, 6.0]秒。
- stationary：m9_ema0.25，相對現行std中位數下降47.27%，相對median9下降25.66%；新靜止候選門檻通過=True，再降低至少10%門檻通過=True。逐位址優於median9為66/66；相對中位數偏移絕對值中位數0.385dB；帶噪正負合成階躍延遲[9.0, 24.0]秒。

## 不能只把濾波層數一直加上去

Hampel消融與每組延遲保留於development/hampel-ablation.csv。Hampel可能拒絕負尖峰，卻也可能把真實持續變化當離群而延遲；本輪三個凍結勝出組均是median+EMA，沒有選入Hampel或Kalman。這只說明在本次資料、網格與門檻下未勝出，不代表其普遍無效。

## 重現與限制

- 原始新資料開始2026-12-03T08:56:49.932177+00:00，時長180.151秒、36823回呼；freeze時間2026-12-03T08:56:09.426999+00:00。
- 原始SHA256 78848f16b75b3342ec3555ac20ca57d33709d390680ab3a7d744776a404b99c8；freeze SHA256 d0bcab4df9efd4f351f1b6272fc6b0efdc7bbaed2075a548ae4a50f82f682b92；完整來源hash見freeze.json。
- 主比較完成1秒窗取last-RSSI、位址獨立、缺測不補，暖機10秒；每設備至少60有值秒且覆蓋≥70%。先按位址取統計，再等權中位數。
- 開發集兩段均已看過，包括前輪holdout；本輪新資料只作固定候選驗證，不能再稱舊資料為本輪holdout。
- 新資料無無雜訊RSSI真值，std變小與相對偏移小不能證明定位誤差減少。合成延遲採1Hz ±12dB步階、連續3點進入新值±2dB；不是實機移動延遲保證。
- 靜止優先較平滑，但約10秒反應延遲可能不適合移動掃描器；不要因Target不動就假定RPi與Target之間RSSI也不變。
- 沒有關閉原服務、改參數、配對或部署；類別只供獨立比較。服務接入須選單一明確pipeline，不在未知濾波的後面再疊加。
- 程式：src/ble_inventory/rssi_cascade.py、scripts/benchmark-rssi-cascades.py；協議docs/testing/rssi-cascade.md。完整JSON與CSV在本資料夾。

## 執行證據與後續接入

- TEST-054：`.venv/Scripts/python.exe -X utf8 -m pytest -q tests/test_rssi_cascade.py tests/test_rssi_denoising.py tests/test_engine.py`：101passed（0.34秒）；正常升級非browser回歸320passed（4.38秒）。沒有前端或韌體變更，未跑browser／前端build／刷機。
- 基準main `07420b9dd02c2c485eadae92619925d2bc52b3f7`，本次未提交；保留其他未提交品質／GNSS成果。程式及協議來源hash見本地development/freeze.json。
- 收集器artifacts/capture-ble-cascade-20261203.py只在記憶體使用SSH密碼；執行benchmark-rssi-cascades.py select時以兩個`--raw`指定前兩段180秒，使用新out資料夾。
- 凍結後以`benchmark-rssi-cascades.py validate --raw artifacts/hardware/rssi-cascade-20261203/holdout-raw.json --freeze artifacts/hardware/rssi-cascade-20261203/development/freeze.json --out artifacts/hardware/rssi-cascade-20261203/validation`驗證。out必須不存在，保留既有證據；不將舊錄製改時間戳來重用。
- 介面RssiCascade(stages=[...],hampel_window=0).add(timestamp_s,rssi_dbm)，取代整條濾波pipeline時需明確關掉舊stage，避免重複平滑。未接入InventoryEngine／RPi／Gazebo定位器。
- 每設備一個實例、保留raw與實際觀測時間。超10秒gap整串重置，不在缺測時輸出新觀測；固定樣本窗口在不規則收包時不是固定秒數。
- 後續要以專題設備固定功率與序號、獨立位置真值、新靜態點／轉折路徑及斷訊恢復驗證。各候選對靜止RSSI有效不代表對移動掃描器定位有效；Target不動也仍可能因RPi移動而改變距離。
