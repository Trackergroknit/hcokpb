# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""`alphagate allocate` — run Phase 4b on a frozen dataset and write the reports + dashboard."""

from __future__ import annotations

import datetime as dt
import json
import math

import numpy as np
import pandas as pd
from rich.console import Console
from rich.table import Table

from ..config import Settings
from ..data.universe import load_market, load_pit, price_file
from ..forecast.cache import cache_path
from .backtest import (FOLDS, METER_LABELS, VARIANT_LABELS, AllocConfig, Inputs, build_meters, calibration_scores,
                       drawdown, make_decider, metrics, rebalance_dates, run_variants, simulate)
from .dashboard import render_dashboard


def load_inputs(s: Settings, version: str, cfg: AllocConfig, console: Console) -> Inputs:
    vdir = s.frozen_dir / version
    mk = load_market(vdir)
    uni = pd.read_csv(vdir / "universe.csv")
    if "kind" not in uni.columns:
        uni["kind"] = "stock"
    have = lambda x: price_file(vdir, x).exists()  # noqa: E731

    if cfg.symbols:
        syms = [x for x in cfg.symbols if have(x)]
        missing = [x for x in cfg.symbols if not have(x)]
        if missing:
            console.print(f"[yellow]Not in this dataset (add with `freeze --add`): {', '.join(missing)}[/]")
    elif cfg.basket == "etf":
        syms = [x for x in mk["etfs"] if x != mk["benchmark"] and have(x)]
        if len(syms) < 3:
            raise RuntimeError(f"{mk['label']} has no sector-ETF basket here — use --basket stocks (or --symbols).")
    else:
        syms = [x for x in uni.loc[uni.kind == "stock", "symbol"] if have(x)]
    if not syms:
        raise RuntimeError("No symbols to allocate.")

    cal = pd.read_parquet(price_file(vdir, mk["calendar"]))["adj_close"].index
    bench = pd.read_parquet(price_file(vdir, mk["benchmark"]))["adj_close"].reindex(cal)
    prices = pd.DataFrame({x: pd.read_parquet(price_file(vdir, x))["adj_close"].reindex(cal) for x in syms}, index=cal)

    prices, bench = repair_glitches(prices, bench, console, aggressive=cfg.repair_jumps)

    rf_file = vdir / "covariates" / "rf_daily.parquet"
    if rf_file.exists():
        rf = pd.read_parquet(rf_file)["rf"].reindex(cal).ffill().fillna(0.0)
    else:
        rf = pd.read_parquet(vdir / "covariates" / "ff_factors_daily.parquet")["rf"].reindex(cal).ffill().fillna(0.0)
    vix = pd.read_parquet(vdir / "covariates" / "vix.parquet")["vix_close"].reindex(cal).ffill()

    u = uni.set_index("symbol")
    sector = u["sector"].reindex(syms).fillna("ETF")
    names = u["name"].reindex(syms).fillna("").to_dict()
    eligible = pd.to_datetime(u["date_added"], errors="coerce").reindex(syms) if "date_added" in u.columns else None
    pit = None
    pit_file = vdir / "membership" / "sp500_pit.csv"
    if cfg.basket == "stocks" and pit_file.exists() and mk.get("membership") == "sp500_pit":
        pit = load_pit(pit_file)
        console.print("Eligibility: point-in-time S&P 500 membership (a name is only held while it was in the index)")
    elif eligible is not None and eligible.notna().any():
        console.print(f"Eligibility: date-added from the constituents list ({int(eligible.notna().sum())} names dated)")

    cache = None
    cf = cache_path(s, version)
    if cf.exists():
        c = pd.read_parquet(cf)
        cache = c[c["symbol"].isin(syms)].copy()
        console.print(f"TimesFM band meter: {len(cache):,} forecasts from {cf.name}")
    else:
        console.print(f"[yellow]No TimesFM cache at {cf.name} — the 'timesfm' meter falls back to EWMA.[/]")
    return Inputs(prices=prices, bench=bench, bench_symbol=mk["benchmark"], rf=rf, vix=vix, sector=sector, names=names,
                  cache=cache, eligible_from=eligible, pit=pit, currency_symbol=mk.get("currency_symbol", "$"))


