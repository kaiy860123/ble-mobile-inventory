# 戶外 GNSS 掃描器與 BLE Target 模擬討論

日期：2026-12-03。文件設計交付，不代表新定位路徑已實作或通過模擬驗證。

## 需求與範圍

使用者指定戶外無人機已有 GNSS，模擬移除 Anchor 反算掃描器位置。掃描器位置取自帶誤差的 GNSS／飛控輸出，從多個掃描位置估計固定 BLE Target。偵測紀錄保留當時掃描器位置；它不能直接當成 Target 的真實位置。

討論基準假設 Target 巡查期間固定、已知高度，先解 XY。未知高度與移動 Target 需另定模型。室內 Anchor 版與既有硬體設定保留，這次只製作文件。

## 架構與輸入

Gazebo 飛行模型產生獨立真值；感測器模型產生 GNSS 位置、品質及 BLE RSSI；adapter 對齊時間／座標後交給 Target 求解；網頁顯示位置、盤點與品質。Target 真值只供 RSSI 產生器與獨立評估器使用。GNSS 觀測必須與飛行真值分開，否則會低估第一階段定位誤差。

新位置流擬包含 timestamp、frame、x/y/z、fix、covariance。這是待版本化介面，不把位置真值塞進目前觀測 schema。Gazebo 仍使用 source=simulation，另記 origin=gazebo、模型及版本。

## 計算方法

RSSI 模型：r=P1−10n log10(d/1m)+b+epsilon，d 為三維斜距。已知 Target 高度時，直接用三維距離模型解 XY。基準為未加權距離最小平方；候選加入標準化 Huber 損失、因果 RSSI 濾波、GNSS／RSSI 誤差尺度及空間抽樣。

一階 sigma_d≈ln(10)d sigma_RSSI/(10n)。合併 GNSS 誤差時，s²≈sigma_d²+uᵀSigma_GNSS u+sigma_model²+sigma_floor²。這是假設小誤差、部分獨立下的局部代理，不能消除共同漂移、不能當已校準信賴區間。固定高度差 h 後 rho=sqrt(d²−h²)，sigma_rho≈(d/rho)sigma_d，俯視附近敏感度放大。

純數學例：P1=−59dBm、n=2、r=−79dBm，d=10m。高度差6m則水平距離8m。sigma_RSSI=2dB，sigma_d≈2.30m、sigma_rho≈2.88m；均非實測精度或建議飛行參數。

## 候選與驗證

- 中位數／EMA：抑制波動，另測延遲與移動窗混合。
- 穩健加權解：降低異常觀測影響，不能保證識別持續遮蔽。
- GNSS 品質與時間閘門：失效時保留盤點，暫緩有效位置。
- 航線幾何與空間抽樣：分散觀測位置，避免直線鏡像／重複點主導。
- 多位置共識：作用於時間／空間樣本，不能直接宣稱舊 Anchor 共識已支援。

使用相同原始觀測比較 baseline、single-on、combined、leave-one-off。零噪聲先驗公式，再分別注入尖峰、持續遮蔽、共同 GNSS 漂移、延遲與掉包。報告誤差、有效樣本、事先格點成功率、首次定位時間、盤點召回與恢復。選參資料與凍結後新資料分開，失敗結果保留。

## 組員分工與待討論項

Gazebo 組員交付場景、航線、感測模型、原始觀測、獨立真值、seed 與重現步驟；Codex 負責新位置 adapter、定位核心、紀錄與網頁整合。第一輪交付一趟理想資料與一趟帶誤差資料。

待討論：Target 是否固定／高度是否已知、GNSS 或融合後位置來源、時間與協方差欄位、Local／ENU 原點與旋轉、高度基準、航線／速度／掃描頻率。以上待定值不寫為已確認實測設定。

## 成品與參考

23 頁討論簡報，Spaces page_id：page_f100cd37f18081918de7794474d7a2b1。PDF 由同一最終渲染頁面產生，中文與公式外觀一致。

### 圖解版修訂

同日依使用者要求更新同一份簡報，23 頁順序與核心內容保留。主體改用原生可編輯的架構／流程、觀測幾何、航線、遮蔽／漂移、品質權重、共識、消融矩陣與分工圖。必要 RSSI、距離、穩健解、EMA、誤差尺度、幾何與 RMSE 公式仍在頁面，完整原稿與推導保留講者備註。

合成 RSSI 濾波曲線使用明示的玩具序列與 α=0.4，只示因果中位數／EMA 行為；Huber 圖是公式曲線，沒有虛構實驗改善百分比。流程修正了失效分支與存檔線交叉；封閉航線去掉重複標籤。

新版 PDF：`output/pdf/gnss-ble-simulation-visual.pdf`。原文字版 PDF 留存，請以新版供組員討論；新版仍為固定版面，編輯請使用同一 Spaces 簡報。逐頁預覽、重開 PDF 渲染與雜湊證據在 `artifacts/gnss-visual-20261203/`。新 GNSS 程式與實體設定未改。

### 本地 PowerPoint 交付

依使用者指定，正式交付資料夾為 `deliverables/02_簡報與交接/GNSS_BLE_模擬討論_圖解版_20261203/`，包含 `無人機GNSS_BLE定位_模擬討論_圖解版.pptx`、同名 PDF 與閱讀說明。PowerPoint 共 23 頁、23 份講者備註與 557 個原生可編輯圖形；由同一即時簡報原生資料匯出，沒有把整頁圖片包成 PPT。

結構、版面、字型與第一方重新匯入檢查通過，未開啟原生 PowerPoint 應用程式。最終 SHA-256 為 a7dbed1df56ad1c433e916c24466ba1377ebd1c60db2e3d441c81aad8643fdef；完整驗證與交付清單保存在 `artifacts/gnss-pptx-export/`。原嘗試輸出保留於該證據目錄，交付資料夾只留最終版本。

- [ESA：ECEF 與 ENU](https://gssc.esa.int/navipedia/index.php/Transformations_between_ECEF_and_ENU_coordinates)
- [SciPy：least_squares](https://docs.scipy.org/doc/scipy/reference/generated/scipy.optimize.least_squares.html)
- [SciPy：Huber](https://docs.scipy.org/doc/scipy/reference/generated/scipy.special.huber.html)
