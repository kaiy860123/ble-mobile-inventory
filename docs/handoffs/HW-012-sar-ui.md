# 山難搜救UI主題更新

2026-12-11，Codex實作與審查。implementation=done、local_validation=passed、deployment=pending（RPi離線）。基於目前含v0.4其他BLE定位的未提交工作區，沒有重設分支或覆蓋其他實驗。

兩個頁面均以「無人機輔助山難搜救定位與指揮系統」為標題，使用山岳／搜救標誌、深綠／橘、定位指揮台與教室定位實驗分頁。動態巡查詞彙改為搜尋任務，待定位Target顯示為訊號目標。保留BLE訊號與已確認人員的區分；研究原型、模擬／實機／回放狀態繼續呈現，未新增不存在的救援數據。

定位指揮台、座標設定、其他BLE候選區域、5／10秒採樣、自動穩定、匯出、回放及舊備援模式保持原本行為。共用sar-theme.css只覆寫視覺，sar-mark.svg為本專題原生向量圖，不依賴外部圖片／字型下載。

TEST-087：6JS、build、19相關後端／設定測試、真實Chromium12點流程及兩個viewport主頁皆通過；主頁與手機圖已目視，數據是合成回放。全回歸393案屬前一輪其他BLE核心證據，本次不重稱已重新跑393案。

RPi 192.168.31.82及192.168.50.243再次SSH／HTTP逾時，未部署，正式最後成功版本仍v0.3。恢復後先核正式來源hash與備份；應將v0.4三後端及本UI的server.py／完整index、theme、main／marker bundles一起整合，不只換CSS或覆蓋舊配置。既有部署腳本的單一marker入口清單要補上sar-theme.css／sar-mark.svg與main入口所有依賴；部署前核兩頁HTTP、CSS／SVG／JS、原配置與雲端disabled、session與其他BLE身分保存，再以實機browser驗收。原設定、raw、舊歷史、salt及備援profile不能放分享包或覆蓋。

檔案：web/index.html、web/main.js、web/site-settings.js、web/public/marker.html、sar-theme.css、sar-mark.svg、server.py的legacy導覽，以及既有兩個測試的介面文字期待。沒有改定位公式、韌體或AWS。
