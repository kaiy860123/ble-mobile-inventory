# 移動目標範圍：接線與數值參考

完整修改說明：[Gazebo-移動目標定位範圍修改說明](../../docs/handoffs/Gazebo-移動目標定位範圍修改說明.md)。

- `fixture/example-replay.json`：可直接在專題網頁「匯入Gazebo回放」開啟。
- `fixture/metadata.json`、`fixture/snapshots.jsonl`：轉換前的完整輸出範例。
- `reference_ekf.py`：CV 預測、RSSI 雅可比、NIS 與 Joseph 更新的數值函式；需要 numpy，沒有完整初始化或品質管理。
- `generate-example.py`：產生新的**合成格式範例**；指定初值後做解析運動預測，沒有執行 Gazebo／RSSI 動態定位，不是精度證據。

```bash
python examples/moving-target/generate-example.py --output moving-example-new
python scripts/convert-gazebo-replay.py moving-example-new --output moving-example-new-replay.json
```

兩個輸出路徑都必須尚未存在。只匯入附帶 JSON 不必安裝 Python。

預期：t=0量測更新；t=2、4只有運動預測；t=6失聯，停止顯示當下範圍。T02始終未偵測，不虛增盤點數。來源始終標記 synthetic。

欄位 schema：[moving-target-extension.schema.json](../../src/contracts/moving-target-extension.schema.json)。Schema只檢查型別／欄位；時間一致、協方差正定及歷史不可倒退，還需通過轉換器與網頁驗證。
