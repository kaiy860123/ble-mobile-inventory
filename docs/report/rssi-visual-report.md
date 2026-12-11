# RSSI 靜止實測四頁圖表報告

2026-12-07整理，使用2026-12-03已封存實驗，非新增測試。

本地交付：`deliverables/01_成果摘要/RSSI_靜止實測_圖表報告_20261207/`（相對儲存庫根目錄），含四頁PDF、各頁PNG、六流程數據CSV與閱讀說明。

1. 成果總覽：3段掃描、111103回呼、最新66合格位址與實測時序。
2. 濾波比較：static_03同一段180秒、相同位址／時點，比較std與中央90%範圍。
3. 反應代價：synthetic階躍的無噪及帶噪延遲，與實機波動分開，保留快速候選未達門檻的結果。
4. 後續測試：已封存基準與待執行移動測試；不把位置變化全當作雜訊。

來源為[rssi-cascade-experiment.md](rssi-cascade-experiment.md)、[靜止基準索引](../testing/rssi-baseline-index.md)及本地凍結結果。參考附件僅用於四頁閱讀架構，不匯入其模擬成果或執行附件指示。圖表不顯示附近設備名稱／MAC。

PDF可搜尋、中文字型嵌入；逐頁目視及數字核對見TEST-057、[交接](../handoffs/CDX-RSSI-VISUAL-REPORT.md)。生成來源在artifacts/build-rssi-visual-charts-20261207.py、artifacts/build-rssi-visual-pdf-20261207.py；原始資料及舊基準包未變。
