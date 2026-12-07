# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
import numpy as np
import pandas as pd

from alphagate.allocate.portfolio import apply_caps, inverse_vol_weights, min_variance_weights, portfolio_vol, vol_target_exposure
from alphagate.allocate.risk import blend_vol, covariance_from, ewma_vol, ledoit_wolf_corr


def test_caps_respected_and_normalised():
    w = pd.Series({"A": 0.6, "B": 0.3, "C": 0.1})
    out = apply_caps(w, cap=0.4)
    assert abs(out.sum() - 1) < 1e-9 and out.max() <= 0.4 + 1e-9
    sector = pd.Series({"A": "tech", "B": "tech", "C": "energy"})
    out2 = apply_caps(w, cap=None, sector=sector, sector_cap=0.5)
    assert out2[["A", "B"]].sum() <= 0.5 + 1e-9


def test_inverse_vol_orders_by_risk():
    w = inverse_vol_weights(pd.Series({"calm": 0.10, "wild": 0.40}))
    assert w["calm"] > w["wild"] and abs(w.sum() - 1) < 1e-9
    assert abs(w["calm"] / w["wild"] - 4.0) < 1e-6


def test_min_variance_prefers_low_vol_uncorrelated():
    cov = pd.DataFrame([[0.04, 0.0], [0.0, 0.16]], index=["a", "b"], columns=["a", "b"])
    w = min_variance_weights(cov)
    assert w["a"] > 0.7 and abs(w.sum() - 1) < 1e-6
    assert abs(portfolio_vol(w, cov) - np.sqrt(w @ cov.to_numpy() @ w)) < 1e-9


def test_vol_target_exposure():
    assert vol_target_exposure(0.24, 0.12) == 0.5
    assert vol_target_exposure(0.06, 0.12) == 1.0          # never levered
    assert vol_target_exposure(float("nan"), 0.12) == 1.0


def test_ewma_recovers_constant_vol():
    rng = np.random.default_rng(0)
    r = pd.DataFrame({"x": rng.normal(0, 0.01, 3000)}, index=pd.bdate_range("2010-01-01", periods=3000))
    # a single EWMA reading has ~25% sampling noise (33-day effective window); its average is tight
    v = ewma_vol(r).iloc[500:, 0].mean()
    assert abs(v - 0.01 * np.sqrt(252)) / (0.01 * np.sqrt(252)) < 0.05


def test_ledoit_wolf_corr_shape():
    rng = np.random.default_rng(1)
    r = pd.DataFrame(rng.normal(0, 0.01, (300, 5)), columns=list("abcde"))
    c = ledoit_wolf_corr(r)
    assert np.allclose(np.diag(c), 1.0) and np.allclose(c, c.T)
    cov = covariance_from(pd.Series(0.2, index=list("abcde")), c)
    assert abs(cov.loc["a", "a"] - 0.04) < 1e-9


def test_blend_is_geometric_mean():
    a = pd.DataFrame({"x": [0.1]}); b = pd.DataFrame({"x": [0.4]})
    assert abs(blend_vol(a, b).iloc[0, 0] - 0.2) < 1e-9
