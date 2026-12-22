import csv
import json
from datetime import datetime
from pathlib import Path

import paho.mqtt.client as mqtt

from mqtt_config import MQTT_BROKER, MQTT_USER, MQTT_PW

TOPIC = "D1546572/aita/esp32/dht11"
LOG_FILE = Path(__file__).parent / "dht11_log.csv"


def check(t, h):
    if t >= 32:
        return "溫度過高，請開窗或把植物移到陰涼處"
    if t <= 15:
        return "溫度過低，請把植物移到溫暖的地方"
    if h >= 80:
        return "濕度過高，請通風或除濕，避免發霉"
    if h <= 40:
        return "濕度過低，記得幫植物澆水"
    return "環境正常"


def save(now, t, h, status):
    new_file = not LOG_FILE.exists()
    with open(LOG_FILE, "a", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        if new_file:
            writer.writerow(["時間", "溫度", "濕度", "狀態"])
        writer.writerow([now, t, h, status])


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        print("MQTT 連線成功，開始訂閱", TOPIC)
        client.subscribe(TOPIC, qos=1)
    else:
        print("MQTT 連線失敗:", reason_code)


def on_message(client, userdata, msg):
    try:
        data = json.loads(msg.payload)
        t = data["t"]
        h = data["h"]
    except (ValueError, KeyError):
        print("收到格式錯誤的資料:", msg.payload)
        return

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    status = check(t, h)
    print(f"{now}  溫度 {t}°C  濕度 {h}%  {status}")
    save(now, t, h, status)


client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.username_pw_set(MQTT_USER, MQTT_PW)
client.tls_set()
client.on_connect = on_connect
client.on_message = on_message

client.connect(MQTT_BROKER, 8883)
client.loop_forever()
