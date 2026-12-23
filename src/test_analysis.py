"""關鍵函式的自動化測試：uv run test_analysis.py"""
import tempfile
from pathlib import Path

from analysis import DEFAULT_THRESHOLDS, check_status, daily_average, summarize, update_status
from storage import load_records, retry_with_backoff, save_record


def test_check_status():
    """每一種門檻都要回傳對應的訊息，邊界值也算超標。"""
    def status(temperature, humidity):
        return check_status(temperature, humidity, DEFAULT_THRESHOLDS)

    assert status(26, 62) == "環境正常"
    assert status(32, 62).startswith("溫度過高")
    assert status(15, 62).startswith("溫度過低")
    assert status(26, 80).startswith("濕度過高")
    assert status(26, 40).startswith("濕度過低")


def test_update_status():
    """門檻改變後，舊紀錄要用新門檻重新判斷，且不能改到原本的 list。"""
    records = [{"time": "2026-12-22 10:00:00", "temperature": 30.0, "humidity": 60.0, "status": "環境正常"}]
    strict = dict(DEFAULT_THRESHOLDS, temp_high=28.0)
    assert update_status(records, strict)[0]["status"].startswith("溫度過高")
    assert records[0]["status"] == "環境正常"


def test_summarize_and_daily_average():
    """統計值與每日平均要算對。"""
    records = [
        {"time": "2026-12-21 10:00:00", "temperature": 20.0, "humidity": 50.0, "status": "環境正常"},
        {"time": "2026-12-21 11:00:00", "temperature": 24.0, "humidity": 90.0, "status": "濕度過高"},
        {"time": "2026-12-22 10:00:00", "temperature": 30.0, "humidity": 60.0, "status": "環境正常"},
    ]
    stats = summarize(records)
    assert stats["count"] == 3
    assert stats["temp_max"] == 30.0 and stats["temp_min"] == 20.0
    assert abs(stats["humi_avg"] - 200 / 3) < 1e-9
    assert stats["alert_count"] == 1
    assert summarize([]) is None
    assert daily_average(records) == {"2026-12-21": (22.0, 70.0), "2026-12-22": (30.0, 60.0)}


def test_retry_with_backoff():
    """前兩次失敗、第三次成功要回傳 True；一直失敗要在第 max_attempts 次停止。"""
    calls = []

    def fail_twice():
        calls.append(1)
        if len(calls) < 3:
            raise PermissionError("模擬檔案被 Excel 鎖住")

    assert retry_with_backoff(fail_twice, base_delay=0) is True
    assert len(calls) == 3

    calls.clear()

    def always_fail():
        calls.append(1)
        raise PermissionError("模擬檔案被 Excel 鎖住")

    assert retry_with_backoff(always_fail, max_attempts=4, base_delay=0) is False
    assert len(calls) == 4


def test_storage_round_trip():
    """存進 CSV 的資料要能原樣讀回來，壞掉的列要略過。"""
    with tempfile.TemporaryDirectory() as folder:
        path = Path(folder) / "log.csv"
        record = {"time": "2026-12-22 10:00:00", "temperature": 26.0, "humidity": 62.0, "status": "環境正常"}
        assert save_record(record, path) is True
        with open(path, "a", encoding="utf-8") as file:
            file.write("壞掉的列,abc,,\n")
        assert load_records(path) == [record]
        assert load_records(Path(folder) / "missing.csv") == []


if __name__ == "__main__":
    tests = [test_check_status, test_update_status, test_summarize_and_daily_average,
             test_retry_with_backoff, test_storage_round_trip]
    for test in tests:
        test()
        print(f"✅ {test.__name__}")
    print(f"全部 {len(tests)} 項測試通過")
