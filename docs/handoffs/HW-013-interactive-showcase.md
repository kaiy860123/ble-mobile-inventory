# HW-013：GitHub雙展示與教室互動模擬

交付／審查：Codex；基準878564b，主分支main。使用者已授權修改同步GitHub。狀態：本地功能／數值／UI與GitHub Pages正式互動驗收通過（TEST-089／090）；非實機精度。

首頁共用搜救工作台，Gazebo分頁內建合成航位／RSSI並可匯入組員的標準回放；教室分頁可單點／自動採滿12點、暫停／重設、5／10秒與加速、非XIAO開關、RSSI波動／遮蔽及模型設定、位置／候選範圍、即時RSSI／每點秒格、真值疊圖、JSON與重載。marker-preview書籤導到?view=classroom。舊現場與一般回放在operations.html，實體權限與AWS政策未放寬。

source：web/simulation.js純模型、showcase.js與showcase.css、index.html；operations.html保留舊頁；server.py只優先送原操作台，build加入showcase入口及woff2。新增Node與browser案例；既有Gazebo測試與靜態權限案例改讀operations，安全斷言仍在。

TEST-089：397 pytest（含browser），15 Node，build成功；JS與獨立Python均值／RMS基準1e-10一致。新browser真實DOM操作12點與3非XIAO區域／下載／重載／手機／字型，RPi API0與外部資源0。仍有兩個既有aiohttp棄用提示。首次舊路由／DOM等待失敗與修正保留ISSUE-055；不刪測試。

資料為browser-synthetic，真值只生成／評估，不進求解或預設JSON；格點90%是模型權重，不是實驗涵蓋率。Gazebo真實工程／成果仍待組員資料，匯入則保留其原估計，不補造區域。RPi最後成功版本仍v0.3，網路限制另案，不因本GitHub展示而刷機或改AWS。

unslop已安裝至Codex技能目錄；來源heydamir/unslop，Damir Sokolovsky（@heydamir），CC BY 4.0。Noto Sans TC Variable5.3.2採OFL1.1，自架並附授權。設計audit／方向／九項修正在docs/design/interactive-showcase.md。

發布／還原：先build→完整檢查→推main→確認ci-pages與公開三入口／JS／CSS／字型。若需回退僅回退本任務提交與建置來源，保留其他實驗資料、RPi設定與私密salt；無需移除原數據。正式網址互動驗收已通過；後續用實際Gazebo／新12點真值資料分開驗收。

正式發布：4b309be，Actions run 24（48773162918）verify-build／publish成功；首頁https://kaiy860123.github.io/ble-mobile-inventory/，教室?view=classroom。線上12點4設備、3非XIAO範圍、字型及資產核對通過；RPi API0、JS例外0。詳細TEST-090。
