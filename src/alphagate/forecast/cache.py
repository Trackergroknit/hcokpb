# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""Phase 2 — generate every forecast once and store it as data.

For each symbol and each origin date, the model sees the last ``context`` log prices up to
and including the origin and forecasts ``horizon`` trading days ahead. We keep the point
forecast and the q10 / q50 / q90 paths. Strategy and gate code read this file; they never
call the model.

Output: data/cache/forecasts/<model>/<dataset-version>__<config>.parquet
Re-running adds only the (symbol, origin) pairs that are missing.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import numpy as np
import pandas as pd
from rich.console import Console
from rich.progress import BarColumn, Progress, TextColumn, TimeElapsedColumn, TimeRemainingColumn

from ..config import Settings
from ..data.universe import load_market, price_file
from ..model import QUANTILE_INDEX, checkpoint_sha, forecast_many, load_model


def cache_path(s: Settings, version: str) -> Path:
    return s.cache_dir / "forecasts" / s.model_tag() / f"{version}__{s.config_tag()}.parquet"


def trading_origins(cal: pd.DatetimeIndex, freq: str, start: str, end) -> pd.DatetimeIndex:
    """Calendar marks (e.g. every Friday) snapped to the last trading day on or before each mark."""
    marks = pd.date_range(start, end, freq=freq)
    pos = cal.searchsorted(marks, side="right") - 1
    pos = np.unique(pos[pos >= 0])
    return cal[pos]


def load_prices(vdir: Path, symbol: str) -> pd.DataFrame:
    return pd.read_parquet(price_file(vdir, symbol))


def build_jobs(s: Settings, vdir: Path, symbols: list[str], origins: pd.DatetimeIndex,
               existing: set[tuple[str, pd.Timestamp]], include_latest: bool) -> list[dict]:
    jobs = []
    for sym in symbols:
        p = price_file(vdir, sym)
        if not p.exists():
            continue
        df = pd.read_parquet(p)
        logp = np.log(df["adj_close"].to_numpy(dtype=np.float64))
        idx = df.index
        n = len(idx)
        for origin in origins:
            if (sym, origin) in existing:
                continue
            i = idx.searchsorted(origin, side="right") - 1
            if i < 0 or (origin - idx[i]).days > 7:
                continue                       # the stock did not trade that week
            if i + 1 < s.min_context:
                continue                       # not enough history yet
            has_future = i + s.horizon < n
            if not has_future and not include_latest:
                continue          # recent origins without a full future are kept for live allocation; the gate skips them
            ctx = logp[max(0, i + 1 - s.context): i + 1]
            if not np.all(np.isfinite(ctx)):
                continue
            jobs.append({"symbol": sym, "origin": origin, "asof": idx[i], "pos": int(i),
                         "last_logp": float(logp[i]), "context_len": int(len(ctx)), "ctx": ctx,
                         "has_future": bool(has_future)})
    return jobs


def run_forecast(s: Settings, version: str, console: Console, device: str | None = None,
                 include_latest: bool = True, symbols: list[str] | None = None) -> Path:
    vdir = s.frozen_dir / version
    universe = pd.read_csv(vdir / "universe.csv")
    if "kind" in universe.columns:
        universe = universe[universe["kind"] != "index"]      # the calendar index is not forecast
    syms = symbols or universe["symbol"].tolist()

    cal = load_prices(vdir, load_market(vdir)["calendar"]).index
    origins = trading_origins(cal, s.origin_freq, s.origins_start, cal[-1])
    out = cache_path(s, version)
    out.parent.mkdir(parents=True, exist_ok=True)

    existing: set = set()
    old = None
    if out.exists():
        old = pd.read_parquet(out)
        existing = set(zip(old["symbol"], pd.to_datetime(old["origin"])))
        console.print(f"Cache exists with {len(old):,} forecasts — adding only what is missing.")

    jobs = build_jobs(s, vdir, syms, origins, existing, include_latest)
    console.print(f"Origins: {len(origins)} ({s.origin_freq} from {s.origins_start}); "
                  f"symbols: {len(syms)}; new forecasts to make: [bold]{len(jobs):,}[/]")
    if not jobs:
        console.print("[green]Nothing to do.[/]")
        return out

    dev = device or s.device
    console.print(f"Loading {s.model_id} …")
    model = load_model(s.model_id, device=dev, max_context=s.context, horizon=s.horizon, batch_size=s.batch_size)
    sha = checkpoint_sha(s.model_id, s.cache_dir)
    console.print(f"Model on [bold]{model.alphagate_device}[/]; weights sha256 {sha[:12]}…")

    H = s.horizon
    rows = []
    with Progress(TextColumn("forecasting"), BarColumn(), TextColumn("{task.completed:,}/{task.total:,}"),
                  TimeElapsedColumn(), TimeRemainingColumn(), console=console) as prog:
        task = prog.add_task("fc", total=len(jobs))
        CH = 512
        for start in range(0, len(jobs), CH):
            chunk = jobs[start:start + CH]
            point, q = forecast_many(model, [j["ctx"] for j in chunk], H, chunk=CH)
            for k, j in enumerate(chunk):
                rows.append({
                    "symbol": j["symbol"], "origin": j["origin"], "asof": j["asof"], "pos": j["pos"],
                    "last_logp": j["last_logp"], "context_len": j["context_len"], "has_future": j["has_future"],
                    "point": point[k].astype(np.float32),
                    "q10": q[k, :, QUANTILE_INDEX["q10"]].astype(np.float32),
                    "q50": q[k, :, QUANTILE_INDEX["q50"]].astype(np.float32),
                    "q90": q[k, :, QUANTILE_INDEX["q90"]].astype(np.float32),
                    "model_id": s.model_id, "checkpoint_sha": sha, "context": s.context, "horizon": H,
                    "dataset_version": version, "device": model.alphagate_device,
                    "created_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                })
            prog.update(task, completed=min(start + CH, len(jobs)))

    new = pd.DataFrame(rows)
    full = pd.concat([old, new], ignore_index=True) if old is not None else new
    full["origin"] = pd.to_datetime(full["origin"])
    full["asof"] = pd.to_datetime(full["asof"])
    full = full.sort_values(["symbol", "origin"]).reset_index(drop=True)
    full.to_parquet(out, index=False)
    console.print(f"[green]Saved[/] {len(full):,} forecasts → {out}")
    return out