def repair_glitches(prices: pd.DataFrame, bench: pd.Series, console: Console, threshold: float = 0.40,
                    aggressive: bool = False) -> tuple[pd.DataFrame, pd.Series]:
    """Provider data hygiene for adjusted closes.

    * A move beyond ±threshold that is undone the next day (within 10% of its size) is a data
      error, not a market event — genuine crashes do not bounce back to the exact prior level.
      Both days are neutralised automatically.
    * An isolated move beyond ±threshold is usually an unadjusted split, demerger or spin-off
      (the holder's wealth did not change) — but it can also be a real crash. It is flagged, and
      only neutralised when `aggressive` (--repair-jumps) is set.
    """
    frame = prices.copy()
    frame["__bench__"] = bench
    logp = np.log(frame)
    r = logp.diff()
    paired, isolated = [], []
    for c in frame.columns:
        rc = r[c].to_numpy()
        fixed = rc.copy()
        idx = np.where(np.abs(rc) > threshold)[0]
        skip = set()
        for i in idx:
            if i in skip:
                continue
            if i + 1 < len(rc) and np.isfinite(rc[i + 1]) and abs(rc[i] + rc[i + 1]) < 0.10 * abs(rc[i]):
                fixed[i] = 0.0
                fixed[i + 1] = 0.0
                skip.add(i + 1)
                paired.append((c, frame.index[i].strftime("%Y-%m-%d"), rc[i]))
            else:
                isolated.append((c, frame.index[i].strftime("%Y-%m-%d"), rc[i]))
                if aggressive:
                    fixed[i] = 0.0
        if not np.array_equal(np.nan_to_num(fixed), np.nan_to_num(rc)):
            valid = np.isfinite(logp[c].to_numpy())
            start = logp[c].to_numpy()[valid][0]
            rebuilt = start + np.nancumsum(np.where(np.isfinite(fixed), fixed, 0.0))
            # the first valid point had no return; align so that it keeps its level
            first = np.argmax(valid)
            rebuilt = rebuilt - rebuilt[first] + start
            new = np.where(valid, rebuilt, np.nan)
            frame[c] = np.exp(new)
    name = lambda c: "benchmark" if c == "__bench__" else c  # noqa: E731
    if paired:
        console.print(f"[yellow]Data repair:[/] neutralised {len(paired)} spike-and-revert glitches "
                      + "(" + ", ".join(f"{name(c)} {d}" for c, d, _ in paired[:6]) + (", …" if len(paired) > 6 else "") + ")")
    if isolated:
        msg = ", ".join(f"{name(c)} {d} ({v*100:+.0f}%)" for c, d, v in isolated[:8]) + (", …" if len(isolated) > 8 else "")
        if aggressive:
            console.print(f"[yellow]Data repair (--repair-jumps):[/] neutralised {len(isolated)} isolated jumps: {msg}")
        else:
            console.print(f"[red]Data warning:[/] {len(isolated)} isolated one-day moves beyond ±{threshold:.0%} left as-is: {msg}. "
                          "Unadjusted splits/demergers look like this; so do real crashes. Re-run with --repair-jumps to neutralise them.")
    bench_out = frame.pop("__bench__")
    return frame, bench_out


def _f(x, pct=False, nd=2):
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return "—"
    return f"{x*100:+.1f}%" if pct else f"{x:.{nd}f}"


