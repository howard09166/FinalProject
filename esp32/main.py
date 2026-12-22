import network
import time
import dht
from machine import Pin
from wifi_config import WIFI_SSID, WIFI_PW

sensor = dht.DHT11(Pin(4))
station = network.WLAN(network.STA_IF)

def connect_wifi(ssid, pw):
    """連上 Wi-Fi，成功回傳 True，失敗回傳 False。"""
    station.active(True)
    station.connect(ssid, pw)
    for _ in range(30):
        if station.isconnected():
            print("WiFi 連線成功:", station.ifconfig())
            return True
        print(".", end="")
        time.sleep(1)
    print("\nWiFi 連線失敗:", ssid)
    return False

def main():
    """主程式：連上 Wi-Fi，每 10 秒讀取 DHT11 並印出溫濕度。"""
    if not connect_wifi(WIFI_SSID, WIFI_PW):
        print("請檢查 wifi_config.py 中的 Wi-Fi 設定")
        return

    while True:
        try:
            sensor.measure()
            temp = sensor.temperature()
            humi = sensor.humidity()
            print("溫度: {} °C, 濕度: {} %".format(temp, humi))
        except Exception as e:
            print("發生錯誤:", e)
        time.sleep(10)

main()
