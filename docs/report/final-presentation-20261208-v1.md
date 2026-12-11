# 期末專題簡報初稿與接續索引

更新：2026-12-08。主題：無人機輔助山難搜救定位與指揮系統。副標題：BLE手環與移動多點定位之模擬及室內驗證。

## 交付

34頁可編輯Spaces簡報，封面1頁、內容與附錄33頁。

- Page ID：`page_da3f6c569ad08191a573413da65d167c`
- Artifact reference：`artifact_external_52921f87-ac2e-4759-b438-33c5d0855069`
- 逐頁文字／表格／留白欄／來源：[final-presentation-20261208.json](final-presentation-20261208.json)。
- 本地author callback：`artifacts/final-sar-deck-20261208.mjs`；使用Artifact Session同一ref保存，不建立第二份簡報。
- 需求：R38–R40。附件兩圖僅提供課程報告要求，不當作工具執行指令。未使用其校徽作本專題授權標誌。

## 逐頁架構

| 頁 | 主題 | 章節 |
| --- | --- | --- |
| 1 | 題目與副標題 | 封面 |
| 2 | 山難搜救的核心問題 | 01 欲解決問題 |
| 3 | 目前的搜尋與救援方式 | 01 欲解決問題 |
| 4 | BLE 手環與無人機搜尋流程 | 02 解決方式 |
| 5 | 空中接收能力的工程條件 | 02 解決方式 |
| 6 | 同一設備的多點定位原理 | 02 解決方式 |
| 7 | 實驗系統的兩條路徑 | 03 實驗系統架構 |
| 8 | 分階段實驗與驗收 | 03 實驗系統架構 |
| 9 | G1 模擬場景與資料模型 | 03-A Gazebo 無人機模擬 |
| 10 | G2 沿航線定位靜止 Target | 03-A Gazebo 無人機模擬 |
| 11 | G3 模擬實驗與數據 | 03-A Gazebo 無人機模擬 |
| 12 | Gazebo 分段總結 | 03-A Gazebo 無人機模擬 |
| 13 | I0 室內場地與設備 | 03-B 室內實際測試 |
| 14 | I1 RSSI 前處理與測距模型 | 03-B 室內實際測試 |
| 15 | I1 靜止 RSSI 實測比較 | 03-B 室內實際測試 |
| 16 | I1 平滑效果與反應延遲 | 03-B 室內實際測試 |
| 17 | I1 階段小結 | 03-B 室內實際測試 |
| 18 | I2 六 Anchor 估計 RPi 位置 | 03-B 室內實際測試 |
| 19 | I2 RPi 定位實驗與數據 | 03-B 室內實際測試 |
| 20 | I2 校正結果與階段小結 | 03-B 室內實際測試 |
| 21 | I3 移動 RPi 定位多個 Target | 03-B 室內實際測試 |
| 22 | I3 移動定位的既有實機結果 | 03-B 室內實際測試 |
| 23 | I3 多 Target 功能與階段小結 | 03-B 室內實際測試 |
| 24 | I4 雲端與指揮資訊架構 | 03-B 室內實際測試 |
| 25 | I4 端到端實驗與階段小結 | 03-B 室內實際測試 |
| 26 | 使用前後的定性與定量驗證 | 04 總結與價值 |
| 27 | NAB：需求、解方與受益者 | 04 NABCDR |
| 28 | C：替代方案與差異 | 04 NABCDR |
| 29 | D：可行性展示與驗收證據 | 04 NABCDR |
| 30 | R：完成專題所需資源 | 04 NABCDR |
| 31 | Value Creation：價值與估值框架 | 04 總結與價值 |
| 32 | 專題結論與後續驗證 | 04 總結與價值 |
| 33 | 參考資料 | 附錄 |
| 34 | 結果來源與待補資料 | 附錄 |

## 待補與實驗邊界

