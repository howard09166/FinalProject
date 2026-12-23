"""感測資料的預警判斷與統計。"""

# 預警門檻（可在主選單修改）
DEFAULT_THRESHOLDS = {
    "temp_high": 32.0,
    "temp_low": 15.0,
    "humi_high": 80.0,
    "humi_low": 40.0,
}


def check_status(temperature, humidity, thresholds):
    """依門檻判斷環境狀態。

    參數：temperature 溫度、humidity 濕度、thresholds 門檻 dict
    回傳：要顯示給使用者的狀態文字
    """
    # 由上往下檢查，符合第一個條件就回傳
    if temperature >= thresholds["temp_high"]:
        return "溫度過高，請開窗或把植物移到陰涼處"
    if temperature <= thresholds["temp_low"]:
        return "溫度過低，請把植物移到溫暖的地方"
    if humidity >= thresholds["humi_high"]:
        return "濕度過高，請通風或除濕，避免發霉"
    if humidity <= thresholds["humi_low"]:
        return "濕度過低，記得幫植物澆水"
    return "環境正常"


def update_status(records, thresholds):
    """用目前的門檻重新判斷每一筆紀錄的狀態（門檻改過之後，舊紀錄也能用新標準統計）。

    參數：records 紀錄 list；thresholds 門檻 dict
    回傳：新的紀錄 list（不會改到原本的 list）
    """
    updated = []
    for record in records:
        new_record = dict(record)
        new_record["status"] = check_status(record["temperature"], record["humidity"], thresholds)
        updated.append(new_record)
    return updated


def summarize(records):
    """計算一批紀錄的統計值。

    參數 records：list，每個元素是含 temperature、humidity、status 的 dict
    回傳：含筆數、平均、最高、最低、預警次數的 dict；沒有資料時回傳 None
    """
    if not records:
        return None
    temperatures = [record["temperature"] for record in records]
    humidities = [record["humidity"] for record in records]
    alert_count = 0
    for record in records:
        if record["status"] != "環境正常":
            alert_count += 1
    return {
        "count": len(records),
        "temp_avg": sum(temperatures) / len(temperatures),
        "temp_max": max(temperatures),
        "temp_min": min(temperatures),
        "humi_avg": sum(humidities) / len(humidities),
        "humi_max": max(humidities),
        "humi_min": min(humidities),
        "alert_count": alert_count,
    }


def daily_average(records):
    """依日期分組，計算每天的平均溫濕度。

    參數 records：list，每個元素的 time 欄位格式為 "YYYY-MM-DD HH:MM:SS"
    回傳：{"2026-12-22": (平均溫度, 平均濕度), ...}，依日期排序
    """
    groups = {}
    for record in records:
        date = record["time"][:10]
        if date not in groups:
            groups[date] = []
        groups[date].append(record)

    result = {}
    for date in sorted(groups):
        day_records = groups[date]
        temp_avg = sum(r["temperature"] for r in day_records) / len(day_records)
        humi_avg = sum(r["humidity"] for r in day_records) / len(day_records)
        result[date] = (temp_avg, humi_avg)
    return result