def run_allocate(s: Settings, version: str, cfg: AllocConfig, console: Console) -> dict:
    vdir = s.frozen_dir / version
    mk = load_market(vdir)
    inp = load_inputs(s, version, cfg, console)
    cal = inp.prices.index
    dates = rebalance_dates(cal, cfg.rebalance, cfg.start, cal[-1])
    today = cal[-1]
    dates_ext = dates.union(pd.DatetimeIndex([today]))
    cur = inp.currency_symbol
    console.print(f"{mk['label']} · basket: {cfg.basket} ({inp.prices.shape[1]} symbols"
                  f"{f', max {cfg.max_names} held' if cfg.max_names else ''}) · rebalances: {len(dates)} ({cfg.rebalance} from {cfg.start}) · "
                  f"target vol {cfg.target_vol:.0%} · costs {cfg.cost_bps:.0f} bps · construction {cfg.construction}")

    meters, diag = build_meters(inp, cfg, dates_ext)
    sims = run_variants(inp, cfg, dates, meters)
    labels = dict(VARIANT_LABELS)
    labels["bench"] = f"{inp.bench_symbol} buy & hold"

    res_variants = {}
    for name, sim in sims.items():
        m = {"ALL": metrics(sim.values, inp.rf)}
        for f, (a, b) in FOLDS.items():
            mm = metrics(sim.values, inp.rf, a, b)
            if mm:
                m[f] = mm
        weekly = sim.values.resample("W-FRI").last().dropna()
        entry = {"label": labels[name], "metrics": m,
                 "curve": {"dates": [d.strftime("%Y-%m-%d") for d in weekly.index], "values": [round(float(v), 5) for v in weekly]},
                 "drawdown": [round(float(v), 4) for v in drawdown(sim.values).resample("W-FRI").last().reindex(weekly.index).fillna(0.0)]}
        if len(sim.rebalances):
            rb = sim.rebalances
            entry["avg_exposure"] = float(rb["exposure"].mean())
            entry["annual_turnover"] = float(rb["turnover"].sum() / max(entry["metrics"]["ALL"].get("years", 1), 1e-9))
            entry["avg_names"] = float(rb["n_assets"].mean())
            entry["exposure"] = {"dates": [d.strftime("%Y-%m-%d") for d in rb.index], "values": [round(float(x), 3) for x in rb["exposure"]],
                                 "forecast_vol": [round(float(x), 4) if np.isfinite(x) else None for x in rb["forecast_vol"]]}
        res_variants[name] = entry
    yearly = {name: {str(y): round(float(v), 4) for y, v in sim.values.resample("YE").last().pct_change().dropna().items()}
              for name, sim in sims.items()}
    for name, sim in sims.items():
        first = sim.values.resample("YE").last()
        if len(first):
            yearly[name].setdefault(str(first.index[0].year), round(float(first.iloc[0] / sim.values.iloc[0] - 1), 4))

    head = f"vt_{cfg.headline}"
    corr_cache: dict = {}
    cost_sens = {}
    for bps in (0.0, 5.0, 10.0, 20.0, 30.0):
        sim = simulate(inp, cfg, dates, make_decider(inp, cfg, meters[cfg.headline], True, corr_cache), cost_bps=bps)
        cost_sens[str(int(bps))] = metrics(sim.values, inp.rf)

    calib = calibration_scores(inp, meters, dates, cfg.horizon, diag)

    decide = make_decider(inp, cfg, meters[cfg.headline], True, corr_cache)
    w, e, d = decide(today)
    hist_pv = sims[head].rebalances["forecast_vol"].dropna()
    pct = float((hist_pv < d["forecast_vol"]).mean()) if len(hist_pv) else float("nan")
    per_meter_pv = {}
    for mname in meters:
        _, _, dm = make_decider(inp, cfg, meters[mname], True, corr_cache)(today)
        per_meter_pv[mname] = dm["forecast_vol"]
    last_rb = sims[head].rebalances.iloc[-1] if len(sims[head].rebalances) else None
    rows = []
    for sym, wt in w.sort_values(ascending=False).items():
        rows.append({"symbol": sym, "name": inp.names.get(sym, ""), "sector": str(inp.sector.get(sym, "")),
                     "weight": float(wt), "equity_weight": float(wt * e), "per_10k": round(float(wt * e * 10000), 0),
                     **{f"vol_{m}": float(meters[m].loc[today, sym]) if sym in meters[m].columns and np.isfinite(meters[m].loc[today, sym]) else None
                        for m in meters}})
    suggestion = {"date": today.strftime("%Y-%m-%d"), "exposure": float(e), "cash": float(1 - e),
                  "forecast_vol": float(d["forecast_vol"]), "target_vol": cfg.target_vol, "percentile": pct,
                  "per_meter_vol": {k: (float(v) if np.isfinite(v) else None) for k, v in per_meter_pv.items()},
                  "last_rebalance": {"date": last_rb.name.strftime("%Y-%m-%d"), "exposure": float(last_rb["exposure"]),
                                     "forecast_vol": float(last_rb["forecast_vol"])} if last_rb is not None else None,
                  "rows": rows, "cash_per_10k": round(float((1 - e) * 10000), 0), "n_names": int(len(rows))}

    result = {
        "meta": {"dataset_version": version, "market": mk["market"], "market_label": mk["label"], "currency": mk.get("currency", "USD"),
                 "currency_symbol": cur, "benchmark": inp.bench_symbol, "basket": cfg.basket, "n_symbols": int(inp.prices.shape[1]),
                 "max_names": cfg.max_names, "symbols": cfg.symbols, "target_vol": cfg.target_vol, "cost_bps": cfg.cost_bps,
                 "construction": cfg.construction, "rebalance": cfg.rebalance, "start": dates[0].strftime("%Y-%m-%d"),
                 "end": today.strftime("%Y-%m-%d"), "headline": head, "model_id": s.model_id, "horizon": cfg.horizon,
                 "name_cap": cfg.name_cap, "sector_cap": cfg.sector_cap, "tax_note": mk.get("tax_note", ""),
                 "membership": mk.get("membership", ""), "created_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                 "timesfm_meter_available": bool(diag.get("timesfm_available"))},
        "suggestion": suggestion, "variants": res_variants, "yearly": yearly, "cost_sensitivity": cost_sens,
        "calibration": calib, "meter_labels": METER_LABELS, "folds": {k: list(v) for k, v in FOLDS.items()},
    }

    _print(console, result)
    s.reports_dir.mkdir(parents=True, exist_ok=True)
    basket_tag = "custom" if cfg.symbols else cfg.basket + (f"{cfg.max_names}" if cfg.max_names else "")
    stem = f"allocate_{version}__{basket_tag}_{cfg.construction}_tv{int(cfg.target_vol*100)}"
    (s.reports_dir / f"{stem}.json").write_text(json.dumps(result, indent=1, default=_json_default, ensure_ascii=False))
    (s.reports_dir / f"{stem}.md").write_text(_markdown(result))
    html = s.reports_dir / f"dashboard_{stem}.html"
    html.write_text(render_dashboard(result))
    result["_files"] = {"json": str(s.reports_dir / f"{stem}.json"), "md": str(s.reports_dir / f"{stem}.md"), "html": str(html)}
    console.print(f"Reports → {s.reports_dir / (stem + '.md')}\nDashboard → {html}  (open it in a browser)")
    return result


def _json_default(o):
    if isinstance(o, (np.floating, float)):
        return None if not math.isfinite(float(o)) else float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (pd.Timestamp, dt.date)):
        return str(o)
    return str(o)


