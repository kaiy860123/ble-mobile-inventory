# 計算方法、公式與實作對照

版本：報告方法草稿，2026-11-26。公式描述目前程式；工程參數是範例設定，不是實機精度保證。報告結果須標示使用的 commit、設定、資料來源與 run_id。

2026-12-03 新增獨立離線 GNSS 支線：`src/ble_inventory/gnss_target.py` 直接讀 GNSS／融合掃描器位置，固定 Target 高度，求 XY，完全不需 Anchor。這不取代下文室內兩階段方法，不代表既有 HTTP／網頁已支援。實際回呼貼入、錄製格式、函式與公式對照、斜距平方差初始化、Jacobian、IRLS／回溯及誤差尺度，見 [GNSS 實際導入指南](../handoffs/GNSS-BLE-integration.md)。

GNSS 支線以有界離線插值取得 q(t)，RSSI 轉斜距 dhat_i，最小化 e_i=||[x,y,zT]−q_i||−dhat_i；基準 W=I，Huber／品質加權為可切換候選。等方差 GNSS 代理與共同偏差的限制需並列。已知點合成接線的近零數值誤差只證明公式／程式一致，不是 Gazebo 或戶外精度。Target 真值獨立輸入評分器。

較新組員摘要顯示其採移動牛隻與格點貝氏濾波，此固定Target支線不能替代其方法。完整T／L與天線公式待原始碼核對，暫以[摘要方法差異審查](../reviews/2026-12-03-member-grid-bayes-summary.md)區分已知事實與一般貝氏公式，不將推測當實作。

## 1. 符號與單位

| 符號 | 定義 | 單位 |
| --- | --- | --- |
| \(a_i=(x_i,y_i)\) | 第 i 個已知 Anchor 的 Local 平面位置 | m |
| \(p_k=(x_k,y_k)\) | 第 k 時點的掃描器估計位置 | m |
| \(q_j=(u_j,v_j)\) | 第 j 個靜止 Target 的未知位置 | m |
| \(r_k\)、\(s_k\) | 原始、濾波後 RSSI | dBm |
| \(P_{d_0}\) | 參考距離 \(d_0=1\) m 的實測接收 RSSI | dBm |
| \(n\) | 路徑損耗指數 | 無單位 |
| \(d\)、\(\rho\) | 估計三維斜距、扣除高度差後的水平距離 | m |
| \(\theta\) | Local +X 相對正東的逆時針旋轉角 | 設定用度，計算用弧度 |
| \(\varphi,\lambda,h\) | WGS84 緯度、經度、橢球高 | 設定為度／m |
| \(z,\Delta h\) | Local 相對高度、天線高度差 | m |
| \(m,W,B\) | 參考觀測數、\(W=\operatorname{diag}(w_i)\)、包圍盒基線 | 筆、無單位、m |

重要區別：\(P_{d_0}\) 是接收訊號的校正值，不是晶片射頻發射功率；RSSI 濾波與測距也不提供方向資訊。

## 2. RSSI 濾波

先使用因果滑動中位數，再用指數移動平均：

\[
\widetilde r_k=\operatorname{median}(r_{\max(0,k-w+1)},\ldots,r_k)
\]

\[
s_k=\alpha\widetilde r_k+(1-\alpha)s_{k-1},\qquad s_0=\widetilde r_0
\]

目前範例 \(w=3\)、\(\alpha=0.65\)。中位數抑制短時離群，EMA 平滑抖動；移動掃描器會受到時間延遲，不能只以畫面平滑判斷定位較準。設備長時間未收到後重新建立濾波器，避免混入過舊觀測。

實作：`src/ble_inventory/positioning.py:RssiFilter`、`engine.py:ingest`。

上述參數來自場地設定；直接呼叫 `RssiFilter()` 的函式預設仍是 alpha=0.4、window=5。重置條件為相鄰接收間隔大於 stale_after_s（範例 10 s），不是 Anchor 解算視窗的 3 s。

## 3. RSSI 測距與校正

採對數距離模型：

\[
r(d)=P_{d_0}-10n\log_{10}(d/d_0)+\varepsilon
\]

由濾波後 RSSI 反解：

\[
\widehat d=d_0\,10^{(P_{d_0}-s_k)/(10n)}
\]

