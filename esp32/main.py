import time
from wifi_config import WIFI_SSID, WIFI_PW
from sensor import read_dht11, check_status
from connection import connect_wifi, sync_time, now_text

LOG_FILE = "esp32_log.csv"
READ_INTERVAL = 10  # 每 10 秒讀取一次


def save_record(record):
    """把一筆紀錄加到 ESP32 快閃記憶體的 CSV 檔。

    參數 record：含 time、temperature、humidity、status 的 dict
    回傳：寫入成功回傳 True，失敗回傳 False
    """
    try:
        try:
            open(LOG_FILE).close()
        except OSError:
            # 檔案還不存在，先寫入標題列
            with open(LOG_FILE, "w") as file:
                file.write("time,temperature,humidity,status\n")
        with open(LOG_FILE, "a") as file:
            file.write("{},{},{},{}\n".format(record["time"], record["temperature"],
                                             record["humidity"], record["status"]))
        return True
    except OSError as error:
        print("寫入紀錄失敗:", error)
        return False


def main():
    # 有網路時校正時間；沒有網路也照樣量測，只是時間不準
    if connect_wifi(WIFI_SSID, WIFI_PW):
        sync_time()

    while True:
        reading = read_dht11()
        if reading is None:
            print("DHT11 讀取失敗，請檢查接線")
        else:
            record = {
                "time": now_text(),
                "temperature": reading["temperature"],
                "humidity": reading["humidity"],
                "status": check_status(reading),
            }
            print("{}  溫度 {} °C  濕度 {} %  {}".format(
                record["time"], record["temperature"], record["humidity"], record["status"]))
            save_record(record)
        time.sleep(READ_INTERVAL)


main()
