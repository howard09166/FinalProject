# FinalProject：宿舍植物環境預警

基礎程式設計期末專題（115-1）。**一句話說明：用 ESP32 + DHT11 每 10 秒量測房間溫濕度並判斷是否適合植物，紀錄存成 CSV，再用電腦端程式統計平均、最高、最低與每日平均。**

## 目錄

1. [解決的情境（使用者故事）](#1-解決的情境使用者故事)
2. [硬體清單與接線表](#2-硬體清單bill-of-materials與接線表)
3. [系統架構圖與裝置爆炸圖](#3-系統架構圖與裝置爆炸圖)
4. [MQTT Topic 規劃表](#4-mqtt-topic-規劃表)
5. [安裝與執行步驟](#5-安裝與執行步驟)
6. [程式架構](#6-程式架構)
7. [測試案例](#7-測試案例)
8. [已知問題與未來工作](#8-已知問題與未來工作)
9. [參考資料與 AI 使用聲明](#9-參考資料與-ai-使用聲明)

## 專案結構

```
FinalProject/
├── README.md
├── esp32/                       # 板子端 MicroPython 程式
│   ├── main.py                  # 主程式：每 10 秒讀取、判斷、存檔
│   ├── sensor.py                # 讀取 DHT11（遞迴重試）、判斷環境狀態
│   ├── connection.py            # 連 Wi-Fi、網路校時
│   └── wifi_config.example.py   # 設定檔範例（真正的 wifi_config.py 不上傳）
├── src/                         # 電腦端 Python 程式
│   ├── main.py                  # CLI 主選單
│   ├── analysis.py              # 預警判斷與統計
│   ├── storage.py               # CSV 存檔與讀取（遞迴重試）
│   ├── test_analysis.py         # 自動化測試
│   ├── pyproject.toml
│   └── uv.lock
├── docs/
│   ├── architecture.png         # 圖 3-1 系統架構圖
│   ├── exploded_view.png        # 圖 3-2 感測節點爆炸圖
│   └── make_diagrams.py         # 產生上面兩張圖的程式
├── slides/                      # 期末簡報（PDF + 原始檔）
└── video/                       # 展示影片 demo.mp4
```

## 1. 解決的情境（使用者故事）

身為〔在外面租房子的學生〕，我希望〔知道房間的溫度與濕度是否適合植物〕，以便〔在房間太熱、太冷、太潮濕或太乾燥時及時開窗、除濕或澆水，讓房間裡的植物健康生長〕。

### 痛點

- 白天去上課時房間門窗緊閉，夏天悶熱、雨季潮濕，回家才發現植物葉子枯黃或盆土發霉。
- 現在只能憑感覺判斷「好像有點悶」，沒有數字，也不知道一整天的變化。

### 功能需求

| 類別 | 功能 | 理由 |
|---|---|---|
| MVP | ESP32 每 10 秒量測溫濕度，依門檻判斷狀態並印出 | 核心資料來源 |
| MVP | ESP32 把每筆紀錄（含時間）存到 `esp32_log.csv` | 留下完整紀錄 |
| MVP | 電腦端讀取紀錄，計算平均、最高、最低、預警次數與每日平均 | 了解長期變化 |
| MVP | 電腦端可手動輸入讀數、修改預警門檻 | 沒有硬體時也能使用 |
| 未來 | MQTT 即時傳送、Node-RED Dashboard、手機通知 | 這次 MQTT 與 Node-RED 沒有實作成功，列為未來工作 |
| 未來 | LED／蜂鳴器現場警示、土壤濕度感測器 | 需要另外購買硬體 |

## 2. 硬體清單（Bill of Materials）與接線表

| 項目 | 型號 | 數量 | 說明 |
|---|---|---|---|
| ESP32 開發板 | ESP32 DevKit V1（ESP32-WROOM-32） | 1 | 主控板，內建 Wi-Fi |
| 溫濕度感測器 | DHT11 模組（3 腳） | 1 | 溫度與濕度量測 |
| 麵包板 | 830 孔或 400 孔 | 1 | 固定元件與接線（固定件） |
| 杜邦線 | 母對公 | 3 | 連接 DHT11 與 ESP32 |
| USB 傳輸線 | 需支援資料傳輸 | 1 | 供電（5V）與燒錄程式 |
| 電源 | 電腦 USB 埠或 5V 充電器 | 1 | 供電 |

### 接線表

| 元件 | 元件腳位 | ESP32 腳位 | 電壓 | 備註 |
|---|---|---|---|---|
| DHT11 | +（VCC） | 3V3 | 3.3V | 紅色杜邦線 |
| DHT11 | out（DATA） | GPIO4（D4） | 3.3V | 橙色杜邦線，程式中 `Pin(4)`；模組已內建上拉電阻 |
| DHT11 | −（GND） | GND | — | 黑色杜邦線 |

> 若使用四腳的 DHT11 裸元件，DATA 與 VCC 之間需要再加一顆 10kΩ 上拉電阻。

### DHT11 規格

| 項目 | 範圍 | 誤差 |
|---|---|---|
| 溫度 | 0–50°C | ±2°C |
| 濕度 | 20–90% RH | ±5% RH |
| 取樣間隔 | 至少 1 秒（本專題每 10 秒一次） | — |

## 3. 系統架構圖與裝置爆炸圖

### 系統架構圖

![圖 3-1 系統架構圖](docs/architecture.png)

資料流（誰量測 → 誰判斷 → 存到哪裡 → 誰統計）：

1. **量測**：DHT11 量測溫濕度，透過 GPIO4 單線數位訊號傳給 ESP32。
2. **校時**：ESP32 開機時連上 Wi-Fi，用 NTP 校正時鐘，紀錄的時間才會正確。
3. **判斷**：ESP32 依門檻判斷環境狀態，並在 Thonny 的 Shell 印出。
4. **儲存**：ESP32 把每筆紀錄寫入快閃記憶體的 `esp32_log.csv`。
5. **下載**：用 Thonny 把 `esp32_log.csv` 從 ESP32 下載到電腦。
6. **統計**：電腦端程式讀取紀錄檔，計算統計值與每日平均。

### 裝置爆炸圖

![圖 3-2 感測節點爆炸圖](docs/exploded_view.png)

組裝順序：

1. 把 ESP32 開發板插在麵包板上，讓兩排腳位分別跨在麵包板中間凹槽的兩側。
2. 把 DHT11 插在麵包板的另一區，不要和 ESP32 的腳位在同一排。
3. 依接線表用杜邦線連接 VCC、DATA、GND。
4. 用 USB 傳輸線連接 ESP32 與電腦（或 5V 充電器），供電並燒錄程式。
5. 把裝置放在植物旁邊，避開陽光直射與冷氣出風口。

## 4. MQTT Topic 規劃表

**本專題最後沒有實作 MQTT 與 Node-RED。** 實際測試時 MQTT 與 Node-RED Dashboard 一直無法成功運作，在期限內來不及解決，所以改成「ESP32 存檔 → 下載到電腦 → 電腦端統計」的方式完成，MQTT 與 Node-RED 列為未來工作（見第 8 節）。

原本規劃的 Topic 如下，供未來實作參考：

| Topic | 方向 | Payload 範例 | QoS | Retain | 說明 |
|---|---|---|---|---|---|
| `D1546572/aita/esp32/dht11` | ESP32 → Broker | `{"t": 26, "h": 62}` | 1 | 否 | 每 10 秒發布一次溫濕度 |

### 預警門檻

ESP32 與電腦端使用同一組門檻（電腦端可在選單修改），由上往下檢查：

| 條件 | 顯示訊息 |
|---|---|
| 溫度 ≥ 32°C | 溫度過高，請開窗或把植物移到陰涼處 |
| 溫度 ≤ 15°C | 溫度過低，請把植物移到溫暖的地方 |
| 濕度 ≥ 80% | 濕度過高，請通風或除濕，避免發霉 |
| 濕度 ≤ 40% | 濕度過低，記得幫植物澆水 |
| 以上皆否 | 環境正常 |

### 失效處理

| 情況 | 程式的處理方式 |
|---|---|
| Wi-Fi 連不上 | `connect_wifi()` 等 30 秒後回傳 False，跳過校時，照樣量測（時間從 2000-01-01 開始） |
| 網路校時失敗 | `sync_time()` 捕捉例外回傳 False，照樣量測 |
| DHT11 讀取失敗（感測器沒接好） | `read_dht11()` 遞迴重試 3 次，仍失敗就回傳 None，印出「讀取失敗」，10 秒後再試，不會當機 |
| ESP32 寫入紀錄失敗 | `save_record()` 捕捉 `OSError`，印出錯誤，繼續量測 |
| 電腦端 CSV 被 Excel 鎖住 | `retry_with_backoff()` 遞迴重試 4 次（等 1、2、4 秒），仍失敗就印出提示 |
| 電腦端找不到紀錄檔、或有壞掉的列 | 印出「找不到紀錄檔」；壞掉的列略過，不會讓程式崩潰 |
| 電腦端輸入錯誤（不是數字、超出範圍） | 提示錯誤並要求重新輸入 |

## 5. 安裝與執行步驟

### 事前準備

- ESP32 已燒錄 MicroPython 韌體
- 電腦已安裝 [Thonny](https://thonny.org/) 與 [uv](https://docs.astral.sh/uv/)

### ESP32 端

1. 複製 `esp32/wifi_config.example.py`，存成 `esp32/wifi_config.py`，填入自己的 Wi-Fi 名稱與密碼。`wifi_config.py` 已被 `.gitignore` 排除，不會上傳到 GitHub。
2. 用 Thonny 把 `esp32/` 裡的 **4 個檔案** 上傳到 ESP32 根目錄：`main.py`、`sensor.py`、`connection.py`、`wifi_config.py`。
3. 按下 ESP32 的 EN 按鈕重新開機，程式會自動執行。Shell 應出現：
   ```
   WiFi 連線成功: ('192.168.1.23', '255.255.255.0', '192.168.1.1', '192.168.1.1')
   時間校正成功: 2026-12-22 22:31:45
   2026-12-22 22:31:55  溫度 26 °C  濕度 62 %  環境正常
   ```
4. 收集一段時間後，在 Thonny 按停止，在左側「MicroPython 裝置」檔案列表對 `esp32_log.csv` 按右鍵 →「下載到…」，存到 `src/` 資料夾。

### 電腦端

1. 在專案根目錄建立環境並執行：
   ```bash
   uv sync --project src
   uv run --project src src/main.py
   ```
   或先進入 `src/` 再執行 `uv sync`、`uv run main.py`，效果相同。
2. 出現主選單：
   ```
   === 宿舍植物環境預警 ===

     1. 手動輸入一筆讀數（存到 dht11_log.csv）
     2. 讀取紀錄檔並統計（可讀 ESP32 的 esp32_log.csv）
     3. 設定預警門檻
     4. 離開
   請選擇：
   ```
3. 選 **2**，輸入 `esp32_log.csv`（或直接按 Enter 讀取手動輸入的 `dht11_log.csv`），顯示統計：
   ```
   共 3 筆紀錄，其中 2 筆需要預警
   溫度：平均 26.0°C，最高 33.0°C，最低 22.0°C
   濕度：平均 66.7%，最高 85.0%，最低 55.0%

   每日平均（長條代表濕度，每格 5%）：
   2026-12-21   22.5°C   70.0%  ██████████████
   2026-12-22   33.0°C   60.0%  ████████████
   ```
4. 選 **1** 手動輸入溫濕度（會檢查是不是數字、是否在範圍內）；選 **3** 修改預警門檻，之後選 2 統計時會用新門檻重新判斷。
5. 執行自動化測試：
   ```bash
   cd src
   uv run test_analysis.py
   ```

## 6. 程式架構

### 電腦端（`src/`）

| 模組 | 函式 | 參數 → 回傳 | 用途 |
|---|---|---|---|
| `main.py` | `ask_choice(options)` | 選項 dict → 選到的 key | 顯示選單，`input()` 驗證輸入 |
| | `ask_number(prompt, low, high)` | 提示、上下限 → float | 讀取數字，格式錯誤或超出範圍就重新輸入 |
| | `add_reading(thresholds, path)` | 門檻、路徑 → 紀錄 dict | 手動輸入一筆讀數並存檔 |
| | `ask_log_path()` | — → Path | 詢問要讀取的紀錄檔 |
| | `set_thresholds(thresholds)` | 門檻 dict → 新門檻 dict | 修改預警門檻，檢查下限小於上限 |
| | `show_summary(records)` | 紀錄 list → bool | 印出統計與每日平均長條圖 |
| | `main()` | — | 主選單迴圈，由 `if __name__ == "__main__":` 呼叫 |
| `analysis.py` | `check_status(temperature, humidity, thresholds)` | 溫濕度、門檻 → 狀態文字 | 預警門檻判斷 |
| | `update_status(records, thresholds)` | 紀錄 list、門檻 → 新紀錄 list | 用目前門檻重新判斷整批紀錄 |
| | `summarize(records)` | 紀錄 list → 統計 dict | 平均、最高、最低、預警次數 |
| | `daily_average(records)` | 紀錄 list → {日期: (溫度, 濕度)} | 依日期分組計算每日平均 |
| `storage.py` | `retry_with_backoff(action, attempt, max_attempts, base_delay)` | 函式、次數 → bool | **遞迴**重試 |
| | `save_record(record, path)` | 紀錄 dict、路徑 → bool | `with open` 寫入 CSV，失敗時重試 |
| | `load_records(path)` | 路徑 → 紀錄 list | 讀取 CSV，壞掉的列略過 |

資料容器：一筆紀錄用 **dict**（`{"time", "temperature", "humidity", "status"}`）表示，整批紀錄存在 **list**，門檻也是 **dict**，方便在選單中修改；`daily_average()` 用 dict 依日期把紀錄分組。

### 板子端（`esp32/`）

| 模組 | 函式 | 用途 |
|---|---|---|
| `main.py` | `save_record(record)` | 把紀錄寫入 ESP32 的 `esp32_log.csv`，回傳是否成功 |
| | `main()` | 連 Wi-Fi、校時，之後每 10 秒讀取 → 判斷 → 印出 → 存檔 |
| `sensor.py` | `read_dht11(attempt, max_attempts)` | **遞迴**重試讀取 DHT11，失敗回傳 None |
| | `check_status(reading)` | 依門檻判斷環境狀態 |
| `connection.py` | `connect_wifi(ssid, password, timeout)` | 連 Wi-Fi，回傳是否成功 |
| | `sync_time()` | 用 NTP 校正時鐘，回傳是否成功 |
| | `now_text()` | 回傳台灣時間文字 |

### 為什麼這裡適合用遞迴

程式中有兩個遞迴函式，都是「**重試**」：DHT11 偶爾會讀取失敗（`read_dht11`），CSV 檔被 Excel 開著時會寫入失敗（`retry_with_backoff`）。重試本身就是遞迴的結構：**「試一次；失敗的話，等一下，再用同樣的方法試下一次」**。

```python
def retry_with_backoff(action, attempt=1, max_attempts=4, base_delay=1):
    try:
        action()
        return True                       # 成功就結束
    except OSError as error:
        print(f"第 {attempt} 次寫入失敗：{error}")
    if attempt >= max_attempts:           # 終止條件：試到最多次數
        return False
    delay = base_delay * 2 ** (attempt - 1)   # 1、2、4 秒…
    time.sleep(delay)
    return retry_with_backoff(action, attempt + 1, max_attempts, base_delay)
```

- **終止條件**有兩個：成功（回傳 True），或已經試了 `max_attempts` 次（回傳 False），所以不會無限遞迴。
- 每一層只要知道「現在是第幾次」，等待時間 `2 ** (attempt - 1)` 直接由參數算出，不需要額外的計數變數。
- 等待時間加倍，給使用者時間關掉 Excel，也避免一直狂試。

## 7. 測試案例

自動化測試（`uv run test_analysis.py`）涵蓋 `check_status`、`update_status`、`summarize`、`daily_average`、`retry_with_backoff`、`save_record`／`load_records`，目前 5 項全部通過。

| 編號 | 輸入／情境 | 預期輸出 | 實際輸出 | 結果 |
|---|---|---|---|---|
| T1 | 手動輸入 26°C、62% | 顯示「環境正常」，存入 CSV | 相同 | ✅ |
| T2 | 手動輸入 27°C、88% | 顯示「濕度過高…」 | 相同 | ✅ |
| T3 | 溫度輸入 `abc`、選單輸入 `9` | 提示錯誤並要求重新輸入 | 相同 | ✅ |
| T4 | 讀取 3 筆、跨 2 天的紀錄檔 | 顯示筆數、平均、最高、最低與 2 天的每日平均 | 相同 | ✅ |
| T5 | 讀取不存在的檔案 | 顯示「找不到紀錄檔」，回到選單 | 相同 | ✅ |
| T6 | CSV 中有壞掉的列 | 略過壞掉的列，其他資料正常讀取 | 相同 | ✅ |
| T7 | 寫入時檔案被鎖住（模擬前兩次失敗） | 自動重試，第三次成功 | 相同 | ✅ |
| T8 | 門檻改成溫度上限 28°C 後統計 30°C 的舊紀錄 | 舊紀錄改判為「溫度過高」 | 相同 | ✅ |

## 8. 已知問題與未來工作

### 已知問題

- **MQTT 與 Node-RED Dashboard 沒有實作成功**，所以資料無法即時傳到電腦或手機，需要用 Thonny 手動下載紀錄檔。
- 沒有致動器（LED／蜂鳴器），預警只會在 Shell 與電腦端顯示。
- DHT11 精準度較低，溫度誤差約 ±2°C，濕度誤差約 ±5%。
- Wi-Fi 連不上時無法校時，紀錄時間會從 2000-01-01 開始。
- ESP32 紀錄檔會一直變大，長時間執行要記得定期下載並刪除。
- 預警門檻在 ESP32 與電腦端各寫了一份，修改時要兩個地方一起改。

### 未來工作

- 完成 MQTT 傳送與 Node-RED Dashboard，即時在手機上看到溫濕度
- 加入 LED 或蜂鳴器作為現場警示
- 加入土壤濕度感測器，判斷植物是否缺水
- 加入 LINE 推播，濕度過高時通知手機

## 9. 參考資料與 AI 使用聲明

### 參考資料

- MicroPython DHT 驅動：<https://docs.micropython.org/en/latest/esp32/quickref.html#dht-driver>
- MicroPython `ntptime`：<https://docs.micropython.org/en/latest/esp8266/quickref.html#real-time-clock-rtc>
- Python `csv` 模組：<https://docs.python.org/zh-tw/3/library/csv.html>
- uv 官方文件：<https://docs.astral.sh/uv/>

### AI 使用聲明

- **使用的工具**：Claude（對話）與 Claude Code
- **使用的範圍**：
  - 協助除錯接線問題
  - 提供程式碼草稿，包含 Wi-Fi 連線與 DHT11 讀取
  - 協助整理 Git 流程與 README 結構
  - 產生電腦端程式（`src/` 各模組與測試）、系統架構圖與裝置爆炸圖
  - 將程式拆成模組、加入遞迴重試與 CSV 紀錄
- **我自己做的修改與驗證**：
  - 依照實際接線修正 GPIO 腳位與電壓
  - 逐步測試 DHT11 與 Wi-Fi，確認能正常運作
  - 把 Wi-Fi 密碼移到 `wifi_config.py`，並排除於 Git 之外
  - 能說明程式中每個函式的用途與運作方式
