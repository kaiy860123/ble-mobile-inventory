# 固定設備 RSSI 降噪比較：2026-12-03

## 結論與適用範圍

使用者假設全部設備與RPi位置固定。依預先固定的比較規則，在32組設定（含raw及現行基準）中選出**最近9筆有效觀測的因果中位數**，再凍結參數後新收180秒驗證。適合列為**靜止／慢速RSSI候選**；尚未接入服務或部署，動態定位精度仍待驗。

新資料66個合格位址全部呈現較現行基準低的RSSI標準差。跨設備std中位數降低27.13%，逐設備相對降低率中位數24.94%；兩個統計量分母不同，不混用。沒有無雜訊RSSI或座標真值，不能把降幅稱為真實雜訊能量、距離或定位誤差改善。

## 方法與實際結果

主比較模擬現有`BleSource.pending`：每個已完成1秒窗取最後RSSI，所有方法使用相同位址與時點，無資料窗不補值。資格為至少60個有值秒窗、覆蓋率≥70%；每條序列暖機10秒後計分，各位址等權。分別取每位址統計後，再取跨位址中位數。

|新180秒資料（66位址）|RSSI std中位數(dB)|P95−P05寬度中位數(dB)|相鄰輸出變化P95中位數(dB)|
|---|---:|---:|---:|
|未濾波|6.968|22.000|19.275|
|現行median3 + EMA(alpha=.65)|4.133|12.920|5.940|
|候選median9|3.012|9.200|3.125|

候選相對未濾波std中位數降低56.78%；相對現行基準降低27.13%。各位址輸出中位數相對原始RSSI中位數的絕對偏移，中位數0dB、最大1dB；這是同段資料內的相對偏移代理，不是校正偏差或絕對RSSI誤差。

## 為什麼不是最強平滑的 Kalman？

開發資料前120秒的結果如下；原資料已在TEST-052看過，均標development_replay。

|設定|實機std中位數(dB)|無噪±12dB階躍安定延遲(s)|決定|
|---|---:|---:|---|
|現行median3 + EMA(.65)|4.444|2|基準|
|median9|2.657|4|通過初篩、凍結|
|median5 + EMA(.4)|2.941|5|可行對照|
|Hampel + Kalman(Q=.2,R=36)|1.523|26|延遲超出5秒門檻|

階躍測試與線性斜坡皆為**synthetic**，固定1Hz、正負方向、無噪及固定種子Gaussian sigma4dB／8%負15dB尖峰，共32×8=256情境。安定延遲指連續3個輸出進入新值±2dB的第一時刻；median9無噪為4秒，帶噪情境為3／6秒，不能保證現場4秒內恢復。斜坡的median9無噪RMSE約0.585dB，也顯示追蹤延遲仍存在。

只追求靜止std最低會選出反應很慢的設定。移動無人機／牛隻需要另外比較移動精度與延遲，不能將median9當通用最佳演算法；本次候選範圍與5秒門檻固定於實驗前，結論僅限此比較。

## 凍結與重現

- 協議：`docs/testing/rssi-denoising.md`；程式：`src/ble_inventory/rssi_denoising.py`、`scripts/benchmark-rssi-filters.py`。
- 主分支基準commit `07420b9dd02c2c485eadae92619925d2bc52b3f7`；本次為未提交增量，各來源／協議SHA256存本地freeze.json。
- 開發資料SHA256 `36b8d9bd6bfecf840f1e391211fc4233337ff0b08d2700ab3fa216bbae1e81f8`。前120秒選參（66位址）、後60秒只作時間分段診斷（7位址符合至少60有值秒窗規則）；後段不冒充獨立保留集，亦不與前段視為相同位址集合比較。
- 台北16:30:25凍結`method=median, window=9, max_gap_s=10`，16:31:03開始新掃描180.139秒。新資料37767回呼、228不同位址；同地同日後續資料屬prospective_stationary_holdout，並非跨場地或跨天驗證。
- 新原始資料SHA256 `2824c95dd3989ded2a024b553317aab111f73ca3a9d248d9e7ddf74f79fecb8a`。驗證工具核對開始時間晚於凍結、程式／協議雜湊相同；保留集僅跑raw、現行與凍結候選，不重新排名。
- 本地證據：`artifacts/hardware/rssi-denoising-20261203/`內development/freeze.json、development/results.json、holdout-raw.json、validation/results.json、filter-comparison.png。附近設備位址與完整原始資料維持忽略。

```powershell
# 輸出資料夾必須尚未存在，避免覆寫舊證據
.venv/Scripts/python.exe scripts/benchmark-rssi-filters.py select --raw artifacts/hardware/ble-noise-20261203/raw.json --out artifacts/hardware/rssi-denoising-20261203/development
.venv/Scripts/python.exe scripts/benchmark-rssi-filters.py validate --raw artifacts/hardware/rssi-denoising-20261203/holdout-raw.json --freeze artifacts/hardware/rssi-denoising-20261203/development/freeze.json --out artifacts/hardware/rssi-denoising-20261203/validation
```

第一次輸出已存在時應改用新的輸出路徑；舊凍結／保留驗證紀錄保留。新freeze必須搭配其後新錄資料，不把重播舊資料當新保留驗證。

## 後續專題接入

每設備建立一個`CausalRssiFilter(method='median',window=9)`，收到有效觀測時呼叫`add(timestamp_s,rssi_dbm)`；保留原始RSSI與實際last_seen，超過10秒無觀測則首筆立即重置。不要再疊加舊濾波器，雙重濾波需另做消融。此新介面不同於現有`RssiFilter.add(value)`，接引擎時需明確傳時間並保留選項回退。

目前先保留為獨立可重現模組，未修改InventoryEngine／場地設定／RPi服務。前處理「每秒中位數」另做開發集消融，可進一步平滑，但不能混入本次主比較的27.13%效果。對Gazebo格點貝氏模型應保留其定位器，避免重複計算RSSI濾波或錯誤假設獨立量測；等組員提供原模型及資料後另驗。

下一輪驗收應用專題固定功率設備，在至少兩個新靜止點與三條有轉折路徑，取得獨立真值、盤點集合與預定時點；同時比較公尺誤差、有效率、延遲、斷訊恢復，符合既有品質協議後才考慮服務啟用。

方法參考：[NIST 指數平滑](https://www.itl.nist.gov/div898/handbook/pmc/section4/pmc431.htm)、[Kalman 1960](https://cs-www.cs.yale.edu/homes/yry/readings/general/Kalman1960.pdf)。Q/R為工程候選值，不是量測noise floor。完整測試與限制見TEST-053。
