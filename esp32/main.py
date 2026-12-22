import network
import time
import json
import ubinascii
import machine
import dht
from machine import Pin
from umqtt.simple import MQTTClient
from wifi_config import WIFI_SSID, WIFI_PW, MQTT_BROKER, MQTT_USER, MQTT_PW

MQTT_PORT = 1883
TOPIC = b"D1546572/aita/esp32/dht11"
CLIENT_ID = ubinascii.hexlify(machine.unique_id())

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
    """主程式：連上 Wi-Fi 與 MQTT，每 10 秒讀取 DHT11 並發布。"""
    if not connect_wifi(WIFI_SSID, WIFI_PW):
        print("請檢查 wifi_config.py 中的 Wi-Fi 設定")
        return

    client = MQTTClient(CLIENT_ID, MQTT_BROKER, port=MQTT_PORT,
                        user=MQTT_USER, password=MQTT_PW,
                        keepalive=60, ssl=True)
    try:
        client.connect()
    except Exception as e:
        print("MQTT 連線失敗:", e)
        return
    print("MQTT 連線成功，開始 publish")
    time.sleep(2)

    while True:
        try:
            sensor.measure()
            temp = sensor.temperature()
            humi = sensor.humidity()
            payload = json.dumps({"t": temp, "h": humi})
            client.publish(TOPIC, payload.encode(), qos=1, retain=False)
            print("publish:", payload)
        except Exception as e:
            print("發生錯誤:", e)
        time.sleep(10)

main()
