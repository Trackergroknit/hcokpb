# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""Walk-forward backtest of nervousness-driven allocation.

Every decision on a rebalance date uses only data up to that date. Between rebalances the
portfolio drifts (buy and hold); at each rebalance we trade back to target and pay costs on
every traded dollar. Cash earns the market's daily short rate.

Eligibility is point-in-time: a stock can only be held on a date when it was in the index
(S&P 500 membership file for the US; date-added for India), so today's survivors are not
traded before they earned their place.

Variants compared on identical dates:

    ew           equal-weight basket, fully invested                 (benchmark)
    bench        the market benchmark ETF, buy-and-hold              (benchmark)
    invvol       inverse-volatility weights, fully invested          (weights only)
    vt_ewma      inverse-vol weights + volatility targeting, EWMA meter
    vt_vix       … VIX-scaled meter
    vt_timesfm   … calibrated TimesFM band meter
    vt_blend     … blend of the three                                (headline)
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from ..data.universe import members_on
from .portfolio import apply_caps, inverse_vol_weights, min_variance_weights, portfolio_vol, vol_target_exposure
from .risk import (ANN, Z80, blend_vol, calibrate_band, covariance_from, daily_log_returns, ewma_vol,
                   forward_realised_vol, ledoit_wolf_corr, timesfm_band_vol, vix_scaled_vol)

METER_LABELS = {
    "ewma": "Recent volatility (EWMA)",
    "vix": "VIX-scaled volatility",
    "timesfm": "TimesFM band (calibrated)",
    "blend": "Blend of the three",
}
VARIANT_LABELS = {
    "ew": "Equal-weight basket",
    "bench": "Benchmark buy & hold",
    "invvol": "Inverse-vol weights, 100% invested",
    "vt_ewma": "Vol-targeted · EWMA",
    "vt_vix": "Vol-targeted · VIX-scaled",
    "vt_timesfm": "Vol-targeted · TimesFM band",
    "vt_blend": "Vol-targeted · blend",
}
FOLDS = {"F0 2020–21": ("2020-01-01", "2021-12-31"), "F1 2022–23": ("2022-01-01", "2023-12-31"),
         "F2 2024–26": ("2024-01-01", "2026-12-31")}


@dataclass
class AllocConfig:
    basket: str = "etf"              # etf | stocks
    target_vol: float = 0.12
    max_exposure: float = 1.0        # no leverage
    cost_bps: float = 10.0
    corr_lookback: int = 252
    min_history: int = 252
    name_cap: float | None = None
    sector_cap: float | None = None
    construction: str = "invvol"     # invvol | minvar
    rebalance: str = "MS"
    start: str = "2011-01-01"
    horizon: int = 21
    headline: str = "blend"
    max_names: int | None = None     # keep only the N largest weights (practical portfolios)
    symbols: list[str] | None = None # a hand-picked basket
    buffer: float = 1.5              # with max_names: a current holding stays while it ranks within N×buffer
    repair_jumps: bool = False       # neutralise isolated >40% one-day moves (unadjusted corporate actions)


@dataclass
class Inputs:
    prices: pd.DataFrame
    bench: pd.Series
    bench_symbol: str
    rf: pd.Series
    vix: pd.Series
    sector: pd.Series
    names: dict = field(default_factory=dict)
    cache: pd.DataFrame | None = None
    eligible_from: pd.Series | None = None      # symbol -> first date it may be held (date added)
    pit: pd.DataFrame | None = None             # point-in-time membership table (US)
    currency_symbol: str = "$"


@dataclass
class SimResult:
    values: pd.Series
    rebalances: pd.DataFrame
    weights: pd.DataFrame


# ---- dates & meters ------------------------------------------------------------

def rebalance_dates(cal: pd.DatetimeIndex, freq: str, start: str, end) -> pd.DatetimeIndex:
    marks = pd.date_range(start, end, freq=freq)
    pos = cal.searchsorted(marks, side="right") - 1
    pos = np.unique(pos[pos >= 0])
    return cal[pos]


def build_meters(inp: Inputs, cfg: AllocConfig, dates: pd.DatetimeIndex) -> tuple[dict, dict]:
    ret = daily_log_returns(inp.prices)
    ew = ewma_vol(ret)
    meters = {"ewma": ew.reindex(dates)}
    meters["vix"] = vix_scaled_vol(ew, inp.vix).reindex(dates)
    diag: dict = {"timesfm_available": False}
    if inp.cache is not None and len(inp.cache):
        raw = timesfm_band_vol(inp.cache, dates, list(inp.prices.columns), cfg.horizon)
        cal, k = calibrate_band(raw, ret, cfg.horizon)
        missing = cal.isna() & meters["ewma"].notna()
        diag.update({"timesfm_available": True, "k": k, "timesfm_raw": raw,
                     "timesfm_fallback_share": float(missing.to_numpy().mean()) if missing.size else 0.0})
        meters["timesfm"] = cal.where(cal.notna(), meters["ewma"])
    else:
        meters["timesfm"] = meters["ewma"].copy()
    meters["blend"] = blend_vol(meters["ewma"], meters["vix"], meters["timesfm"])
    return meters, diag


