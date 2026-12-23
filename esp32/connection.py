import network
import time
import ntptime

wifi = network.WLAN(network.STA_IF)
TIMEZONE_OFFSET = 8 * 3600  # 台灣時間 = UTC + 8 小時


def connect_wifi(ssid, password, timeout=30):
    """連上 Wi-Fi。

    參數：ssid、password 是 Wi-Fi 名稱與密碼，timeout 是最多等待的秒數。
    回傳：連線成功回傳 True，超過時間回傳 False。
    """
    wifi.active(True)
    wifi.connect(ssid, password)
    for second in range(timeout):
        if wifi.isconnected():
            print("WiFi 連線成功:", wifi.ifconfig())
            return True
        time.sleep(1)
    print("WiFi 連線失敗，請檢查 wifi_config.py")
    return False


def sync_time():
    """透過網路校正 ESP32 的時鐘（NTP），讓紀錄有正確的時間。

    回傳：校正成功回傳 True，失敗回傳 False（時間會從 2000-01-01 開始算）。
    """
    try:
        ntptime.settime()
        print("時間校正成功:", now_text())
        return True
    except OSError as error:
        print("時間校正失敗:", error)
        return False


def now_text():
    """回傳台灣時間的文字，格式為 YYYY-MM-DD HH:MM:SS。"""
    t = time.localtime(time.time() + TIMEZONE_OFFSET)
    return "{:04d}-{:02d}-{:02d} {:02d}:{:02d}:{:02d}".format(t[0], t[1], t[2], t[3], t[4], t[5])
