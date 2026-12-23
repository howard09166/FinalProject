"""把感測紀錄存成 CSV，以及從 CSV 讀回來。"""
import csv
import time

FIELDS = ["time", "temperature", "humidity", "status"]


def retry_with_backoff(action, attempt=1, max_attempts=4, base_delay=1):
    """以遞迴方式重試 action，每次失敗後等待的時間加倍（1、2、4 秒…）。

    用在寫入 CSV：檔案被 Excel 開著時會被鎖住，等一下再試通常就能寫入。

    參數：
        action：要執行的函式（沒有參數），失敗時會丟出 OSError
        attempt：目前是第幾次嘗試；max_attempts：最多嘗試幾次
        base_delay：第一次失敗後等待的秒數
    回傳：成功回傳 True，嘗試 max_attempts 次都失敗回傳 False
    """
    try:
        action()
        return True
    except OSError as error:
        print(f"第 {attempt} 次寫入失敗：{error}")

    # 終止條件：已經試到最多次數，就不再遞迴
    if attempt >= max_attempts:
        return False
    delay = base_delay * 2 ** (attempt - 1)
    print(f"{delay} 秒後重試…（如果 Excel 開著這個檔案，請先關閉）")
    time.sleep(delay)
    return retry_with_backoff(action, attempt + 1, max_attempts, base_delay)


def save_record(record, path, base_delay=1):
    """把一筆紀錄加到 CSV 檔尾；檔案不存在時先寫入標題列。寫入失敗會自動重試。

    參數 record：含 time、temperature、humidity、status 的 dict；path：CSV 路徑
    回傳：寫入成功回傳 True，重試後仍失敗回傳 False
    """
    def write():
        new_file = not path.exists()
        with open(path, "a", newline="", encoding="utf-8-sig") as file:
            writer = csv.DictWriter(file, fieldnames=FIELDS)
            if new_file:
                writer.writeheader()
            writer.writerow(record)

    if retry_with_backoff(write, base_delay=base_delay):
        return True
    print("寫入 CSV 失敗，這筆資料沒有存到")
    return False


def load_records(path):
    """讀取 CSV 中的所有紀錄。

    參數 path：CSV 路徑
    回傳：list，每個元素是一筆紀錄 dict；檔案不存在時回傳空 list，格式錯誤的列會略過
    """
    records = []
    try:
        with open(path, newline="", encoding="utf-8-sig") as file:
            for row in csv.DictReader(file):
                try:
                    records.append({
                        "time": row["time"],
                        "temperature": float(row["temperature"]),
                        "humidity": float(row["humidity"]),
                        "status": row["status"],
                    })
                except (KeyError, ValueError, TypeError):
                    continue
    except FileNotFoundError:
        print(f"找不到紀錄檔 {path}")
    except OSError as error:
        print(f"讀取 CSV 失敗：{error}")
    return records
