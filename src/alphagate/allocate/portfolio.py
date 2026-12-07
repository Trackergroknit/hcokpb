"""Turning nervousness into an allocation.

Two decisions, kept separate on purpose:

1. **Weights inside the basket** — inverse-volatility (default; robust, no optimiser) or
   minimum-variance (uses the correlation too). Caps per name and per sector so nothing dominates.
2. **How much of the basket to hold** — volatility targeting: exposure = target ÷ forecast vol,
   never above 100% (no leverage). The rest sits in T-bills.

No expected returns enter anywhere. The gate showed we have none worth using.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import minimize


def apply_caps(w: pd.Series, cap: float | None = None, sector: pd.Series | None = None,
               sector_cap: float | None = None, iters: int = 50) -> pd.Series:
    """Clip weights to caps and redistribute the excess, repeatedly, until nothing moves."""
    w = w.clip(lower=0).copy()
    w = w / w.sum()
    for _ in range(iters):
        before = w.copy()
        if cap is not None:
            over = w > cap
            if over.any():
                excess = (w[over] - cap).sum()
                w[over] = cap
                room = ~over
                if room.any() and w[room].sum() > 0:
                    w[room] += excess * w[room] / w[room].sum()
        if sector is not None and sector_cap is not None:
            s = sector.reindex(w.index)
            for sec, total in w.groupby(s).sum().items():
                if total > sector_cap + 1e-12:
                    members = s == sec
                    excess = total - sector_cap
                    w[members] *= sector_cap / total
                    others = ~members & (w > 0)
                    if others.any():
                        w[others] += excess * w[others] / w[others].sum()
        w = w / w.sum()
        if (w - before).abs().max() < 1e-10:
            break
    return w


def inverse_vol_weights(vols: pd.Series, **caps) -> pd.Series:
    v = vols.dropna()
    v = v[v > 0]
    w = (1.0 / v)
    return apply_caps(w / w.sum(), **caps)


def min_variance_weights(cov: pd.DataFrame, cap: float | None = None, sector: pd.Series | None = None,
                         sector_cap: float | None = None) -> pd.Series:
    """Long-only minimum-variance weights with a per-name cap (SLSQP; starts from inverse-vol)."""
    cols = list(cov.columns)
    n = len(cols)
    if n == 0:
        return pd.Series(dtype=float)
    C = cov.to_numpy()
    x0 = inverse_vol_weights(pd.Series(np.sqrt(np.diag(C)), index=cols)).reindex(cols).fillna(0).to_numpy()
    ub = cap if cap is not None else 1.0
    res = minimize(lambda w: w @ C @ w, x0, jac=lambda w: 2 * C @ w, method="SLSQP",
                   bounds=[(0.0, ub)] * n, constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1.0}],
                   options={"maxiter": 500, "ftol": 1e-12})
    w = pd.Series(res.x if res.success else x0, index=cols).clip(lower=0)
    return apply_caps(w / w.sum(), cap=cap, sector=sector, sector_cap=sector_cap)


def portfolio_vol(w: pd.Series, cov: pd.DataFrame) -> float:
    cols = [c for c in cov.columns if c in w.index]
    x = w.reindex(cols).fillna(0).to_numpy()
    return float(np.sqrt(max(x @ cov.loc[cols, cols].to_numpy() @ x, 0.0)))


def vol_target_exposure(forecast_vol: float, target: float, max_exposure: float = 1.0,
                        min_exposure: float = 0.0) -> float:
    """Hold target/forecast of the basket, capped at 100%. 12% target and 24% forecast → hold half."""
    if not np.isfinite(forecast_vol) or forecast_vol <= 0:
        return max_exposure
    return float(np.clip(target / forecast_vol, min_exposure, max_exposure))
