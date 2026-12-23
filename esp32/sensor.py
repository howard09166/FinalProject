import time
import dht
from machine import Pin

# 預警門檻：超出這個範圍代表環境不適合植物
TEMP_HIGH = 32
TEMP_LOW = 15
HUMI_HIGH = 80
HUMI_LOW = 40

dht_sensor = dht.DHT11(Pin(4))


def read_dht11(attempt=1, max_attempts=3):
    """讀取 DHT11，失敗時以遞迴方式重試（DHT11 偶爾會讀取失敗）。

    參數：attempt 是目前第幾次嘗試；max_attempts 是最多嘗試幾次
    回傳：成功時回傳 {"temperature": 溫度, "humidity": 濕度}，全部失敗回傳 None
    """
    try:
        dht_sensor.measure()
        return {"temperature": dht_sensor.temperature(), "humidity": dht_sensor.humidity()}
    except OSError:
        print("DHT11 第", attempt, "次讀取失敗")

    # 終止條件：已經試到最多次數，就不再遞迴
    if attempt >= max_attempts:
        return None
    time.sleep(2)  # DHT11 兩次讀取至少要間隔 1 秒
    return read_dht11(attempt + 1, max_attempts)


def check_status(reading):
    """依門檻判斷環境狀態。

    參數 reading：{"temperature": 溫度, "humidity": 濕度}
    回傳：狀態文字
    """
    temperature = reading["temperature"]
    humidity = reading["humidity"]
    if temperature >= TEMP_HIGH:
        return "溫度過高，請開窗或把植物移到陰涼處"
    if temperature <= TEMP_LOW:
        return "溫度過低，請把植物移到溫暖的地方"
    if humidity >= HUMI_HIGH:
        return "濕度過高，請通風或除濕，避免發霉"
    if humidity <= HUMI_LOW:
        return "濕度過低，記得幫植物澆水"
    return "環境正常"