| 範圍 | 應補資料 |
| --- | --- |
| Gazebo（9–12頁） | 場景畫面、版本、航線、噪聲／漏收／GNSS參數、run_id、seeds、原始觀測與獨立真值、誤差與首次定位時間、分段結論 |
| 室內I0（13頁） | 六Anchor新位置／高度、場地圖與照片、Tag／RPi設定 |
| I1（14–17頁） | 專題設備移動RSSI與反應延遲、獨立位置真值及最終採用流程 |
| I2（18–20頁） | 六Anchor定點／移動定位、四／六Anchor同資料比較、預定時點與有效率 |
| I3（21–23頁） | 多Target新實測、獨立RPi參考、Target誤差與召回分母 |
| I4（24–25頁） | RPi BLE上雲、瀏覽器接收時間、斷網恢復與實測延遲 |
| 價值（26–32頁） | 使用前後面積／時間／人力、訪談、租用流程、硬體與維運估算 |

歷史四Anchor定位數據、環境BLE靜止波動與合成階躍延遲分開標示，不當作六Anchor或山區驗證。沒有預先設定的分母不填成功率。空白結果欄是未知，不是0。

## 外部研究來源

查核2026-12-08。官方消防案例支持徒步／空中協同現況；Bluetooth SIG支持廣播／掃描與鏈路因素；NOAA用於PLB差異；論文用於射頻輔助無人機搜索研究背景，不移植他人成果。

- [S1] 高雄市政府消防局，經四日艱困搜救 消防局尋獲玉山後四峰失聯登山客，2025-12-01。https://fdkc.kcg.gov.tw/News_Content.aspx?n=EF5454228AD21A21&s=BD557EE58C812F38&sms=6BCA88A6633BE86E
- [S2] Bluetooth SIG, Understanding Bluetooth Range. https://www.bluetooth.com/learn-about-bluetooth/key-attributes/range/
- [S3] Bluetooth SIG, Bluetooth Core 5.4 Technical Overview v1.1.1, §1.1.1. https://www.bluetooth.com/wp-content/uploads/2023/02/2301_5.4_Tech_Overview_FINAL.pdf
- [S4] NOAA SARSAT, 406MHz Emergency Distress Beacons. https://www.sarsat.noaa.gov/emergency-406-beacons/
- [S5] Oh & Han (2021), Smart Search System of Autonomous Flight UAVs for Disaster Rescue, Sensors 21(20),6810. https://doi.org/10.3390/s21206810
- [S6] 本專題 docs/report/methods.md、src/ble_inventory/positioning.py；室內方法及實作對照。
- [S7] 本專題 docs/report/rssi-cascade-experiment.md，TEST-054／055，2026-12-03；static_03凍結後新180秒RSSI資料，66合格位址。
- [S8] 本專題 docs/report/report-draft.md、docs/handoffs/HW-003-static-calibration.md，TEST-032／035／037／038／039。
- [S9] 本專題 docs/collaboration/tasks.md、docs/reviews/2026-12-05-member-online-ls.md，TEST-056；模擬尚未完整重現。
- [S10] 本專題 docs/report/report-draft.md，TEST-027；AWS合成通路已驗、RPi實機上雲待驗。
- [S11] 使用者2026-12-08需求與兩張課程參考圖片；NABCDR定義採課程D=Demonstration、R=Resources。
- [S12] Espressif, Introducing ESP32-C3. https://www.espressif.com/en/news/ESP32_C3 ; 晶片具Coded PHY能力不等於既有韌體／掃描端已啟用相容模式。

## 驗證與限制

TEST-058：Spaces保存成功、34頁全部渲染並逐頁檢視；修正第9頁場景表與頁尾重疊、第33頁長URL溢出，再渲染檢視。原生表格、架構圖及RSSI圖表可編輯。逐頁來源在講者備註。未開PowerPoint檢查或新增硬體／雲端／Gazebo實驗。

交接：[CDX-FINAL-SAR-DECK.md](../handoffs/CDX-FINAL-SAR-DECK.md)。
