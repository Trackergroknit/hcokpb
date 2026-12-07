# free signals: https://194-242-56-10.sslip.io/m/gh
"""Nervousness meters — forecasts of *how wobbly* the next month will be, never which way.

Every meter returns annualised volatility (0.16 = 16%/year) per asset, per date, using only
data available on that date. Four are compared head-to-head in the backtest:

    ewma      recent realised volatility, exponentially weighted (RiskMetrics λ = 0.94)
    vix       the same, scaled by where the VIX sits versus its trailing-year median
    timesfm   the width of TimesFM's q10–q90 band, rescaled so its coverage is honest
    blend     the geometric mean of the three

A meter is only as good as its calibration, so `forward_realised_vol` gives the answer key.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

ANN = 252
Z80 = 1.2815515655446004  # 90th percentile of a standard normal: q90 − q10 = 2·Z80·σ


def daily_log_returns(prices: pd.DataFrame) -> pd.DataFrame:
    return np.log(prices).diff()


def ewma_vol(ret: pd.DataFrame, lam: float = 0.94, min_periods: int = 60) -> pd.DataFrame:
    """Annualised EWMA volatility using returns up to and including each date."""
    var = ret.pow(2).ewm(alpha=1 - lam, min_periods=min_periods, adjust=False).mean()
    return np.sqrt(var * ANN)


def realised_vol(ret: pd.DataFrame, window: int = 21) -> pd.DataFrame:
    return ret.rolling(window, min_periods=max(5, window // 2)).std() * np.sqrt(ANN)


def forward_realised_vol(ret: pd.DataFrame, window: int = 21) -> pd.DataFrame:
    """What actually happened over the *next* `window` days — the answer key for calibration."""
    return realised_vol(ret, window).shift(-window)


def vix_scaled_vol(base: pd.DataFrame, vix_close: pd.Series, lookback: int = 252,
                   lo: float = 0.5, hi: float = 2.5) -> pd.DataFrame:
    """Scale each asset's volatility by the VIX relative to its trailing-year median.

    The VIX is the market's own forward-looking nervousness; dividing by its recent median turns
    it into 'is the market more or less nervous than usual', which transfers to single names.
    """
    ratio = (vix_close / vix_close.rolling(lookback, min_periods=60).median()).clip(lo, hi)
    ratio = ratio.reindex(base.index).ffill().fillna(1.0)
    return base.mul(ratio, axis=0)


def timesfm_band_vol(cache: pd.DataFrame, dates: pd.DatetimeIndex, symbols: list[str], horizon: int,
                     max_staleness_days: int = 10) -> pd.DataFrame:
    """Annualised vol implied by TimesFM's q10–q90 band at the horizon, per rebalance date.

    For each date we take the latest forecast origin on or before it (weekly origins in the full
    run, so at most a few days stale). σ_h ≈ band / (2·Z80); annualised by √(252/h).
    """
    out = pd.DataFrame(np.nan, index=dates, columns=symbols)
    c = cache.copy()
    c["origin"] = pd.to_datetime(c["origin"])
    H = horizon
    band_h = np.stack(c["q90"].to_numpy())[:, H - 1] - np.stack(c["q10"].to_numpy())[:, H - 1]
    c["band"] = band_h
    for sym, g in c.groupby("symbol"):
        if sym not in out.columns:
            continue
        g = g.sort_values("origin")
        origins = g["origin"].to_numpy()
        bands = g["band"].to_numpy()
        pos = np.searchsorted(origins, dates.to_numpy(), side="right") - 1
        ok = pos >= 0
        stale = np.full(len(dates), np.inf)
        stale[ok] = (dates.to_numpy()[ok] - origins[pos[ok]]).astype("timedelta64[D]").astype(float)
        ok &= stale <= max_staleness_days
        vals = np.full(len(dates), np.nan)
        vals[ok] = bands[pos[ok]] / (2 * Z80) * np.sqrt(ANN / H)
        out[sym] = vals
    return out


def calibrate_band(band_vol: pd.DataFrame, ret: pd.DataFrame, horizon: int, min_obs: int = 60,
                   target: float = 0.80) -> tuple[pd.DataFrame, pd.Series]:
    """Rescale the TimesFM band so that, historically, `target` of outcomes fell inside it.

    Uses only outcomes already known at each date (origin + horizon ≤ date). Returns the
    calibrated vol and the multiplier series k(t). k > 1 means the raw band was too narrow.
    """
    H = horizon
    sigma_h = band_vol / np.sqrt(ANN / H)                    # back to h-day σ
    # realised h-day log return starting at each rebalance date, aligned to that date
    cum = ret.fillna(0.0).cumsum()
    fwd = pd.DataFrame(np.nan, index=band_vol.index, columns=band_vol.columns)
    idx = ret.index
    for d in band_vol.index:
        i = idx.searchsorted(d, side="right") - 1
        if i < 0 or i + H >= len(idx):
            continue
        r = (cum.iloc[i + H] - cum.iloc[i]).reindex(band_vol.columns)
        fwd.loc[d] = r.to_numpy()
    z = (fwd.abs() / sigma_h)                                # |r| in units of raw σ
    # k(t) from observations whose outcome date (t + H) is on or before t: shift by one rebalance
    known_z = z.copy()
    known_z.index = band_vol.index
    ks = []
    flat_hist: list[float] = []
    rows = list(band_vol.index)
    resolved_at = {}  # rebalance date -> date its outcome became known
    for d in rows:
        i = idx.searchsorted(d, side="right") - 1
        resolved_at[d] = idx[min(i + H, len(idx) - 1)] if i >= 0 else pd.NaT
    for d in rows:
        pool = [known_z.loc[dd].dropna().to_numpy() for dd in rows if pd.notna(resolved_at[dd]) and resolved_at[dd] <= d]
        vals = np.concatenate(pool) if pool else np.array([])
        if len(vals) >= min_obs:
            ks.append(np.quantile(vals, target) / Z80)
        else:
            ks.append(np.nan)
    k = pd.Series(ks, index=band_vol.index).ffill()
    calibrated = band_vol.mul(k.fillna(1.0), axis=0)
    return calibrated, k


def blend_vol(*meters: pd.DataFrame) -> pd.DataFrame:
    """Geometric mean of the meters, ignoring any that are missing for a given cell."""
    logs = [np.log(m) for m in meters]
    stack = pd.concat(logs, keys=range(len(logs)))
    return np.exp(stack.groupby(level=1).mean())


def ledoit_wolf_corr(ret_window: pd.DataFrame) -> pd.DataFrame:
    """Correlation from a Ledoit–Wolf (2004) covariance shrunk toward a scaled identity.

    Shrinkage stops a 252-day sample from pretending 100 stocks have 100 independent risks.
    """
    x = ret_window.dropna(how="any")
    n, p = x.shape
    if n < 30 or p == 0:
        return pd.DataFrame(np.eye(p), index=ret_window.columns, columns=ret_window.columns)
    X = x.to_numpy() - x.to_numpy().mean(axis=0)
    S = X.T @ X / n
    mu = np.trace(S) / p
    d2 = np.sum((S - mu * np.eye(p)) ** 2) / p
    b2bar = sum(np.sum((np.outer(xi, xi) - S) ** 2) for xi in X) / (n * n) / p
    b2 = min(b2bar, d2)
    a2 = d2 - b2
    shrunk = (b2 / d2) * mu * np.eye(p) + (a2 / d2) * S if d2 > 0 else S
    sd = np.sqrt(np.diag(shrunk))
    corr = shrunk / np.outer(sd, sd)
    np.fill_diagonal(corr, 1.0)
    return pd.DataFrame(corr, index=x.columns, columns=x.columns)


def covariance_from(vols: pd.Series, corr: pd.DataFrame) -> pd.DataFrame:
    """Σ = D ρ D — correlation from history, volatility from the chosen meter."""
    cols = [c for c in corr.columns if c in vols.index and np.isfinite(vols[c])]
    D = np.diag(vols[cols].to_numpy())
    return pd.DataFrame(D @ corr.loc[cols, cols].to_numpy() @ D, index=cols, columns=cols)
