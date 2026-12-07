# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
from pathlib import Path

import pandas as pd

from alphagate.data.universe import members_on, price_file, to_provider_symbol


def test_provider_symbols():
    assert to_provider_symbol("BRK.B") == "BRK-B"
    assert to_provider_symbol("AAPL") == "AAPL"
    assert to_provider_symbol("RELIANCE", "india") == "RELIANCE.NS"
    assert to_provider_symbol("NIFTYBEES.NS", "india") == "NIFTYBEES.NS"
    assert to_provider_symbol("^NSEI", "india") == "^NSEI"


def test_price_file_is_filesystem_safe():
    p = price_file(Path("/tmp/x"), "^NSEI")
    assert p.name == "IDX_NSEI.parquet"
    assert price_file(Path("/tmp/x"), "AAPL").name == "AAPL.parquet"


def test_members_on_uses_last_known_list():
    pit = pd.DataFrame({"date": pd.to_datetime(["2020-01-01", "2021-01-01"]),
                        "members": [frozenset({"A", "B"}), frozenset({"A", "C"})]})
    assert members_on(pit, "2020-06-01") == {"A", "B"}
    assert members_on(pit, "2021-06-01") == {"A", "C"}
    assert members_on(pit, "2019-01-01") == frozenset()