def _print(console: Console, r: dict) -> None:
    sg, meta = r["suggestion"], r["meta"]
    cur = meta["currency_symbol"]
    console.rule(f"[bold]Today's allocation — {meta['market_label']}[/]")
    lvl = sg["percentile"]
    mood = "calm" if lvl < 0.33 else ("moderately nervous" if lvl < 0.67 else "nervous")
    console.print(f"As of {sg['date']}: hold [bold]{sg['exposure']:.0%}[/] in {sg['n_names']} names, [bold]{sg['cash']:.0%}[/] in cash. "
                  f"Forecast basket vol {sg['forecast_vol']:.1%} vs target {sg['target_vol']:.0%} → "
                  f"{lvl:.0%} percentile of history ([bold]{mood}[/]).")
    t = Table(pad_edge=False, padding=(0, 1))
    for c, j in [("symbol", "left"), ("name", "left"), ("sector", "left"), ("weight", "right"), (f"{cur} per {cur}10k", "right"),
                 ("vol EWMA", "right"), ("vol VIX", "right"), ("vol TimesFM", "right")]:
        t.add_column(c, justify=j, no_wrap=c != "name")
    for row in sg["rows"]:
        t.add_row(row["symbol"], row["name"][:28], row["sector"][:22], f"{row['equity_weight']:.1%}", f"{cur}{row['per_10k']:,.0f}",
                  _f(row.get("vol_ewma"), pct=True) if row.get("vol_ewma") is not None else "—",
                  _f(row.get("vol_vix"), pct=True) if row.get("vol_vix") is not None else "—",
                  _f(row.get("vol_timesfm"), pct=True) if row.get("vol_timesfm") is not None else "—")
    t.add_row("CASH", "short-rate cash", "", f"{sg['cash']:.1%}", f"{cur}{sg['cash_per_10k']:,.0f}", "", "", "")
    console.print(t)

    console.rule("[bold]Backtest[/]")
    t2 = Table(pad_edge=False, padding=(0, 1))
    for c, j in [("variant", "left"), ("CAGR", "right"), ("vol", "right"), ("Sharpe", "right"), ("max DD", "right"),
                 ("worst month", "right"), ("avg exposure", "right"), ("names", "right"), ("turnover/yr", "right")]:
        t2.add_column(c, justify=j, no_wrap=True)
    for name, v in r["variants"].items():
        m = v["metrics"]["ALL"]
        t2.add_row(v["label"], _f(m.get("cagr"), pct=True), _f(m.get("vol"), pct=True), _f(m.get("sharpe")),
                   _f(m.get("max_dd"), pct=True), _f(m.get("worst_month"), pct=True),
                   f"{v['avg_exposure']:.0%}" if "avg_exposure" in v else "100%",
                   f"{v['avg_names']:.0f}" if "avg_names" in v else "—",
                   f"{v['annual_turnover']:.2f}" if "annual_turnover" in v else "—")
    console.print(t2)
    t3 = Table(title="Sharpe by fold", pad_edge=False, padding=(0, 1))
    folds = [k for k in r["variants"]["ew"]["metrics"] if k != "ALL"]
    t3.add_column("variant"); [t3.add_column(f, justify="right") for f in folds]
    for name, v in r["variants"].items():
        t3.add_row(v["label"], *[_f(v["metrics"].get(f, {}).get("sharpe")) for f in folds])
    console.print(t3)
    c = r["calibration"]
    t4 = Table(title="Did the meters know how wobbly next month would be?", pad_edge=False, padding=(0, 1))
    t4.add_column("meter"); t4.add_column("rank corr with realised vol", justify="right"); t4.add_column("MAE", justify="right")
    for k, v in c["meters"].items():
        t4.add_row(METER_LABELS[k], _f(v["spearman"]), _f(v["mae"], pct=True))
    console.print(t4)
    if c.get("band_coverage"):
        b = c["band_coverage"]
        console.print(f"TimesFM 80% band coverage: raw {_f(b['raw'], pct=True)} → calibrated {_f(b['calibrated'], pct=True)} "
                      f"(multiplier {_f(b['k_latest'])}; EWMA fallback on {_f(b['fallback_share'], pct=True)} of cells)")
    cs = r["cost_sensitivity"]
    console.print("Cost sensitivity (headline): " + " · ".join(f"{k} bps → Sharpe {_f(v.get('sharpe'))}, CAGR {_f(v.get('cagr'), pct=True)}" for k, v in cs.items()))
    if meta.get("tax_note"):
        console.print(f"[dim]{meta['tax_note']}[/]")


