# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
import numpy as np
import pandas as pd

from alphagate.gate.metrics import score_rows


def _fake_dataset(tmp_path, n=400, seed=0):
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2020-01-01", periods=n)
    (tmp_path / "prices").mkdir()
    logp = np.cumsum(rng.normal(0, 0.01, n)) + 4.0
    df = pd.DataFrame({"adj_close": np.exp(logp)}, index=dates)
    df.index.name = "date"
    df.to_parquet(tmp_path / "prices" / "TEST.parquet")
    return dates, logp


def _cache(dates, logp, mu_fn, H=21):
    rows = []
    for pos in range(100, len(dates) - H, 10):
        mu = mu_fn(pos)
        last = logp[pos]
        q50 = np.full(H, last + mu, dtype=np.float64)   # exact, so "no change" is exactly 0
        rows.append({"symbol": "TEST", "origin": dates[pos], "asof": dates[pos], "pos": pos,
                     "last_logp": last, "has_future": True, "point": q50, "q50": q50,
                     "q10": q50 - 0.05, "q90": q50 + 0.05})
    return pd.DataFrame(rows)


def test_perfect_forecast_has_zero_error(tmp_path):
    dates, logp = _fake_dataset(tmp_path)
    H = 21
    cache = _cache(dates, logp, lambda pos: logp[pos + H] - logp[pos], H)
    sc = score_rows(cache, tmp_path, H)
    assert np.allclose(sc["e_model"], 0, atol=1e-5)
    assert sc["hit"].all()
    assert sc["covered"].all()


def test_persistence_forecast_matches_baseline(tmp_path):
    dates, logp = _fake_dataset(tmp_path)
    cache = _cache(dates, logp, lambda pos: 0.0)
    sc = score_rows(cache, tmp_path, 21)
    # quantile paths are stored as float32, so "no change" carries ~1e-6 of rounding
    assert np.allclose(sc["ae_model"], sc["ae_persist"], atol=1e-5)
    assert not sc["up_model"].any()   # "no change" never says up