範例：\(P_{1m}=-59\) dBm、\(s_k=-79\) dBm、\(n=2\)，得到 \(\widehat d=10\) m。這只是模型計算，不表示實際測距誤差為零。

校正資料使用多個已知距離：令 \(z_l=\log_{10}(d_l/d_0)\)，

\[
\begin{bmatrix}\widehat\beta_0\\\widehat\beta_1\end{bmatrix}
=\arg\min_{\beta_0,\beta_1}\sum_l(r_l-\beta_0-\beta_1z_l)^2,
\quad \widehat P_{d_0}=\widehat\beta_0,
\quad \widehat n=-\widehat\beta_1/10
\]

程式以最小平方法求解，不直接計算矩陣逆。校正腳本要求每設備至少六筆、距離範圍約至少二倍，並檢查 \(0.5\le n\le6\)。這些是資料檢查門檻；實驗仍應採多距離、多次量測，並保留天線方向與高度。

實作：`positioning.py:rssi_to_distance`、`scripts/calibrate-rssi.py`。每設備設定優先於封包參考值，最後才使用全域範例值。

### 3.1 RSSI 誤差的距離敏感度

固定 P1m 與 n 時，RSSI 增加 \(\Delta r\) dB 的距離比例為：

\[
\frac{\widehat d(s+\Delta r)}{\widehat d(s)}=10^{-\Delta r/(10n)}.
\]

例如本次四點候選 T01 的 n≈0.677，3 dB 差值可使距離相差約 2.77 倍；n=2 時約 1.41 倍。這是模型敏感度試算，不是位置誤差保證或信賴區間，也不能把 RSSI 擬合殘差直接當作公尺誤差。因此 n 落在允許範圍不等於實際定位改善，仍須用未參與校正的資料驗證，見 HW-003／TEST-035。

## 4. 高度差與水平距離

在已知天線高度差 \(\Delta h\) 下：

\[
\rho=\sqrt{\widehat d^2-(\Delta h)^2}
\]

目前實作只接受 \(\widehat d>|\Delta h|\)，不符者視為不一致或退化觀測。所有高度須用同一 Local 基準；模擬飛行高度可作已知輸入，但掃描器真值 XY 不得提供給定位器。

實作：`positioning.py:horizontal_distance`。

WGS84 輸入時，georeference.height_m 必須對應 Local z=0 基準面的橢球高；scanner_height_m 與 Target 高度則是相對此面的高度。不能同時將原點橢球高留 0、Anchor 填實際橢球高、RPi 填離地高度，而期待高度差正確。

## 5. 第一階段：Anchor 求掃描器位置

每個 Anchor 形成距離限制：

\[
\|p-a_i\|\simeq\rho_i
\]

以第 0 個參考點相減，建立線性初值：

\[
2(a_i-a_0)^T p
=\rho_0^2-\rho_i^2+\|a_i\|^2-\|a_0\|^2
\]

寫為 \(Ap\simeq b\)，求 \(p^{(0)}=A^+b\)。實作使用 `numpy.linalg.lstsq`，避免把 \((A^TA)^{-1}\) 當作必要且總能存在的計算方式。

至少需要三個具良好二維幾何的參考點；「有三個點」不保證可定位，若近乎共線仍須拒絕或提示品質不足。

差分索引為 i=1,…,m−1，A 有 m−1 列、2 欄。使用最近 anchor_ttl_s（範例 3 s）內的 Anchor 觀測，移動中不同 Anchor 的測距可能非同一時間，應列為誤差來源。

## 6. 非線性改良與穩健加權

目前求解器採非線性距離殘差：

\[
v_i(p)=\|p-a_i\|-\rho_i
\]

使用 Huber 型加權的迭代最小平方法：

\[
L_H(e)=\begin{cases}\tfrac12 e^2,&|e|\le c\\c(|e|-\tfrac12c),&|e|>c\end{cases}
\]

\[
w_i=\min\left(1,\frac{c}{\max(|v_i|,10^{-6})}\right),\qquad c=1.5\text{ m}
\]

\[
J_i=\frac{(p-a_i)^T}{\max(\|p-a_i\|,10^{-6})}
\]

\[
\Delta=\arg\min_\delta\|W^{1/2}(J\delta-v)\|_2^2,
\qquad p\leftarrow p-\Delta
\]

每次步長上限 5 m，最多 30 次；步長小於 \(10^{-6}\) m 結束。這是防止數值不穩定的工程設定，不是統計信賴區間。

