# CDX-RSSI-VISUAL-REPORT：四頁實測圖表摘要

- 日期／交付：2026-12-07，Codex；狀態verified限文件、圖表與數字核對。需求為參考使用者四頁PDF的呈現方式，製作既有實驗的可視化報告。
- 基準：沿用main既有工作樹與已封存static-rssi-20261203-v1，不切換分支、不修改既有未提交核心／GNSS／組員成果。
- 交付：deliverables/01_成果摘要/RSSI_靜止實測_圖表報告_20261207/，含可搜尋四頁PDF、四張逐頁PNG、圖表數據CSV與閱讀說明。標準PDF副本output/pdf/rssi-static-visual-report.pdf。
- 修改範圍：新增本交接、視覺報告入口；追加test-log／issues／tasks，更新progress；圖表及PDF產生器、來源與QA證據在artifacts/rssi-visual-report-20261207。無產品／服務／API／韌體變更。
- 結構：第1頁成果與時序；第2頁六流程同段實測比較；第3頁合成反應延遲及問題；第4頁靜止基準與後續移動測試。使用參考PDF的閱讀結構，沒有執行附件內的指示或沿用其模擬數字。
- 驗證：TEST-057；6列CSV核對來源，4頁PDF抽字及151處段落邊界檢查，兩個CJK regular／bold字型嵌入，PDFium逐頁渲染目視。最終790425 bytes，SHA256 8bcb10bbee0c1aa1039ebe14749b094a7fbaf8e22b56fcec0b9248da3413c27e。
- 證據：artifacts/rssi-visual-report-20261207/manifest.json、chart-data.json、extracted-final.txt、page-1至4.png；產生器artifacts/build-rssi-visual-charts-20261207.py及build-rssi-visual-pdf-20261207.py。
- 限制：實測日期為2026-12-03，整理日期為2026-12-07；沒有新增掃描或移動測試。頁3延遲為synthetic，頁2為static_03實機，320案是舊軟體回歸證據，不能當定位精度。圖表隱去設備名稱／MAC，附近資料仍留本地忽略區。
- 下一步：收新移動資料後依既有固定參數與基準比對，再更新報告；先保留本版。沒有部署或改RPi，無回退需要。
