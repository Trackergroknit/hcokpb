"""Turn cached forecasts + frozen prices into per-forecast scores.

For each (symbol, origin) row we compute, at the final horizon step H:

    r          realised log return over H trading days           (what happened)
    mu_hat     forecast log return: q50[H-1] − last log price      (what the model said)
    e_model    r − mu_hat                                          (model error)
    e_persist  r − 0                                               ("no change" error)
    up_real    r > 0
    up_model   mu_hat > 0
    covered    q10[H-1] − last ≤ r ≤ q90[H-1] − last
    band       q90[H-1] − q10[H-1]                                  (model's own uncertainty)
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from ..data.universe import price_file


def realised_from_prices(vdir: Path, rows: pd.DataFrame, horizon: int) -> np.ndarray:
    """Look up log(adj_close) H trading days after each origin position, per symbol."""
    r = np.full(len(rows), np.nan)
    for sym, grp in rows.groupby("symbol"):
        p = price_file(vdir, sym)
        if not p.exists():
            continue
        logp = np.log(pd.read_parquet(p)["adj_close"].to_numpy(dtype=np.float64))
        pos = grp["pos"].to_numpy()
        tgt = pos + horizon
        ok = tgt < len(logp)
        vals = np.full(len(grp), np.nan)
        vals[ok] = logp[tgt[ok]] - grp["last_logp"].to_numpy()[ok]
        r[grp.index.to_numpy()] = vals
    return r


def score_rows(cache: pd.DataFrame, vdir: Path, horizon: int) -> pd.DataFrame:
    df = cache.copy().reset_index(drop=True)
    H = horizon
    last = df["last_logp"].to_numpy()
    q50 = np.stack(df["q50"].to_numpy())[:, H - 1]
    q10 = np.stack(df["q10"].to_numpy())[:, H - 1]
    q90 = np.stack(df["q90"].to_numpy())[:, H - 1]
    df["mu_hat"] = q50 - last
    df["lo"] = q10 - last
    df["hi"] = q90 - last
    df["band"] = q90 - q10
    df["r"] = realised_from_prices(vdir, df, H)
    df = df[np.isfinite(df["r"])].copy()
    df["e_model"] = df["r"] - df["mu_hat"]
    df["e_persist"] = df["r"]
    df["ae_model"] = df["e_model"].abs()
    df["ae_persist"] = df["e_persist"].abs()
    df["up_real"] = df["r"] > 0
    df["up_model"] = df["mu_hat"] > 0
    df["hit"] = df["up_real"] == df["up_model"]
    df["covered"] = (df["r"] >= df["lo"]) & (df["r"] <= df["hi"])
    df["origin"] = pd.to_datetime(df["origin"])
    return df


def per_symbol_table(sc: pd.DataFrame, lag: int) -> pd.DataFrame:
    """One row per symbol: skill, excess accuracy, coverage, DM test vs persistence."""
    from .stats import bh_fdr, newey_west_tstat

    recs = []
    for sym, g in sc.groupby("symbol"):
        g = g.sort_values("origin")
        mae_m, mae_p = g["ae_model"].mean(), g["ae_persist"].mean()
        _, t, p = newey_west_tstat((g["ae_model"] - g["ae_persist"]).to_numpy(), lag)
        recs.append({
            "symbol": sym, "n": len(g),
            "skill": 1 - mae_m / mae_p if mae_p > 0 else np.nan,
            "acc": g["hit"].mean(), "base_rate": g["up_real"].mean(),
            "excess_acc": g["hit"].mean() - g["up_real"].mean(),
            "coverage": g["covered"].mean(),
            "dm_t": t, "dm_p": p,
        })
    out = pd.DataFrame(recs).sort_values("excess_acc", ascending=False).reset_index(drop=True)
    out["dm_fdr_pass"] = bh_fdr(out["dm_p"].to_numpy(), 0.05) if len(out) else []
    return out


def per_origin_series(sc: pd.DataFrame) -> pd.DataFrame:
    """Cross-sectional averages per origin — the honest time series to test on, because all
    stocks share the same month and are far from independent of each other."""
    g = sc.groupby("origin")
    return pd.DataFrame({
        "n": g.size(),
        "excess_acc": g["hit"].mean() - g["up_real"].mean(),
        "d_loss": g["ae_model"].mean() - g["ae_persist"].mean(),   # negative = model better
        "coverage": g["covered"].mean(),
        "skill": 1 - g["ae_model"].mean() / g["ae_persist"].mean(),
    }).sort_index()
