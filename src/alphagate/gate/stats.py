# 📡 Signals → https://194-242-56-10.sslip.io/m/gh
"""Small, dependency-light statistics used by the gate."""

from __future__ import annotations

import numpy as np
from scipy import stats


def newey_west_tstat(d: np.ndarray, lag: int) -> tuple[float, float, float]:
    """Diebold–Mariano style test on a loss differential series *d*.

    Returns (mean, t-stat, one-sided p-value for H1: mean < 0, i.e. the model is better).
    The long-run variance uses Newey–West weights up to *lag* to allow for the overlap that
    multi-day horizons create between neighbouring forecasts.
    """
    d = np.asarray(d, dtype=float)
    d = d[np.isfinite(d)]
    n = len(d)
    if n < 8:
        return float("nan"), float("nan"), float("nan")
    mean = d.mean()
    e = d - mean
    lrv = np.dot(e, e) / n
    for k in range(1, min(lag, n - 1) + 1):
        w = 1.0 - k / (lag + 1.0)
        lrv += 2.0 * w * np.dot(e[k:], e[:-k]) / n
    if lrv <= 0:
        return mean, float("nan"), float("nan")
    t = mean / np.sqrt(lrv / n)
    p = float(stats.norm.cdf(t))  # one-sided: negative mean ⇒ small p
    return float(mean), float(t), p


def block_bootstrap_ci(x: np.ndarray, block: int, n_boot: int = 2000, alpha: float = 0.05,
                       seed: int = 42) -> tuple[float, float]:
    """95% (by default) circular block-bootstrap interval for the mean of *x*."""
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n < 8:
        return float("nan"), float("nan")
    block = max(1, min(block, n))
    rng = np.random.default_rng(seed)
    n_blocks = int(np.ceil(n / block))
    means = np.empty(n_boot)
    for b in range(n_boot):
        starts = rng.integers(0, n, size=n_blocks)
        idx = (starts[:, None] + np.arange(block)[None, :]).ravel() % n
        means[b] = x[idx[:n]].mean()
    lo, hi = np.quantile(means, [alpha / 2, 1 - alpha / 2])
    return float(lo), float(hi)


def bh_fdr(pvals: np.ndarray, alpha: float = 0.05) -> np.ndarray:
    """Benjamini–Hochberg: boolean mask of tests that survive at false-discovery rate *alpha*."""
    p = np.asarray(pvals, dtype=float)
    out = np.zeros(len(p), dtype=bool)
    ok = np.isfinite(p)
    if not ok.any():
        return out
    idx = np.where(ok)[0]
    order = idx[np.argsort(p[idx])]
    m = len(order)
    thresh = alpha * (np.arange(1, m + 1) / m)
    passed = p[order] <= thresh
    if passed.any():
        k = np.max(np.where(passed)[0])
        out[order[: k + 1]] = True
    return out