對中心化參考點矩陣 \(C\) 做 SVD。若最小奇異值小於 \(10^{-5}\) 或 \(\sigma_{max}/\sigma_{min}>100\)，視為退化／條件差。距離殘差為：

\[
R_{range}=\sqrt{\frac1m\sum_i(\|\widehat p-a_i\|-\rho_i)^2}
\]

範例最大可接受殘差為 2.5 m，超過則不更新有效位置。**小殘差不代表小真實位置誤差**；受共同偏差影響時，模型可自洽但仍偏離真值。

實作：`positioning.py:multilaterate`、`engine.py`。

此處 v 為有號測距殘差，與 §10 的非負真實位置誤差 e 分開。求解內採 Huber 權重，但品質閘門使用未加權 RMS；因此離群值仍可能使有效解被拒絕，或使有偏解在殘差門檻內通過。

## 7. 第二階段：移動觀測求靜止 Target

在掃描器估計位置 \(\widehat p_k\) 有效時累積 Target 測距：

\[
\widehat q_j=\arg\min_q\sum_{k\in\mathcal W_j}
L_H\left(\|q-\widehat p_k\|-\rho_{j,k}\right)
\]

使用同一最小平方法初值與穩健迭代。\(\mathcal W_j\) 為最近觀測窗口；目前範例窗口 120 s、上限 240 筆、至少六筆。相鄰採樣掃描器位置至少移動 0.15 m 才加入，並要求：

\[
B=\sqrt{(\max x_k-\min x_k)^2+(\max y_k-\min y_k)^2}\ge1.5\text{ m}
\]

此外仍檢查共線／條件數。此基線是觀測位置包圍盒對角長，不是每兩個採樣點都須相距 1.5 m。

第一階段的位置誤差會傳遞到第二階段；Target 巡查期間靜止是本方法的基本假設。實際飛行控制使用的導航位置與本專題 BLE 掃描器估計位置應分開。

240 筆上限與 0.15 m 位移門檻目前是程式常數；窗口時間、最低樣本及基線來自設定。Target 解與掃描器解同樣套用 max_residual_m（範例 2.5 m）品質閘門。

## 8. Local、ENU 與 WGS84

### 8.1 Local 旋轉至 ENU

\[
\begin{bmatrix}E\\N\end{bmatrix}
=\begin{bmatrix}\cos\theta&-\sin\theta\\\sin\theta&\cos\theta\end{bmatrix}
\begin{bmatrix}x\\y\end{bmatrix},\qquad U=z
\]

\(\theta=0\) 時 X 向東、Y 向北；\(90^\circ\) 時 X 向北、Y 向西。逆轉換使用 \(-\theta\)。自動轉換需要明確原點與方向，不能僅由任意 Local 數值推得唯一經緯度。

### 8.2 WGS84 至 ECEF

\[
a=6378137\text{ m},\quad f=1/298.257223563,\quad e^2=f(2-f)
\]

\[
N_\varphi=\frac{a}{\sqrt{1-e^2\sin^2\varphi}}
\]

\[
X=(N_\varphi+h)\cos\varphi\cos\lambda,\quad
Y=(N_\varphi+h)\cos\varphi\sin\lambda,\quad
Z=(N_\varphi(1-e^2)+h)\sin\varphi
\]

設定中的角度先轉弧度。\(h\) 是橢球高，不能直接當作海拔或任意樓層高度。

### 8.3 ECEF 與場地 ENU

以原點 \((\varphi_0,\lambda_0,h_0)\) 得 \(X_0\)，定義：

\[
R=\begin{bmatrix}
-\sin\lambda_0&\cos\lambda_0&0\\
-\sin\varphi_0\cos\lambda_0&-\sin\varphi_0\sin\lambda_0&\cos\varphi_0\\
\cos\varphi_0\cos\lambda_0&\cos\varphi_0\sin\lambda_0&\sin\varphi_0
\end{bmatrix}
\]

\[
[E,N,U]^T=R(X-X_0),\qquad X=X_0+R^T[E,N,U]^T
\]

ECEF 反解地理座標時，\(\lambda=\operatorname{atan2}(Y,X)\)，緯度採迭代，極點另外處理。地圖元件的顯示投影與此 Local 公尺框架分開。

