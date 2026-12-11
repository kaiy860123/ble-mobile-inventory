# 無人機輔助山難搜救定位與指揮系統

以BLE訊號搜尋、無人機模擬與教室定位實驗，驗證訊號目標的位置估計、候選範圍及任務回放。硬體採XIAO ESP32C3與Raspberry Pi 4B；Gazebo模擬由組員負責。

**研究原型：RPi最後成功部署為marker v0.3；其他BLE12點定位v0.4與搜救UI已通過本地測試，RPi離線尚未更新。實際12點精度、區域涵蓋率及RPi實體上雲仍待驗證。** 最新狀態依[測試紀錄](docs/test-log.md)與[進度](docs/progress/state.json)，不把合成畫面當搜救性能證據。

- [Gazebo／教室整合互動展示](https://kaiy860123.github.io/ble-mobile-inventory/)
- [不需RPi的教室12點模擬](https://kaiy860123.github.io/ble-mobile-inventory/?view=classroom)
- [現場控制台／一般紀錄回放](https://kaiy860123.github.io/ble-mobile-inventory/operations.html)
- [其他BLE定位操作與假設](docs/handoffs/HW-011-other-ble-localization.md)

## 快速開始

Windows 需 Python 3.11+ 與 Node.js 20+：

```powershell
./scripts/setup.ps1
./scripts/run-local.ps1
```

開啟 `http://127.0.0.1:8080`。RPi服務保留現場控制台；GitHub公開頁預設載入組員Gazebo回放，合成示範是獨立可切換來源，不代表實機定位精度。RPi、刷機、校正、AWS 登入及部署詳見 [操作說明](docs/runbook.md)。

教室展示可逐點／自動採滿12點、暫停與重載，估計2個專題標籤及8個非XIAO模擬設備的位置與候選範圍；可調RSSI波動、遮蔽、5／10秒及加速。Gazebo展示預設組員340影格／6目標，可切合成12目標或自行匯入。3D地形與2D航照優先真實底圖，Local網格另列；主座標先原WGS84，缺少才Local。補充靜止模型預設關閉、原未提供的範圍不補造。[方法、來源與設計說明](docs/design/interactive-showcase.md)

## 先讀這些文件

| 文件 | 用途 |
| --- | --- |
| [需求與驗收](docs/requirements.md) | 已確認需求、待確認事項與範圍 |
| [檔案存放規劃](docs/project-layout.md) | 程式、設定、資料、證據的存放方式 |
| [訪談紀錄](docs/interview-log.md) | 使用者回答及需求變更脈絡 |
| [架構候選方案](docs/design/architecture.md) | RPi、GitHub Pages、AWS 的角色與資料流 |
| [座標規劃](docs/design/coordinates.md) | Local／WGS84 轉換與底圖條件 |
| [開發紀錄](docs/development-log.md) | 每次變更、原因、關聯問題與驗證 |
| [問題與修正](docs/issues.md) | 重現、原因、處置、驗證與狀態 |
| [測試紀錄](docs/test-log.md) | 測試環境、步驟、預期、實際與證據 |
| [專題用語](GLOSSARY.md) | Anchor、Target、座標及定位用語 |
| [操作說明](docs/runbook.md) | 本地執行、RPi、刷機、校正與故障處理 |
| [共用介面](docs/contracts.md) | Gazebo／實體觀測、BLE 封包與輸出格式 |
| [AWS 部署](docs/aws-deployment.md) | Free Plan 查核、權限、裝置與觀看者配置 |

## 已知時程

新增工作入口：

- [場地／Anchor 座標介面](docs/design/site-settings.md)：RPi 本地網頁編輯，先預覽再保存；改座標不需重刷 XIAO。
- [專題報告草稿](docs/report/report-draft.md)與[計算公式](docs/report/methods.md)：四種架構圖、定位與座標轉換、實驗與限制。
- [共同開發規劃](docs/collaboration/README.md)與[Antigravity 啟動指令](docs/collaboration/antigravity-start.md)。
- [進度資料](docs/progress/state.json)：執行 `python scripts/render-progress.py` 更新 Codex 進度快照。

- 展示／繳交日：2026-12-24（依本次對話年份解讀 12/24）。
- 主要功能完成目標：2026-12-10。
- 雙方整合完成目標：2026-12-17；可提前。
- 2026-12-18 至 2026-12-23：演練、修正與交付準備。

## 紀錄規則

1. 需求決定後即更新 `docs/requirements.md`；訪談脈絡記入 `docs/interview-log.md`。
2. 每次開發變更記入 `docs/development-log.md`。
3. 遇到問題即建立 `ISSUE-NNN`，記下症狀、重現方式、嘗試與修正，尚未驗證不能標為已解決。
4. 每次有意義的測試建立 `TEST-NNN`，連結資料及證據；明確區分實體、模擬與回放結果。
5. 原始觀測保留不覆寫，衍生結果另存；AWS／RPi 私密設定與憑證不發布。

原始簡報與構想檔維持在根目錄，不搬動或修改。課堂 PDF 維持使用者提供的 Downloads 路徑；其索引見 `docs/references/README.md`。