# ---- simulation -------------------------------------------------------------------

def simulate(inp: Inputs, cfg: AllocConfig, dates: pd.DatetimeIndex, decide, cost_bps: float | None = None) -> SimResult:
    prices = inp.prices
    ret = prices.pct_change(fill_method=None)
    idx = prices.index
    rpos = [idx.get_loc(d) for d in dates if d in idx]
    cost_rate = (cfg.cost_bps if cost_bps is None else cost_bps) / 1e4

    values = np.full(len(idx), np.nan)
    holdings = pd.Series(dtype=float)
    cash = 1.0
    V = 1.0
    recs, wrows = [], {}
    for k, p in enumerate(rpos):
        t = idx[p]
        w, e, d = decide(t)
        w = w[w > 0]
        union = holdings.index.union(w.index)
        cur = holdings.reindex(union).fillna(0.0)
        tgt = (w * e * V).reindex(union).fillna(0.0)
        trade = float((tgt - cur).abs().sum())
        cost = trade * cost_rate
        V_before = V
        V = V - cost
        holdings = (w * e * V)
        cash = (1.0 - e) * V
        values[p] = V
        recs.append({"date": t, "exposure": e, "forecast_vol": d.get("forecast_vol", np.nan),
                     "turnover": trade / V_before if V_before > 0 else 0.0, "cost": cost / V_before if V_before > 0 else 0.0,
                     "n_assets": int(len(w))})
        wrows[t] = w
        nxt = rpos[k + 1] if k + 1 < len(rpos) else len(idx)
        for j in range(p + 1, nxt):
            r = ret.iloc[j].reindex(holdings.index).fillna(0.0)
            holdings = holdings * (1.0 + r)
            cash = cash * (1.0 + float(inp.rf.iloc[j]))
            V = float(holdings.sum() + cash)
            values[j] = V
    vals = pd.Series(values, index=idx).dropna()
    return SimResult(vals, pd.DataFrame(recs).set_index("date"), pd.DataFrame(wrows).T.fillna(0.0))


def make_decider(inp: Inputs, cfg: AllocConfig, meter: pd.DataFrame | None, targeting: bool,
                 corr_cache: dict, equal: bool = False):
    ret_log = daily_log_returns(inp.prices)
    ew = ewma_vol(ret_log)

    def available(t) -> list[str]:
        hist = ret_log.loc[:t].iloc[-cfg.corr_lookback:]
        cols = [c for c in hist.columns if hist[c].notna().sum() >= cfg.min_history]
        if inp.eligible_from is not None:
            cols = [c for c in cols if pd.isna(inp.eligible_from.get(c, pd.NaT)) or inp.eligible_from[c] <= t]
        if inp.pit is not None:
            mem = members_on(inp.pit, t)
            if mem:
                cols = [c for c in cols if c in mem or c not in inp.sector.index or inp.sector.get(c) == "ETF"]
        return cols

    def corr_at(t, cols):
        key = (t, tuple(cols))
        if key not in corr_cache:
            hist = ret_log.loc[:t].iloc[-cfg.corr_lookback:][cols]
            corr_cache[key] = ledoit_wolf_corr(hist)
        return corr_cache[key]

    state = {"held": []}   # names held at the previous rebalance (for the holding buffer)

    def select_names(w: pd.Series) -> list[str]:
        """Top-N by weight, but a current holding survives while it still ranks within N×buffer.
        Stops the portfolio churning names that hover around the cut-off."""
        N = cfg.max_names
        ranked = list(w.sort_values(ascending=False).index)
        if len(ranked) <= N:
            return ranked
        keep_zone = set(ranked[: int(round(N * cfg.buffer))])
        kept = [c for c in state["held"] if c in keep_zone]
        for c in ranked:
            if len(kept) >= N:
                break
            if c not in kept:
                kept.append(c)
        return kept[:N]

    def decide(t):
        cols = available(t)
        vols_src = meter if meter is not None else ew
        vols = vols_src.loc[t] if t in vols_src.index else ew.loc[t]
        vols = vols.reindex(cols).dropna()
        vols = vols[vols > 0]
        cols = list(vols.index)
        if not cols:
            return pd.Series(dtype=float), 0.0, {"forecast_vol": np.nan}
        caps = {"cap": cfg.name_cap, "sector": inp.sector, "sector_cap": cfg.sector_cap}
        corr = corr_at(t, cols)
        cov = covariance_from(vols, corr)
        if equal:
            w = pd.Series(1.0 / len(cols), index=cols)
        elif cfg.construction == "minvar":
            w = min_variance_weights(cov, **caps)
        else:
            w = inverse_vol_weights(vols, **caps)
        if cfg.max_names and len(w) > cfg.max_names:
            keep = select_names(w if not equal else pd.Series(1.0 / vols, index=cols))
            w = w.reindex(keep)
            w = apply_caps(w / w.sum(), **caps)
            cov = cov.loc[w.index, w.index]
        state["held"] = list(w.index)
        pv = portfolio_vol(w, cov)
        e = vol_target_exposure(pv, cfg.target_vol, cfg.max_exposure) if targeting else 1.0
        return w, e, {"forecast_vol": pv}

    return decide


