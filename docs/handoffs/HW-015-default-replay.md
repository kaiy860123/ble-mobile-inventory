# HW-015：預設組員回放與地理資訊優先

Codex整合／審查，基準dba9614；TEST-092本地與正式發布均驗收通過。

預設即載入組員340影格／六目標，合成12目標在資料來源選單。重播保留資料，重載網站恢復組員預設。失敗顯示錯誤，不偷換來源；請求編號保護晚回覆不覆蓋最新選擇。自訂匯入保留。

3D MapLibre延用，2D改既有Leaflet讀同一NLSC航照，Local網格另列。無WebGL時先到2D；無地理資訊才Local，有設備原WGS84但無場地原點仍可上底圖。清單、主位置與地圖優先原WGS84，Local次要；缺有效原WGS84才主顯示Local，不改原資料或捏造原點。2D標籤避讓、座標分行。

補充模型是另用快照RSSI與航位、假設靜止的90%模型權重候選範圍，不是原定位器誤差圈；因組員註記目標移動，UI預設關閉，操作旁提供說明與開關。教室流程與模型保持。

修改web/showcase.js/css、index、flight-geography／flight-basemap與新增flight-flatmap，build附既有Leaflet授權，未新增套件。TEST-092完整399Python／20JS、最終3browser通過；實際2D航照6目標、WGS84、重播／切換／重載與例外0通過。503／慢回應競態／無WebGL／WGS84與Local衝突皆有案例。原控制台、原始附件、RPi與AWS不動。

發布依使用者同步GitHub授權；回退只回本任務提交，保留原資料。正式網址驗收後更新本交接／看板。真值精度仍未驗，原檔未提供的不確定範圍不能冒充已取得。


整合注意：run29在AG-001共用HeadlessBrowser啟動失敗，未進產品斷言，398其他案例通過。Codex修改tests/browser/test_site_settings_browser.py的啟動／清理與診斷，影響所有browser；依ISSUE-058重驗。沒有改AG-001產品權限或其他人未提交工作。

TEST-092正式發布完成：來源857ac9f（含a019f3c），Actions run30（48786016447）verify-build／publish成功，399Python／20JS通過。正式網址預設自動載入340影格／6目標、重新開始保留原資料、切換合成12目標與重載恢復team、補充模型預設關閉、2D航照loaded=true／6點，WGS84主顯示緯23.4507511／經120.2855646、JS例外0。入口HTML／CSS／字型與所有相關動態JS／共用chunk、回放／授權檔均HTTP200且SHA與來源／建置一致。證據artifacts/default-showcase-production.json、default-showcase-entry-verification.json及default-showcase-assets-verification.json。原範圍缺失不補造，非實機精度驗收。
