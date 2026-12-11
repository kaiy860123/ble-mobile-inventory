# CDX-RSSI-CASCADE：多階段濾波交接

- Codex交付／審查；狀態verified限RSSI實驗與模組、deployment=pending。
- 基準main `07420b9dd02c2c485eadae92619925d2bc52b3f7`，未提交；不更動其他未提交成果。
- 需求：多種濾波再降低RSSI波動；修改新rssi_cascade.py、benchmark-rssi-cascades.py、test_rssi_cascade.py、協議／報告／本交接、追加requirements／tasks／methods／test-log，更新progress。原engine／config／前輪凍結來源／RPi設定不變。
- 101相關案與320非browser案通過，命令／版本／hash見TEST-054。42組、兩段已看過資料選參，凍結最多三候選後新180秒驗證。
- fast=m5_ema0.65：std中位數4.520dB、相對median9下降-22.55%、synthetic無噪階躍3秒；新靜止候選門檻False、額外10%改善門檻False
- balanced=m9_ema0.65：std中位數3.462dB、相對median9下降6.13%、synthetic無噪階躍5秒；新靜止候選門檻True、額外10%改善門檻False
- stationary=m9_ema0.25：std中位數2.742dB、相對median9下降25.66%、synthetic無噪階躍10秒；新靜止候選門檻True、額外10%改善門檻True
- 未執行：browser／前端build／韌體（無變更）、真值定位／Gazebo／部署。數字只代表RSSI穩定，不報noise floor／SNR／封包遺失率或位置精度。
- 介面：RssiCascade(stages=[...]).add(timestamp_s,rssi_dbm)，各設備分開。需取代原pipeline，不在舊未知濾波後盲目再疊加；保留raw與實際last_seen。
- 證據：本地artifacts/hardware/rssi-cascade-20261203，結果報告docs/report/rssi-cascade-experiment.md。Hampel消融保留，沒有將不勝出的組合刪掉。
- 下一步：依移動／靜止用途選延遲門檻，在專題設備及獨立真值路徑驗證，再作可回退整合；未部署，無需回退服務。
