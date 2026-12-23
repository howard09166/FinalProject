"""宿舍植物環境預警：電腦端主程式（CLI 選單）。"""
from datetime import datetime
from pathlib import Path

from analysis import DEFAULT_THRESHOLDS, check_status, daily_average, summarize, update_status
from storage import load_records, save_record

LOG_FILE = Path(__file__).parent / "dht11_log.csv"

MENU = {
    "1": "手動輸入一筆讀數（存到 dht11_log.csv）",
    "2": "讀取紀錄檔並統計（可讀 ESP32 的 esp32_log.csv）",
    "3": "設定預警門檻",
    "4": "離開",
}


def ask_choice(options):
    """顯示選單並讀取使用者的選擇，輸入不在選項內就重新輸入。

    參數 options：{"1": "說明", ...}
    回傳：使用者選的 key（例如 "1"）
    """
    for key, text in options.items():
        print(f"  {key}. {text}")
    while True:
        choice = input("請選擇：").strip()
        if choice in options:
            return choice
        print(f"請輸入 {'、'.join(options)} 其中一個")


def ask_number(prompt, low, high):
    """讀取一個介於 low 到 high 之間的數字，格式錯誤或超出範圍就重新輸入。

    回傳：使用者輸入的數字（float）
    """
    while True:
        text = input(f"{prompt}（{low}～{high}）：").strip()
        try:
            value = float(text)
        except ValueError:
            print("請輸入數字")
            continue
        if low <= value <= high:
            return value
        print(f"請輸入 {low} 到 {high} 之間的數字")


def add_reading(thresholds, path):
    """手動輸入一筆溫濕度，判斷狀態後存檔。

    參數：thresholds 門檻 dict；path CSV 路徑
    回傳：新增的紀錄 dict
    """
    temperature = ask_number("溫度 °C", 0, 50)
    humidity = ask_number("濕度 %", 0, 100)
    record = {
        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "temperature": temperature,
        "humidity": humidity,
        "status": check_status(temperature, humidity, thresholds),
    }
    save_record(record, path)
    print(f"{record['time']}  溫度 {temperature:5.1f}°C  濕度 {humidity:5.1f}%  {record['status']}")
    return record


def ask_log_path():
    """詢問要讀取的紀錄檔，直接按 Enter 就用預設的 dht11_log.csv。

    回傳：紀錄檔的路徑（Path）
    """
    text = input(f"紀錄檔路徑（直接按 Enter 使用 {LOG_FILE.name}）：").strip().strip('"')
    if text == "":
        return LOG_FILE
    return Path(text)


def set_thresholds(thresholds):
    """讓使用者重新設定預警門檻，下限必須小於上限。

    參數 thresholds：目前的門檻 dict
    回傳：新的門檻 dict
    """
    print(f"目前門檻：溫度 {thresholds['temp_low']:.1f}～{thresholds['temp_high']:.1f}°C，"
          f"濕度 {thresholds['humi_low']:.1f}～{thresholds['humi_high']:.1f}%")
    while True:
        temp_low = ask_number("溫度下限 °C", 0, 50)
        temp_high = ask_number("溫度上限 °C", 0, 50)
        if temp_low < temp_high:
            break
        print("溫度下限必須小於上限，請重新輸入")
    while True:
        humi_low = ask_number("濕度下限 %", 0, 100)
        humi_high = ask_number("濕度上限 %", 0, 100)
        if humi_low < humi_high:
            break
        print("濕度下限必須小於上限，請重新輸入")
    print("門檻已更新")
    return {"temp_low": temp_low, "temp_high": temp_high,
            "humi_low": humi_low, "humi_high": humi_high}


def show_summary(records):
    """印出整體統計與每日平均（含簡易長條圖）。

    參數 records：紀錄 list
    回傳：有資料回傳 True，沒有資料回傳 False
    """
    stats = summarize(records)
    if stats is None:
        print("目前沒有紀錄")
        return False

    print(f"\n共 {stats['count']} 筆紀錄，其中 {stats['alert_count']} 筆需要預警")
    print(f"溫度：平均 {stats['temp_avg']:.1f}°C，最高 {stats['temp_max']:.1f}°C，"
          f"最低 {stats['temp_min']:.1f}°C")
    print(f"濕度：平均 {stats['humi_avg']:.1f}%，最高 {stats['humi_max']:.1f}%，"
          f"最低 {stats['humi_min']:.1f}%")

    print("\n每日平均（長條代表濕度，每格 5%）：")
    for date, (temp_avg, humi_avg) in daily_average(records).items():
        bar = "█" * round(humi_avg / 5)
        print(f"{date}  {temp_avg:5.1f}°C  {humi_avg:5.1f}%  {bar}")
    return True


def main():
    """主選單迴圈。"""
    thresholds = dict(DEFAULT_THRESHOLDS)
    print("=== 宿舍植物環境預警 ===")
    while True:
        print()
        choice = ask_choice(MENU)
        if choice == "1":
            add_reading(thresholds, LOG_FILE)
        elif choice == "2":
            records = load_records(ask_log_path())
            show_summary(update_status(records, thresholds))
        elif choice == "3":
            thresholds = set_thresholds(thresholds)
        else:
            print("再見！")
            break


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\n再見！")