具體迭代式（非極點）：令 \(p=\sqrt{X^2+Y^2}\)，\(\varphi^{(0)}=\operatorname{atan2}(Z,p(1-e^2))\)，

\[
\varphi^{(k+1)}=\operatorname{atan2}\!\left(Z+e^2N_{\varphi^{(k)}}\sin\varphi^{(k)},p\right),\qquad
h=\frac{p}{\cos\varphi}-N_\varphi.
\]

目前最多 12 次，緯度變化小於 \(10^{-14}\) rad 停止；極點改用半短軸計算高度。

實作：`coordinates.py`；測試：`tests/test_coordinates.py`、`tests/test_config.py`。

## 9. 盤點與暫未收到

對本次任務 \(R\)，去重集合與計數：

\[
S_R=\{ID_i:\text{任務內曾收到該 Target 的合法觀測}\},\quad C_R=|S_R|
\]

目前可見數：

\[
C_{visible}(t)=\sum_{i\in Targets}\mathbb 1[0\le t-t_i^{last}\le\tau],\qquad\tau=10\text{ s}
\]

中途關掉 Target，\(C_R\) 保留，\(C_{visible}\) 超時後下降。開始新任務才清空本次集合；Anchor 不列入 Target 計數。

僅場地名單中的 Target 計入 S_R，未登錄 ID 略過。掃描器若超過 anchor_ttl_s 未有新觀測批次，另標近期無有效觀測；這與 Target 的 10 s 可見期限不同。

## 10. 評估指標

在獨立真值 \(p_k^*\) 下定義水平位置誤差：

\[
e_k=\sqrt{(\widehat x_k-x_k^*)^2+(\widehat y_k-y_k^*)^2}
\]

\[
MAE=\frac1N\sum_ke_k,\quad
RMSE=\sqrt{\frac1N\sum_ke_k^2},\quad
P50=Q_{0.5}(\{e_k\}),\quad P95=Q_{0.95}(\{e_k\})
\]

定位成功率及盤點召回率另計：

\[
\text{定位成功率}=\frac{\text{有效定位時點數}}{\text{預定評估時點數}},\qquad
\text{盤點召回率}=\frac{|S_R\cap G_R|}{|G_R|}
\]

\(G_R\) 需事先定義為任務期間實際應被盤點的 Target 集合，與「目前正在廣播」的時間集合分開。無樣本或分母為零時標不適用，不能填 0 冒充量測。

目前評估腳本依 `position_at` 與獨立真值時間對齊，預設最大差 0.25 s；同一位置時間不重複計分，只評估有效位置。因此現有 MAE／RMSE 是**條件於有效解**的結果，應另外報告有效解數與成功率。若未有效解只報精度，容易形成選樣偏差。

誤差評估：`scripts/evaluate-run.py`。離線彙整：`scripts/summarize-experiments.py`，輸入既有評估 JSON 與明確 metadata，或狀態快照加獨立真值，輸出 JSON／CSV／Markdown；範本為 `experiments-template.csv`。

成功率分母必須由實驗設計提供，可按設備指定；盤點召回率須有應盤點集合。缺值標「未提供」，零分母標「不適用」；不以 1 秒發布週期替代實測延遲。快照按 `(run_id, device_id, position_at)` 去重，一份輸入只接受單一且與 metadata 一致的 run_id；多任務應拆成 manifest 的多筆實驗。跨來源／版本不合併平均。真值分離欄位保留輸入宣告及未知狀態，並不等同獨立稽核求解器資料流。

AG-003 手算、缺值與去重測試已由 Codex 執行；真實成功率、召回率與端到端延遲仍須實體／Gazebo／AWS 實驗資料。合成示範的預定時點數為明確輸入，不作現場性能證據。

## 11. 目前可引用的合成結果

| 設備 | 有效位置樣本 | MAE（m） | RMSE（m） | P50（m） | P95（m） |
| --- | ---: | ---: | ---: | ---: | ---: |
| RPi01 | 90 | 1.043 | 1.106 | 1.029 | 1.734 |
| T01 | 85 | 0.464 | 0.802 | 0.305 | 1.809 |
| T02 | 65 | 0.220 | 0.349 | 0.116 | 1.029 |

來源：TEST-005、固定種子合成觀測及獨立 `tests/fixtures/truth.jsonl`。不是 Gazebo，也不是 BLE 實測。T02 的廣播有中斷情境，不能把 65/90 直接當成與實驗設計無關的定位失敗率。

