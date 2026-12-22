# FinalProject：宿舍植物環境預警

基礎程式設計期末專題（115-1）。使用 ESP32 + DHT11 讀取溫濕度，透過 MQTT 傳送到 Node-RED 顯示，溫濕度超出植物適合的範圍時跳出預警。

## 目錄

1. [解決的情境（使用者故事）](#1-解決的情境使用者故事)
2. [硬體清單與接線表](#2-硬體清單bill-of-materials與接線表)
3. [系統架構圖與裝置爆炸圖](#3-系統架構圖與裝置爆炸圖)
4. [MQTT Topic 規劃表](#4-mqtt-topic-規劃表)
5. [安裝與執行步驟](#5-安裝與執行步驟)
6. [程式說明](#6-程式說明)
7. [已知問題與未來工作](#7-已知問題與未來工作)
8. [參考資料與 AI 使用聲明](#8-參考資料與-ai-使用聲明)

## 專案結構

```
FinalProject/
├── esp32/
│   ├── main.py                  # ESP32 主程式：Wi-Fi、DHT11、MQTT 發布
│   └── wifi_config.example.py   # 設定檔範例（真正的 wifi_config.py 不上傳）
├── src/
│   ├── main.py                  # 電腦端程式：訂閱、預警、存成 CSV
│   ├── mqtt_config.example.py   # 設定檔範例（真正的 mqtt_config.py 不上傳）
│   ├── pyproject.toml           # uv 專案設定
│   └── uv.lock
├── node-red/
│   └── flow.json                # Node-RED 流程（Dashboard 2.0）
├── docs/
│   ├── architecture.png         # 系統架構圖
│   ├── exploded_view.png        # 裝置爆炸圖
│   └── topics.md                # MQTT Topic 規劃與 QoS 說明
├── slides/                      # 期末簡報
├── video/                       # 展示影片
├── .gitignore
└── README.md
```

## 1. 解決的情境（使用者故事）

身為〔在外面租房子的學生〕，我希望〔隨時在手機或電腦上看到房間的溫度與濕度〕，以便〔在房間太熱、太冷、太潮濕或太乾燥時收到預警，及時開窗、除濕或澆水，讓房間裡的植物健康生長〕。

### 功能

- ESP32 每 10 秒讀取一次 DHT11 的溫度與濕度，透過 MQTT 發布
- Node-RED Dashboard 顯示溫度、濕度儀表與最近 24 小時的趨勢圖
- 溫濕度超出範圍時，Dashboard 跳出預警通知，並顯示建議的處理方式
- 電腦端程式在終端機顯示每筆資料與狀態，並存成 CSV 方便日後分析

## 2. 硬體清單（Bill of Materials）與接線表

| 項目 | 數量 | 說明 |
|---|---|---|
| ESP32 開發板（WROOM-32） | 1 | 主控板，支援 Wi-Fi |
| DHT11 溫濕度感測器 | 1 | 溫度與濕度量測 |
| 麵包板 | 1 | 固定元件與接線 |
| 杜邦線 | 若干 | 連接元件 |
| USB 傳輸線 | 1 | 供電與燒錄程式 |

### 接線表

| 元件 | 元件腳位 | ESP32 腳位 | 電壓 | 備註 |
|---|---|---|---|---|
| DHT11 | VCC (+) | 3V3 | 3.3V | 紅色杜邦線 |
| DHT11 | DATA (out) | GPIO4 | 3.3V | 橙色杜邦線，程式中 `Pin(4)` |
| DHT11 | GND (-) | GND | — | 黑色杜邦線 |

> 使用三腳的 DHT11 模組板時，板上已內建上拉電阻，可直接接線。若使用四腳的 DHT11 裸元件，DATA 與 VCC 之間需要再加一顆 10kΩ 上拉電阻。

### DHT11 規格

| 項目 | 範圍 | 誤差 |
|---|---|---|
| 溫度 | 0–50°C | ±2°C |
| 濕度 | 20–90% RH | ±5% RH |
| 取樣間隔 | 至少 1 秒（本專題每 10 秒一次） | — |

## 3. 系統架構圖與裝置爆炸圖

### 系統架構圖

![系統架構圖](docs/architecture.png)

資料流：

1. **DHT11** 量測溫濕度，透過 GPIO4 單線數位訊號傳給 ESP32。
2. **ESP32** 連上 Wi-Fi，把資料包成 JSON（例如 `{"t": 26, "h": 62}`），用 MQTT 發布到 Broker。
3. **MQTT Broker**（`mqtt.clearsky.idv.tw`，TLS 加密的 8883 埠）負責轉送訊息。
4. **Node-RED** 訂閱同一個 Topic，在 Dashboard 顯示儀表、趨勢圖與預警通知。
5. **電腦端程式**（`src/main.py`）也訂閱同一個 Topic，在終端機顯示並存成 CSV。

### 裝置爆炸圖

![裝置爆炸圖](docs/exploded_view.png)

組裝順序：

1. 把 ESP32 開發板插在麵包板上，讓兩排腳位分別跨在麵包板中間凹槽的兩側。
2. 把 DHT11 插在麵包板的另一區，不要和 ESP32 的腳位在同一排。
3. 依接線表用杜邦線連接 VCC、DATA、GND。
4. 用 USB 傳輸線連接 ESP32 與電腦，供電並燒錄程式。
5. 把裝置放在植物旁邊，避開陽光直射與冷氣出風口，量到的才是植物周圍的環境。

## 4. MQTT Topic 規劃表

| Topic | 方向 | Payload 範例 | QoS | Retain | 說明 |
|---|---|---|---|---|---|
| `D1546572/aita/esp32/dht11` | ESP32 → Broker → Node-RED、電腦端 | `{"t": 26, "h": 62}` | 1 | 否 | 每 10 秒發布一次溫濕度 |

- `t`：溫度（°C，整數）
- `h`：相對濕度（%，整數）
- Topic 命名規則是 `學號/課程/裝置/感測器`，用學號開頭，避免和其他同學的 Topic 衝突。詳見 [docs/topics.md](docs/topics.md)。

### QoS 與 Retain 的選擇理由

- **QoS 1**：確保訊息至少送達一次。溫濕度資料需要可靠送達，偶爾重複送出不會造成問題。
- **Retain = 否**：溫濕度是即時資料，保留舊數值沒有意義。若設為保留，新訂閱者會收到過期的資料。

### 預警門檻

Node-RED 與電腦端程式都用同一組門檻判斷，由上往下檢查，符合第一個條件就顯示該訊息：

| 條件 | 顯示訊息 |
|---|---|
| 溫度 ≥ 32°C | 溫度過高，請開窗或把植物移到陰涼處 |
| 溫度 ≤ 15°C | 溫度過低，請把植物移到溫暖的地方 |
| 濕度 ≥ 80% | 濕度過高，請通風或除濕，避免發霉 |
| 濕度 ≤ 40% | 濕度過低，記得幫植物澆水 |
| 以上皆否 | 環境正常 |

Node-RED 只在狀態**改變**時跳出通知，避免每 10 秒重複跳出同一則預警。

### 斷線與失效處理

| 情況 | 程式的處理方式 |
|---|---|
| Wi-Fi 連不上 | `connect_wifi()` 嘗試 30 秒後回傳 False，印出提示，程式結束 |
| Broker 連不上 | `connect_mqtt()` 連線失敗時印出錯誤訊息並回傳 None，程式結束 |
| DHT11 讀取失敗 | 捕捉例外，印出「發生錯誤」，等 10 秒後繼續嘗試 |
| 發布失敗 | 捕捉例外，印出錯誤並繼續迴圈，不會讓程式崩潰 |
| 電腦端收到格式錯誤的資料 | 印出「收到格式錯誤的資料」並略過，不會讓程式崩潰 |
| 電腦端或 Node-RED 與 Broker 斷線 | paho-mqtt 與 Node-RED 的 MQTT 節點都會自動重新連線 |

## 5. 安裝與執行步驟

### 事前準備

- ESP32 已燒錄 MicroPython 韌體（建議 1.22 以上）
- 電腦已安裝 [Thonny](https://thonny.org/)、[uv](https://docs.astral.sh/uv/) 與 [Node-RED](https://nodered.org/)
- 已取得 MQTT Broker 的帳號與密碼

### ESP32 端

1. 用 Thonny 連上 ESP32，安裝 MQTT 套件：在 Shell 先連上 Wi-Fi，再執行
   ```python
   import mip
   mip.install("umqtt.simple")
   ```
   也可以用 Thonny 的「工具 → 管理套件」搜尋 `umqtt.simple` 安裝。
2. 複製 `esp32/wifi_config.example.py`，存成 `esp32/wifi_config.py`，並填入你自己的 Wi-Fi 與 MQTT 設定。`wifi_config.py` 已被 `.gitignore` 排除，不會上傳到 GitHub。
3. 使用 Thonny 將 `esp32/main.py` 與 `wifi_config.py` 上傳到 ESP32，並存成 `main.py` 與 `wifi_config.py`。
4. 按下 ESP32 的 EN 按鈕重新開機，程式會自動執行。
5. Shell 應依序出現「WiFi 連線成功」、「MQTT 連線成功」，接著每 10 秒出現一次 `publish:`：
   ```
   WiFi 連線成功: ('192.168.1.23', '255.255.255.0', '192.168.1.1', '192.168.1.1')
   MQTT 連線成功
   publish: {"t": 26, "h": 62}
   ```

### 電腦端

1. 複製 `src/mqtt_config.example.py`，存成 `src/mqtt_config.py`，填入 Broker 位址、帳號與密碼。`mqtt_config.py` 已被 `.gitignore` 排除。
2. 進入 `src/` 建立環境並執行：
   ```bash
   cd src
   uv sync
   uv run main.py
   ```
3. 終端機會顯示每筆資料與目前狀態：
   ```
   MQTT 連線成功，開始訂閱 D1546572/aita/esp32/dht11
   2026-12-22 22:20:40  溫度 26°C  濕度 62%  環境正常
   2026-12-22 22:20:50  溫度 26°C  濕度 85%  濕度過高，請通風或除濕，避免發霉
   ```
4. 資料同時存到 `src/dht11_log.csv`（欄位：時間、溫度、濕度、狀態），可用 Excel 開啟。按 `Ctrl + C` 結束程式。

### Node-RED 儀表板

1. 執行 `node-red`，在瀏覽器開啟 `http://localhost:1880`。
2. 右上角選單 → **Manage palette** → **Install**，搜尋並安裝 `@flowfuse/node-red-dashboard`（Dashboard 2.0）。
3. 右上角選單 → **Import**，選擇 `node-red/flow.json` 匯入。
4. 雙擊「訂閱 DHT11」節點 → 編輯 Broker「clearsky (TLS 8883)」→ **Security** 分頁，填入 MQTT 帳號與密碼。flow.json 不含任何密碼，所以每台電腦都要自己填一次。
5. 按右上角 **Deploy**，「訂閱 DHT11」節點下方出現綠色的 connected 表示連線成功。
6. 開啟 `http://localhost:1880/dashboard`，確認溫濕度儀表與趨勢圖每 10 秒更新一次。手機和電腦在同一個網路時，也可以用 `http://電腦的IP:1880/dashboard` 開啟。

Node-RED 流程：

```
訂閱 DHT11 ─┬─ 取出溫度 ─┬─ 溫度儀表
            │            └─ 溫濕度趨勢圖
            ├─ 取出濕度 ─┬─ 濕度儀表
            │            └─ 溫濕度趨勢圖
            ├─ 判斷環境狀態 ─┬─ 目前狀態（文字）
            │                └─ 狀態改變才通知 → 不是正常才跳通知 → 預警通知
            └─ 原始資料（debug）
```

## 6. 程式說明

### `esp32/main.py`

| 名稱 | 用途 |
|---|---|
| `TOPIC`、`CLIENT_ID` | 發布的 Topic 與這台 ESP32 在 Broker 上的名稱 |
| `sensor` | DHT11 物件，接在 GPIO4 |
| `connect_wifi()` | 開啟 Wi-Fi 並連線，每秒檢查一次，最多等 30 秒；成功回傳 True，失敗回傳 False |
| `connect_mqtt()` | 建立 TLS 加密連線，用帳號密碼登入 Broker；成功回傳 client，失敗回傳 None |
| `main()` | 先連 Wi-Fi、再連 MQTT，接著無限迴圈：讀取 DHT11 → 轉成 JSON → 發布 → 等 10 秒 |

Wi-Fi 與 MQTT 的帳號密碼都從 `wifi_config.py` 匯入，程式本體沒有任何密碼。

### `src/main.py`

| 名稱 | 用途 |
|---|---|
| `check(t, h)` | 依預警門檻判斷環境狀態，回傳要顯示的訊息 |
| `save(now, t, h, status)` | 把一筆資料加到 CSV；檔案不存在時先寫入標題列 |
| `on_connect()` | 連上 Broker 後訂閱 Topic；連線失敗時印出原因 |
| `on_message()` | 收到訊息時解析 JSON，印出溫濕度與狀態，並存成 CSV |

## 7. 已知問題與未來工作

### 已知問題

- 本機 Mosquitto Broker 尚未安裝成功，目前使用課堂提供的 Broker。
- 在 iPhone 熱點下，部分 MQTT 連線可能被阻擋，需改用一般 Wi-Fi。
- DHT11 精準度較低，溫度誤差約 ±2°C，濕度誤差約 ±5%。
- ESP32 端的 TLS 連線有加密，但沒有驗證 Broker 憑證（`CERT_NONE`），因為 ESP32 上沒有放 CA 憑證。電腦端與 Node-RED 則會驗證憑證。
- ESP32 和 Broker 斷線後不會自動重連，需要按 EN 鍵重新開機。

### 未來工作

- 加入土壤濕度感測器，判斷植物是否缺水
- 加入 RGB 燈或蜂鳴器作為本地警示
- 加入 LINE 推播，濕度過高時通知手機
- 保存長期紀錄，計算日均值並繪製趨勢圖（電腦端已先存成 CSV）
- ESP32 斷線時自動重新連線 Wi-Fi 與 MQTT

## 8. 參考資料與 AI 使用聲明

### 參考資料

- MicroPython DHT 驅動：<https://docs.micropython.org/en/latest/esp32/quickref.html#dht-driver>
- MicroPython `umqtt.simple`：<https://github.com/micropython/micropython-lib/tree/master/micropython/umqtt.simple>
- paho-mqtt（Python MQTT 套件）：<https://eclipse.dev/paho/files/paho.mqtt.python/html/>
- Node-RED 官方文件：<https://nodered.org/docs/>
- FlowFuse Dashboard 2.0：<https://dashboard.flowfuse.com/>
- uv 官方文件：<https://docs.astral.sh/uv/>

### AI 使用聲明

- **使用的工具**：Claude（對話）與 Claude Code
- **使用的範圍**：
  - 協助除錯接線與 MQTT 連線問題
  - 提供程式碼草稿，包含 Wi-Fi 連線、DHT11 讀取與 MQTT 發布
  - 協助整理 Git 流程與 README 結構
  - 產生 Node-RED `flow.json`、電腦端程式 `src/main.py`，以及系統架構圖與裝置爆炸圖
- **我自己做的修改與驗證**：
  - 依照實際接線修正 GPIO 腳位與電壓
  - 逐步測試 DHT11、Wi-Fi 與 MQTT，確認每個階段都能正常運作
  - 把 Wi-Fi 與 MQTT 密碼移到 `wifi_config.py`，並排除於 Git 之外
  - 能說明程式中每個函式的用途與運作方式
