# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
import pandas as pd

from alphagate.forecast.cache import trading_origins


def test_origins_snap_to_last_trading_day_on_or_before_mark():
    # A calendar with a holiday on Friday 2024-03-29 (Good Friday) — the market was closed.
    cal = pd.bdate_range("2024-03-01", "2024-04-12")
    cal = cal[cal != pd.Timestamp("2024-03-29")]
    origins = trading_origins(cal, "W-FRI", "2024-03-01", cal[-1])
    assert pd.Timestamp("2024-03-29") not in origins
    assert pd.Timestamp("2024-03-28") in origins          # snapped back to Thursday
    assert pd.Timestamp("2024-03-22") in origins          # a normal Friday
    assert origins.is_monotonic_increasing and origins.is_unique
    assert all(o in cal for o in origins)


def test_month_start_origins_use_first_trading_day():
    cal = pd.bdate_range("2024-01-01", "2024-03-31")
    origins = trading_origins(cal, "MS", "2024-01-01", cal[-1])
    # 2024-01-01 is a Monday; MS mark = Jan 1 which is a bdate in this calendar (no holidays modelled)
    assert origins[0] == pd.Timestamp("2024-01-01")
    assert pd.Timestamp("2024-02-01") in origins and pd.Timestamp("2024-03-01") in origins