## 12. 第一手參考

- [NumPy least squares](https://numpy.org/doc/stable/reference/generated/numpy.linalg.lstsq.html)
- [PROJ topocentric conversion](https://proj.org/en/stable/operations/conversions/topocentric.html)
- [AWS IoT 協定與驗證](https://docs.aws.amazon.com/iot/latest/developerguide/protocols.html)

公式與具體參數以本專題程式／設定對照為準；外部文件支持工具與座標定義，不替代本專題實測。

## 13. 獨立 RSSI 降噪候選（2026-12-03，未改現行§2）

TEST-053選出因果median9：y_k=median(r_max(0,k−8),…,r_k)，以每秒完成窗最後RSSI為輸入，各設備獨立、長於10秒斷訊後重置。不用未來樣本、缺測不預測。新靜止180秒66位址，std中位數4.133→3.012dB，較現行下降27.13%；這是RSSI穩定性，非noise floor、SNR或公尺精度。

新增rssi_denoising模組尚未接InventoryEngine，§2仍是現行服務方法。候選無噪階躍延遲4秒、帶噪3／6秒，動態定位需另驗；不要將兩套濾波疊加。選參／凍結／新資料與所有比較見[rssi-denoising-experiment.md](rssi-denoising-experiment.md)。

## 14. 多階段 RSSI 候選（2026-12-03，未接服務）

TEST-054以獨立RssiCascade明確串接median／EMA／Kalman及可選Hampel；前級輸出作後級當次量測，各stage同一真實timestamp，長gap全串重置。勝出候選為m5+EMA(.65)、m9+EMA(.65)、m9+EMA(.25)，對應synthetic無噪反應3／5／10秒門檻。EMA用s_k=alpha*m_k+(1−alpha)*s_(k−1)，m為當次因果中位數；不在沒有觀測時推進。

新資料與單獨median9及現行同窗比較，效果／Hampel消融／延遲見[rssi-cascade-experiment.md](rssi-cascade-experiment.md)。§2現行與§13前輪來源保持原狀；此處不是已部署或實機公尺精度結論。
# 2026-12-10多點RSSI校正與獨立驗證

僅用A03方向調整後的四個不同Local實測位置，第一位置兩段重複run；每設備完成1秒窗取最後raw RSSI，各run前10秒暖機不擬合，不補缺測。距離使用三維斜距：

\[
d_{ij}=\sqrt{(x_j-x_i)^2+(y_j-y_i)^2+(z_j-z_i)^2},\quad
r_{ij}=P_{1,i}-10n_i\log_{10}d_{ij}+\epsilon_{ij}.
\]

既有 `calibrate-rssi.py` 以所有合格秒窗作樣本加權OLS：令 `X=[1,log10(d)]`，`θ=(P1,b)`，最小化 `Σ(r-Xθ)²`，`n=-b/10`。不同位置不是等權、重複秒窗亦不等於獨立幾何位置；不可由較大秒窗數宣稱較大獨立樣本量。要求至少6樣本、距離跨度至少約2倍及 `0.5≤n≤6`，不為產生結果放寬門檻。A05實測1.966倍不足，T02負n拒絕，原始失敗保留。

校正訓練可以使用量測幾何；未知時點定位不得直接注入RPi／Target真值XY。運行仍採現行median3＋EMA(.65)：`d_hat=10^((P1-filtered_rssi)/(10n))`，再扣已知高度差得到水平距離；不存在實數水平距離時該Anchor不參與。多邊定位與殘差門檻不變，不以估計位置裁切到真值附近製造改善。

四點模型及三個比較recipe先凍結，再收兩個新位置。原六Anchor、原相同五Anchor及校正五Anchor在同批原始觀測冷啟動重播；相同子集控制可分離校正與排除A05的效果。新點只評分，不回流擬合。RMSE只在唯一有效position_at上計算，0有效時未提供而不是0；有效數、無效原因、共同有效時點與其選樣限制同時呈現。

TEST-067／068兩個保留點的校正五Anchor分別128/179、125/179有效，平面RMSE2.372／3.529m；原六Anchor分別3/179、9/179有效，RMSE3.297／8.342m。此為實收批次分母，非事先定義的正式成功率。共同有效僅3／8點，不能據此宣稱全場／次公尺精度。

TEST-069／070將同一radio模型以定位開關接入RPi，保留A05 RX及兩Target。導入後同位置新180秒，配對重播原模型6/180有效、RMSE9.060m，新配置89/180、RMSE3.821m；實機178快照89有效、RMSE3.886m，屬不同取樣集合須分開讀。原位新時間段不是新增獨立空間位置。Target只評斜距及盤點，靜止RPi沒有真實掃描基線，不以估計抖動驗收Target平面定位。最終數值／來源見 `radio-calibration-20261210.md`。

## 其他BLE的12點估計（v0.4）

環境BLE沿用組員profile RSSI格點法，與專題設備相同：實測掃描XYZ、每秒RSSI中位／每貼紙等權均值；對候選XY用已設發射器高度求3D距離，消去每設備固定P1，再由殘差求格點權重、MAP與累積權重集合。每點最低秒格及每設備≥6非退化點保護不放寬。

本次使用者指定「設備皆靜止」是教室實驗假設；共同環境設備高度1.0m也是可修改工程假設，結果保留height_source及static_assumed。固定功率偏移可消去，時變功率／遮蔽及高度錯誤不能因此消去；90%模型權重區域不是實測涵蓋率。私密salt保持同地址匿名ID，輪替位址不合併。TEST-085限合成數值／UI驗證；RPi連線失敗未部署，實際12點真值誤差待驗。

## 瀏覽器互動示範的公式對照（2026-12-11）

web/simulation.js的profileGrid沿用marker_demo.solve_grid與組員profile RSSI：3D距離下限0.1m、每候選消去P1、平方殘差／固定n與sigma、正規化格點權重，輸出MAP、權重均值、徑向RMS及90%模型權重集合。非共線檢查以置中XY的2×2 Gram矩陣特徵值求條件比，等價於SVD奇異值比；至少6個不同位置。

對原12點獨立Python基準，JS均值(1.300598517193654,2.1836625369219673)與RMS0.3586377692552727在1e-10內一致；RSSI全加10dB不改格點／區域。此為合成數值正確性，不是定位精度。教室兩筆／秒先中位、再每點均值等權；真值疊圖不改結果。飛行內建資料也是browser-synthetic，實際Gazebo匯入只展示組員輸出，不使用本求解器再估。


## 回放快照的補充模型範圍（R46，2026-12-11）

保留原定位器估計p_orig與quality。對近60秒最多24筆新接收快照，用記錄的scanner三維航位、RSSI與link_prior.n／sigma，按既有profile-RSSI式消去未知P1，得J(x,y)=Σ[r_i+10n log10 d_i−mean(r+10n log10d)]²，w(x,y)∝exp[−(J−Jmin)/(2σ²)]。格點1m，權重由高到低累積至90%，模型MAP另存p_model；p_orig不被覆寫。沒有原協方差，故此區域不是p_orig的誤差圈。

只用last_seen新值、age≤2.5秒、visible快照；不補值。每筆航位是影格時刻近似，非接收封包精確對準。假設固定位置／高度與傳播模型，未含GNSS誤差、模型偏差、時間相關性與目標運動，90%是條件模型權重。組員版本註記目標移動，因此本範圍僅供靜止模型敏感度討論，真實改善仍需原封包與獨立真值。


## 移動目標範圍輸出（R48）

建議CV-RSSI EKF：狀態[x,y,vx,vy]，以實際Δt的F與連續白加速度Q傳播，RSSI對數距離量測更新，R含GNSS／高度投影誤差，採NIS檢查與Joseph形式。完整推導、初始化／不可觀測限制及可沿用LS的動態窗口替代法見[組員修改說明](../handoffs/Gazebo-移動目標定位範圍修改說明.md)。參考數值函式不等於已完成組員動態定位器。

由完整狀態P取XY邊際C：橢圓滿足eᵀC⁻¹e≤χ²(2,p)，p=.95時閾值5.99146，半軸sqrt(χ²λ)，角度Local+X逆時針。2σ平面橢圓只含約86.47%高斯模型概率，不是95%。原生範圍不來自靜止補充解算；丟包時按動態模型預測、超時撤當下範圍。估計／協方差同時刻、真值另檔評估涵蓋率與可用率。未取得真實Gazebo動態結果，不填改善百分比。
