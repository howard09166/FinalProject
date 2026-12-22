import network
import time
import json
import ssl
import dht
from machine import Pin
from umqtt.simple import MQTTClient
from wifi_config import WIFI_SSID, WIFI_PW, MQTT_BROKER, MQTT_USER, MQTT_PW

TOPIC = b"D1546572/aita/esp32/dht11"
CLIENT_ID = "D1546572-esp32"

sensor = dht.DHT11(Pin(4))
wifi = network.WLAN(network.STA_IF)


def connect_wifi():
    wifi.active(True)
    wifi.connect(WIFI_SSID, WIFI_PW)
    for i in range(30):
        if wifi.isconnected():
            print("WiFi 連線成功:", wifi.ifconfig())
            return True
        time.sleep(1)
    print("WiFi 連線失敗，請檢查 wifi_config.py")
    return False


def connect_mqtt():
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.verify_mode = ssl.CERT_NONE
    client = MQTTClient(CLIENT_ID, MQTT_BROKER, port=8883,
                        user=MQTT_USER, password=MQTT_PW, ssl=context)
    try:
        client.connect()
        print("MQTT 連線成功")
        return client
    except Exception as e:
        print("MQTT 連線失敗:", e)
        return None


def main():
    if not connect_wifi():
        return
    client = connect_mqtt()
    if client is None:
        return

    while True:
        try:
            sensor.measure()
            data = {"t": sensor.temperature(), "h": sensor.humidity()}
            payload = json.dumps(data)
            client.publish(TOPIC, payload, qos=1)
            print("publish:", payload)
        except Exception as e:
            print("發生錯誤:", e)
        time.sleep(10)


main()
