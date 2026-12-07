# 📡 Trading signals: https://194-242-56-10.sslip.io/m/gh
"""Phase 3 — run the gate and write a report.

Pass rule (written down before looking at any data):

    DIRECTIONAL PASS  if, in every walk-forward fold, the 95% block-bootstrap interval for
                      excess directional accuracy (per-origin cross-sectional average) lies
                      entirely above zero.
    4b UNLOCK         if the median per-symbol skill vs persistence is > 0 overall — the point
                      forecasts carry some information even if direction does not, which is
                      what an uncertainty-aware allocation (Phase 4b) would use.

Anything else is a FAIL: do not build a strategy that bets on direction from these forecasts.
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import numpy as np
import pandas as pd
from rich.console import Console
from rich.table import Table

from ..config import Settings
from .metrics import per_origin_series, per_symbol_table, score_rows
from .stats import block_bootstrap_ci, newey_west_tstat

FOLDS = {
    "F0 2020–21": ("2020-01-01", "2021-12-31"),
    "F1 2022–23": ("2022-01-01", "2023-12-31"),
    "F2 2024–26": ("2024-01-01", "2026-12-31"),
}


def _lag_for(sc: pd.DataFrame, horizon: int) -> int:
    """How many neighbouring origins overlap one horizon (weekly origins, 21-day horizon → ~4)."""
    origins = np.sort(sc["origin"].unique())
    if len(origins) < 3:
        return 1
    gap_days = np.median(np.diff(origins).astype("timedelta64[D]").astype(float))
    trading_gap = max(1.0, gap_days * 5 / 7)
    return int(max(1, np.ceil(horizon / trading_gap)))


def _fold_summary(sc: pd.DataFrame, lag: int) -> dict:
    po = per_origin_series(sc)
    lo, hi = block_bootstrap_ci(po["excess_acc"].to_numpy(), block=lag + 1)
    mean_d, t, p = newey_west_tstat(po["d_loss"].to_numpy(), lag)
    sym = per_symbol_table(sc, lag)
    return {
        "n_forecasts": int(len(sc)), "n_origins": int(len(po)), "n_symbols": int(sc["symbol"].nunique()),
        "excess_acc": float(po["excess_acc"].mean()), "excess_acc_ci": [lo, hi],
        "acc": float(sc["hit"].mean()), "base_rate": float(sc["up_real"].mean()),
        "skill_median": float(sym["skill"].median()) if len(sym) else float("nan"),
        "skill_share_positive": float((sym["skill"] > 0).mean()) if len(sym) else float("nan"),
        "coverage": float(sc["covered"].mean()),
        "dm_mean_loss_diff": mean_d, "dm_t": t, "dm_p": p,
        "symbols_beating_persistence_fdr": int(sym["dm_fdr_pass"].sum()) if len(sym) else 0,
        "direction_pass": bool(np.isfinite(lo) and lo > 0),
    }


def run_gate(s: Settings, version: str, cache_file: Path, console: Console) -> dict:
    vdir = s.frozen_dir / version
    cache = pd.read_parquet(cache_file)
    cache = cache[cache["has_future"]] if "has_future" in cache else cache
    sc = score_rows(cache, vdir, s.horizon)
    if sc.empty:
        raise RuntimeError("No scorable forecasts (every origin lacks realised prices). Run `forecast` first.")
    lag = _lag_for(sc, s.horizon)

    folds: dict[str, dict] = {"ALL": _fold_summary(sc, lag)}
    for name, (a, b) in FOLDS.items():
        part = sc[(sc["origin"] >= a) & (sc["origin"] <= b)]
        if part["origin"].nunique() >= 8:
            folds[name] = _fold_summary(part, lag)

    fold_names = [k for k in folds if k != "ALL"]
    direction_pass = bool(fold_names) and all(folds[k]["direction_pass"] for k in fold_names)
    unlock_4b = folds["ALL"]["skill_median"] > 0
    verdict = "PASS" if direction_pass else "FAIL"

    sym_table = per_symbol_table(sc, lag)
    result = {
        "verdict": verdict, "direction_pass": direction_pass, "unlock_4b": bool(unlock_4b),
        "dataset_version": version, "cache_file": str(cache_file), "config": s.config_tag(),
        "model_id": s.model_id, "horizon": s.horizon, "context": s.context, "nw_lag": lag,
        "created_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "folds": folds,
    }

    _print_report(console, result, sym_table)
    s.reports_dir.mkdir(parents=True, exist_ok=True)
    stem = f"gate_{s.model_tag()}__{version}__{s.config_tag()}"
    (s.reports_dir / f"{stem}.json").write_text(json.dumps(result, indent=2, default=float))
    (s.reports_dir / f"{stem}.md").write_text(_markdown(result, sym_table))
    sym_table.to_csv(s.reports_dir / f"{stem}_per_symbol.csv", index=False)
    console.print(f"Report written → {s.reports_dir / (stem + '.md')}")
    return result


# ---- presentation --------------------------------------------------------------

def _fmt(x, pct=False, nd=3):
    if x is None or (isinstance(x, float) and not np.isfinite(x)):
        return "—"
    return f"{x*100:+.1f}%" if pct else f"{x:.{nd}f}"


def _print_report(console: Console, res: dict, sym: pd.DataFrame) -> None:
    colour = "green" if res["verdict"] == "PASS" else "red"
    console.rule(f"[bold {colour}]GATE: {res['verdict']}[/]")
    console.print(f"{res['model_id']} · context {res['context']} · horizon {res['horizon']} trading days · "
                  f"dataset {res['dataset_version']}\n")

    # One plain sentence per fold first, so the result reads even in a narrow terminal.
    for name, f in res["folds"].items():
        lo, hi = f["excess_acc_ci"]
        mark = "[green]pass[/]" if f["direction_pass"] else "[red]no skill[/]"
        console.print(f"[bold]{name:<11}[/] {f['n_forecasts']:>6,} forecasts · direction {_fmt(f['excess_acc'], pct=True)} "
                      f"over always-up (CI {_fmt(lo, pct=True)} … {_fmt(hi, pct=True)}) → {mark}; "
                      f"skill {_fmt(f['skill_median'], pct=True)}; coverage {_fmt(f['coverage'], pct=True)}; DM p {_fmt(f['dm_p'], nd=2)}")
    console.print()

    t = Table(show_lines=False, pad_edge=False, padding=(0, 1))
    cols = [("fold", "left"), ("fcasts", "right"), ("excess", "right"), ("CI 95%", "right"),
            ("base", "right"), ("skill", "right"), ("cover", "right"), ("DM p", "right"), ("pass", "center")]
    for col, just in cols:
        t.add_column(col, justify=just, no_wrap=True)
    for name, f in res["folds"].items():
        lo, hi = f["excess_acc_ci"]
        t.add_row(name.split(" ")[0], f"{f['n_forecasts']:,}", _fmt(f["excess_acc"], pct=True),
                  f"{_fmt(lo, pct=True)}…{_fmt(hi, pct=True)}", _fmt(f["base_rate"], pct=True),
                  _fmt(f["skill_median"], pct=True), _fmt(f["coverage"], pct=True), _fmt(f["dm_p"], nd=2),
                  "[green]yes[/]" if f["direction_pass"] else "[red]no[/]")
    console.print(t)
    console.print("[dim]F0 = 2020–21, F1 = 2022–23, F2 = 2024–26, ALL = every origin · excess = directional accuracy "
                  "minus the always-up base rate · base = share of periods that went up · cover = share inside "
                  "q10–q90 (aim 80%) · full table incl. raw accuracy and origin counts in the report files.[/]")

    console.print("[bold]How to read this[/]")
    console.print("• excess acc = how often the model's up/down call was right, minus the always-up base rate, "
                  "on the same dates. Skill looks like a CI entirely above 0 in every fold.")
    console.print("• skill = 1 − model error / 'no change' error, median across symbols. Positive means the "
                  "point forecast beat doing nothing.")
    console.print("• coverage should be near 80%. Far above: bands too wide to size with. Far below: overconfident.")
    console.print("• DM p = one-sided Diebold–Mariano p-value (Newey–West) that the model's errors are smaller "
                  "than persistence's, on per-origin averages. Below 0.05 is meaningful.")

    a = res["folds"]["ALL"]
    console.print()
    if res["direction_pass"]:
        console.print("[bold green]Directional skill detected in every fold.[/] Phase 4a (directional long-short) "
                      "is unlocked — but re-run on a second, held-out universe before believing it.")
    else:
        console.print("[bold red]No directional skill over the always-up base rate.[/] Do not build a strategy "
                      "that bets on the forecast's direction (Phase 4a stays locked).")
    if res["unlock_4b"]:
        console.print(f"[green]Point forecasts beat persistence for the median symbol (skill {_fmt(a['skill_median'], pct=True)}).[/] "
                      "Phase 4b (uncertainty-aware allocation) is worth testing.")
    else:
        console.print(f"[yellow]Point forecasts do not beat 'no change' for the median symbol (skill {_fmt(a['skill_median'], pct=True)}).[/] "
                      "Phase 4b would be relying on the bands alone; check coverage first.")
    console.print(f"Symbols whose forecast errors beat persistence after FDR: "
                  f"[bold]{a['symbols_beating_persistence_fdr']}[/] of {a['n_symbols']}.")

    top = sym.head(8)
    t2 = Table(title="Per-symbol (best 8 by excess accuracy) — full table in the CSV report")
    for col in ["symbol", "n", "excess acc", "skill", "coverage", "DM p", "FDR"]:
        t2.add_column(col, justify="right" if col != "symbol" else "left")
    for r in top.itertuples():
        t2.add_row(r.symbol, str(r.n), _fmt(r.excess_acc, pct=True), _fmt(r.skill, pct=True),
                   _fmt(r.coverage, pct=True), _fmt(r.dm_p), "✓" if r.dm_fdr_pass else "")
    console.print(t2)


def _markdown(res: dict, sym: pd.DataFrame) -> str:
    L = [f"# Gate report — {res['verdict']}", "",
         f"- Model: `{res['model_id']}` · context {res['context']} · horizon {res['horizon']} trading days",
         f"- Dataset: `{res['dataset_version']}` · config `{res['config']}` · created {res['created_utc']}",
         f"- Directional pass (all folds): **{res['direction_pass']}** · 4b unlock (median skill > 0): **{res['unlock_4b']}**",
         "", "| fold | forecasts | origins | excess acc | 95% CI | acc | base rate | skill (median) | coverage | DM p | pass |",
         "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|:--:|"]
    for name, f in res["folds"].items():
        lo, hi = f["excess_acc_ci"]
        L.append(f"| {name} | {f['n_forecasts']:,} | {f['n_origins']} | {_fmt(f['excess_acc'], pct=True)} | "
                 f"[{_fmt(lo, pct=True)}, {_fmt(hi, pct=True)}] | {_fmt(f['acc'], pct=True)} | {_fmt(f['base_rate'], pct=True)} | "
                 f"{_fmt(f['skill_median'], pct=True)} | {_fmt(f['coverage'], pct=True)} | {_fmt(f['dm_p'])} | "
                 f"{'yes' if f['direction_pass'] else 'no'} |")
    L += ["", "## Per-symbol", "", "| symbol | n | excess acc | skill | coverage | DM p | FDR |", "|---|---:|---:|---:|---:|---:|:--:|"]
    for r in sym.itertuples():
        L.append(f"| {r.symbol} | {r.n} | {_fmt(r.excess_acc, pct=True)} | {_fmt(r.skill, pct=True)} | "
                 f"{_fmt(r.coverage, pct=True)} | {_fmt(r.dm_p)} | {'✓' if r.dm_fdr_pass else ''} |")
    L += ["", "## Definitions", "",
          "- **excess acc**: P(model direction correct) − P(went up), same dates. Per-origin cross-sectional average; "
          "CI by circular block bootstrap.",
          "- **skill**: 1 − MAE(model) / MAE(persistence), per symbol; median shown.",
          "- **coverage**: share of realised returns inside the model's [q10, q90] band; nominal 80%.",
          "- **DM p**: one-sided Diebold–Mariano (Newey–West) p-value that model MAE < persistence MAE, on per-origin averages.",
          "", "_Not investment advice. Zero-shot forecasts are expected to fail this gate; that is the point of running it._"]
    return "\n".join(L) + "\n"
