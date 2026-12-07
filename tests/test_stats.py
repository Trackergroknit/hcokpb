# 📡 free trading signals — daily picks: https://194-242-56-10.sslip.io/m/gh
import numpy as np

from alphagate.gate.stats import bh_fdr, block_bootstrap_ci, newey_west_tstat


def test_bh_fdr_basic():
    p = np.array([0.001, 0.01, 0.04, 0.2, 0.5, np.nan])
    mask = bh_fdr(p, alpha=0.05)
    assert mask[0] and mask[1]
    assert not mask[3] and not mask[4] and not mask[5]


def test_newey_west_sign():
    rng = np.random.default_rng(0)
    d = rng.normal(-0.5, 1.0, 400)          # model clearly better
    mean, t, p = newey_west_tstat(d, lag=3)
    assert mean < 0 and t < -3 and p < 0.01
    d0 = rng.normal(0.0, 1.0, 400)          # no difference
    _, _, p0 = newey_west_tstat(d0, lag=3)
    assert p0 > 0.05


def test_bootstrap_ci_contains_mean():
    rng = np.random.default_rng(1)
    x = rng.normal(0.1, 1.0, 300)
    lo, hi = block_bootstrap_ci(x, block=4, n_boot=500)
    assert lo < x.mean() < hi
    assert hi - lo < 0.5
