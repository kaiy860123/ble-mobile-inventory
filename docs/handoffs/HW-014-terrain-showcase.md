# HW-014：3D底圖、座標常駐與多目標

Codex整合／審查；基準0161202。implementation=done、publication=verified；TEST-091與正式網站通過。

使用：首頁可直接玩12個合成飛行目標，或按「組員回放（6目標）」載入附件的340影格；拖曳／播放持續更新原估計座標、RSSI、品質與位置時間。預設3D航照＋真實高程（倍率1×），右鍵旋轉；可切Local平面。教室重設後採滿12點可解2標籤＋8非XIAO。全部範圍同時低透明顯示，選取加強；點加大、白框、標籤避讓。原現場控制台保留。

來源邊界：檔名含玉山／PX4，但內容metadata是嘉義與ArduCopter、原註記目標移動。按原檔地理座標顯示；原6目標不增造。公開team-chiayi.json僅去敘述／重複版本，數值完全保留、原附件SHA可追。原檔仍在忽略的組員資料夾。

原檔沒有協方差／範圍。新增靜止假設下的補充RSSI模型（獨立MAP與90%模型權重），不覆寫原估算；詳contracts及methods。來源、過期／缺資料標籤與開關必須保留；模型對移動目標可能失準，不能宣稱原定位器信賴區間或真實精度改善。

修改：web/flight-basemap.js、flight-geography.js、showcase.js/css、simulation.js及index；scripts/prepare-team-showcase.py、build-web、npm lock與測試。MapLibre5.24.1修復XSS、audit0；BSD授權隨build，NLSC與Mapzen來源附圖。只即時讀公開圖資，無付費帳戶資源。

測試：398Python／19JS／build，最後受影響browser另2通過；聯網3D實際航照、DEM sourceLoaded=true、pitch55、6原標記／4模型區域，例外0。圖資離線備援／390px／非XIAO／真值隔離／匯出／重載均通過。證據artifacts/terrain-probe、showcase-browser、TEST-091；原始檔未含真值，沒有驗證山域精度。

交付：GitHub main／Pages依站立授權推送並核對。需要回退時只回退本任務來源提交，保留實驗與RPi設定。後續取得原packet／位置同步／不確定度與獨立真值後，才驗證組員定位器區域或移動目標模型；RPi／AWS未部署。

正式發布驗收（TEST-091）：來源12440c5＋備援選單修正1dd23d7，Actions run27／48781342847之verify-build與publish成功。正式網站實際操作12合成飛行目標、原六目標／340影格回放（第40影格4個補充模型範圍）、座標保持(16.92,18.62)、最後過期禁畫新範圍、教室12點10設備／8非XIAO均通過；航照與DEM sourceLoaded=true、RPi API0、JS例外0。公開JS／CSS／動態地圖模組與共用chunks、回放及授權檔與本地建置SHA256一致。證據artifacts/terrain-pages-verification.json、live-terrain-verification.json。非真值／實機精度驗收。