def run_variants(inp: Inputs, cfg: AllocConfig, dates: pd.DatetimeIndex, meters: dict) -> dict[str, SimResult]:
    corr_cache: dict = {}
    out = {}
    out["ew"] = simulate(inp, cfg, dates, make_decider(inp, cfg, None, False, corr_cache, equal=True))
    out["invvol"] = simulate(inp, cfg, dates, make_decider(inp, cfg, meters["ewma"], False, corr_cache))
    for m in ("ewma", "vix", "timesfm", "blend"):
        out[f"vt_{m}"] = simulate(inp, cfg, dates, make_decider(inp, cfg, meters[m], True, corr_cache))
    start = out["ew"].values.index[0]
    b = inp.bench.loc[start:].dropna()
    out["bench"] = SimResult(b / b.iloc[0], pd.DataFrame(), pd.DataFrame())
    return out


# ---- scoring ------------------------------------------------------------------------

def metrics(values: pd.Series, rf: pd.Series, start=None, end=None) -> dict:
    v = values.loc[start:end] if (start or end) else values
    if len(v) < 40:
        return {}
    r = v.pct_change().dropna()
    x = (r - rf.reindex(r.index).fillna(0.0))
    n = len(r)
    cagr = (v.iloc[-1] / v.iloc[0]) ** (ANN / n) - 1
    vol = r.std() * np.sqrt(ANN)
    sharpe = x.mean() / r.std() * np.sqrt(ANN) if r.std() > 0 else np.nan
    dn = r[r < 0].std()
    sortino = x.mean() / dn * np.sqrt(ANN) if dn and dn > 0 else np.nan
    dd = v / v.cummax() - 1
    mdd = float(dd.min())
    monthly = v.resample("ME").last().pct_change().dropna()
    return {"cagr": float(cagr), "vol": float(vol), "sharpe": float(sharpe), "sortino": float(sortino),
            "max_dd": mdd, "calmar": float(cagr / abs(mdd)) if mdd < 0 else np.nan,
            "worst_month": float(monthly.min()) if len(monthly) else np.nan,
            "best_month": float(monthly.max()) if len(monthly) else np.nan,
            "total_return": float(v.iloc[-1] / v.iloc[0] - 1), "years": n / ANN}


def drawdown(values: pd.Series) -> pd.Series:
    return values / values.cummax() - 1


def calibration_scores(inp: Inputs, meters: dict, dates: pd.DatetimeIndex, horizon: int, diag: dict) -> dict:
    from scipy.stats import spearmanr

    ret = daily_log_returns(inp.prices)
    fwd = forward_realised_vol(ret, horizon).reindex(dates)
    out = {}
    for name, m in meters.items():
        a = m.reindex(dates).to_numpy().ravel()
        b = fwd.to_numpy().ravel()
        ok = np.isfinite(a) & np.isfinite(b)
        if ok.sum() < 30:
            out[name] = {"spearman": np.nan, "mae": np.nan, "n": int(ok.sum())}
            continue
        rho = spearmanr(a[ok], b[ok]).correlation
        out[name] = {"spearman": float(rho), "mae": float(np.mean(np.abs(a[ok] - b[ok]))), "n": int(ok.sum())}
    cov = {}
    if diag.get("timesfm_available"):
        raw = diag["timesfm_raw"]
        k = diag["k"]
        cum = ret.fillna(0.0).cumsum()
        idx = ret.index
        inside_raw, inside_cal, n = 0, 0, 0
        for d in dates:
            i = idx.searchsorted(d, side="right") - 1
            if i < 0 or i + horizon >= len(idx) or d not in raw.index:
                continue
            r = (cum.iloc[i + horizon] - cum.iloc[i]).reindex(raw.columns)
            s_raw = raw.loc[d] / np.sqrt(ANN / horizon)
            kk = k.loc[d] if d in k.index and np.isfinite(k.loc[d]) else np.nan
            ok = np.isfinite(r) & np.isfinite(s_raw) & (s_raw > 0)
            if not ok.any():
                continue
            inside_raw += int((r[ok].abs() <= Z80 * s_raw[ok]).sum())
            if np.isfinite(kk):
                inside_cal += int((r[ok].abs() <= Z80 * s_raw[ok] * kk).sum())
            n += int(ok.sum())
        cov = {"raw": inside_raw / n if n else np.nan, "calibrated": inside_cal / n if n else np.nan,
               "k_latest": float(k.dropna().iloc[-1]) if k.notna().any() else np.nan, "n": n,
               "fallback_share": diag.get("timesfm_fallback_share", np.nan)}
    return {"meters": out, "band_coverage": cov}
