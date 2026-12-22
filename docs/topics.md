# MQTT Topic 規劃表

| Topic | 方向 | Payload 格式 | 範例 | QoS | Retain | 說明 |
|---|---|---|---|---|---|---|
| `D1546572/aita/esp32/dht11` | ESP32 → Node-RED | JSON：`{"t": 溫度, "h": 濕度}` | `{"t": 25, "h": 60}` | 1 | false | 每 10 秒發布一次 DHT11 的溫度（°C）與相對濕度（%） |

## Topic 命名規則

`學號/課程/裝置/感測器`

- `D1546572`：學號，避免和其他同學的 Topic 衝突
- `aita`：課程代號
- `esp32`：發布資料的裝置
- `dht11`：感測器名稱

## QoS 說明

| QoS | 名稱 | 說明 |
|---|---|---|
| 0 | At most once | 最多送一次，不確認，可能遺失 |
| 1 | At least once | 至少送達一次，Broker 會回 PUBACK 確認，可能重複 |
| 2 | Exactly once | 剛好一次，四次交握，最可靠但最慢 |

本專題使用 **QoS 1**：溫濕度資料希望確實送到 Node-RED，偶爾重複一筆不影響結果，又比 QoS 2 輕量，適合 ESP32。

## Retain 說明

設定為 `false`：溫濕度每 10 秒就會更新，不需要 Broker 保留最後一筆給新訂閱者。
