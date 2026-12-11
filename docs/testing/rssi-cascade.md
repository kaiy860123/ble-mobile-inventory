# 多階段 RSSI 濾波比較協議（2026-12-03）

使用者要求多種濾波組合以進一步降低RSSI波動。此為TEST-053後續新實驗，不改舊凍結、結果與來源。Codex負責新增獨立cascade及benchmark，不修改engine／config／組員定位器。

- 舊兩段180秒資料（TEST-052與TEST-053的holdout）現在均已看過，全部轉作development_replay；每段分別以完成1秒窗最後RSSI重播，位址不跨段合併，統計先按位址等權、再按兩段等權。資格與10秒暖機同前協議，原檔唯讀。
- 固定42組設定：raw、現行median3+EMA(.65)、前輪median9；median3/5/7/9+EMA四種alpha；median+Kalman；Hampel5/7+median+EMA；Hampel+median+Kalman；median+EMA+Kalman。完整參數以cascade_configs為準。各stage每設備獨立、過10秒gap整串重置；無未來樣本、無缺測填補。
- 先跑前輪同8個synthetic動態情境；按無噪±12dB階躍安定延遲≤3秒（快速）、≤5秒（平衡）、≤10秒（靜止優先）分三種門檻。不是三種實機移動狀態分類器。各門檻中排除raw／兩基準，要求開發集相對中位數偏移絕對值中位數≤3dB，再以兩段實機std中位數的平均最小者選參，平手取合成帶噪RMSE小者。
- 對每個含Hampel候選同步列移除Hampel的相同後級結果，評估是拒絕尖峰有效或只是增加平滑；另將更多串接的失敗／延遲保留，不預設stage越多越好。
- 凍結最多三組候選、來源／協議／兩開發資料hash與時間後，才新收180秒；新資料僅比較三基準與凍結候選，禁止重新挑參。本地檢查新資料開始晚於freeze，程式及協議hash一致。
- 新資料報std、P95−P05、相對中位數偏移、逐位址優於現行與median9比例。新候選較現行std中位數降低≥15%且相對偏移≤3dB列為該延遲門檻的候選；只有較median9再降低≥10%才稱「進一步降噪」，同時列延遲差。單純抖動下降不作真實定位改善。
- 請保留raw與實際last_seen。cascade只產生收到有效觀測當下的輸出，不更改盤點／stale規則。相關單元與非browser回歸通過才交付；RPi服務與部署維持既有設定。

物理未知真實RSSI、發射功率、座標真值與獨立封包總數，不能報真實RSSI RMSE、位置精度、SNR或遺失率。延遲只來自synthetic、1Hz情境。細節沿用rssi-denoising.md；本協議會獨立凍結，不修改前輪檔案。