def _markdown(r: dict) -> str:
    sg, meta = r["suggestion"], r["meta"]
    cur = meta["currency_symbol"]
    L = [f"# 4b allocation — {meta['market_label']}, {meta['basket']} basket, {meta['dataset_version']}", "",
         f"As of **{sg['date']}**: hold **{sg['exposure']:.0%}** in {sg['n_names']} names, **{sg['cash']:.0%}** in cash. "
         f"Forecast vol {sg['forecast_vol']:.1%} vs target {sg['target_vol']:.0%} ({sg['percentile']:.0%} percentile of history).", "",
         f"| symbol | name | weight | {cur} per {cur}10k |", "|---|---|---:|---:|"]
    for row in sg["rows"]:
        L.append(f"| {row['symbol']} | {row['name']} | {row['equity_weight']:.1%} | {row['per_10k']:,.0f} |")
    L.append(f"| CASH | short-rate cash | {sg['cash']:.1%} | {sg['cash_per_10k']:,.0f} |")
    L += ["", "## Backtest (ALL)", "", "| variant | CAGR | vol | Sharpe | max DD | worst month | avg exposure | turnover/yr |",
          "|---|---:|---:|---:|---:|---:|---:|---:|"]
    for name, v in r["variants"].items():
        m = v["metrics"]["ALL"]
        L.append(f"| {v['label']} | {_f(m.get('cagr'), pct=True)} | {_f(m.get('vol'), pct=True)} | {_f(m.get('sharpe'))} | "
                 f"{_f(m.get('max_dd'), pct=True)} | {_f(m.get('worst_month'), pct=True)} | "
                 f"{v.get('avg_exposure', 1.0):.0%} | {v.get('annual_turnover', float('nan')):.2f} |")
    L += ["", f"_Not investment advice. Backtest on a frozen Yahoo-based dataset, monthly rebalance, {meta['cost_bps']:.0f} bps per traded "
          f"{meta['currency']}, no taxes. {meta.get('tax_note','')}_"]
    return "\n".join(L) + "\n"
