# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
from alphagate.data.covariates import _parse_french

SAMPLE = """This file was created by using the 202607 CRSP database.
The Tbill return is the simple daily rate.

,Mkt-RF,SMB,HML,RF
19260701,    0.09,   -0.23,   -0.28,    0.01
19260702,    0.45,   -0.34,   -0.03,    0.01
20260731,    0.68,   -0.49,   -0.59,    0.02

Copyright 2026 Eugene F. Fama and Kenneth R. French
"""


def test_parse_french():
    df = _parse_french(SAMPLE)
    assert list(df.columns) == ["mkt_rf", "smb", "hml", "rf"]
    assert len(df) == 3
    assert abs(df.iloc[0]["mkt_rf"] - 0.0009) < 1e-9      # percent → decimal
    assert str(df.index[-1].date()) == "2026-07-31"
