"""The `alphagate` command line. Run `alphagate --help` or `alphagate <command> --help`."""

from __future__ import annotations

import json
import time
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from . import __version__
from .config import MARKETS, Settings
from .glossary import GLOSSARY, lookup
from .model import license_note, resolve_model

app = typer.Typer(
    add_completion=False,
    rich_markup_mode="rich",
    help=(
        "[bold]TimesFM Alpha Gate[/] — find out whether TimesFM forecasts know anything about your "
        "stocks [italic]before[/] any money moves, then decide how much to hold.\n\n"
        "The happy path, in order:\n"
        "  1. [cyan]doctor[/]    check the machine\n"
        "  2. [cyan]smoke[/]     download the model once and prove it runs\n"
        "  3. [cyan]freeze[/]    download and hash the data ([cyan]--quick[/] for a 5-minute sample, [cyan]--market india[/] for NSE)\n"
        "  4. [cyan]forecast[/]  make every forecast once and cache it\n"
        "  5. [cyan]gate[/]      score the forecasts honestly → PASS / FAIL\n"
        "  6. [cyan]compare[/]   put several gate runs side by side\n"
        "  7. [cyan]allocate[/]  Phase 4b: how much of a basket to hold, with a dashboard\n\n"
        "Type [cyan]alphagate glossary[/] for plain-English definitions of every term you will see."
    ),
)
console = Console()

MODEL_HELP = "Which TimesFM: 2.5 (default, Apache-2.0, tradeable) or 3.0 (non-commercial: evaluation only)."


def _settings(quick: bool, model: str = "2.5", **over) -> Settings:
    s = Settings(quick=quick)
    s.model_id = resolve_model(model)
    for k, v in over.items():
        if v is not None:
            setattr(s, k, v)
    note = license_note(s.model_id)
    if note:
        console.print(f"[yellow]⚠ {note}[/]")
    return s


@app.callback(invoke_without_command=True)
def _root(ctx: typer.Context, version: bool = typer.Option(False, "--version", help="Show version and exit.")):
    if version:
        console.print(f"alphagate {__version__}")
        raise typer.Exit()
    if ctx.invoked_subcommand is None:
        console.print(ctx.get_help())


@app.command()
def doctor():
    """Check Python, PyTorch, the Apple GPU, memory, disk, internet and keys. Safe to run any time."""
    from .doctor import run_doctor

    ok = run_doctor(Settings(), console)
    raise typer.Exit(0 if ok else 1)


@app.command()
def smoke(
    device: str = typer.Option("auto", help="auto | mps | cpu"),
    model: str = typer.Option("2.5", help=MODEL_HELP),
    parity: bool = typer.Option(False, help="Also run on CPU and report the largest difference vs the GPU."),
):
    """Download the model (once) and forecast a sine wave to prove everything works."""
    import numpy as np

    from .model import forecast_many, load_model

    s = _settings(False, model)
    console.print(f"Loading {s.model_id} on [bold]{device}[/] … (first run downloads the weights)")
    t0 = time.time()
    m = load_model(s.model_id, device=device, max_context=512, horizon=21)
    console.print(f"Loaded on [bold]{m.alphagate_device}[/] in {time.time()-t0:.1f}s")

    x = np.sin(np.linspace(0, 20, 400)) + np.linspace(0, 1, 400)
    t0 = time.time()
    point, q = forecast_many(m, [x] * 8, horizon=21)
    dt_ = time.time() - t0
    console.print(f"8 forecasts of 21 steps in {dt_:.2f}s → point {point.shape}, quantiles {q.shape}")
    t = Table(title="First forecast (steps 1–5)")
    for c in ["step", "q10", "q50 (median)", "q90"]:
        t.add_column(c, justify="right")
    for h in range(5):
        t.add_row(str(h + 1), f"{q[0,h,1]:.3f}", f"{q[0,h,5]:.3f}", f"{q[0,h,9]:.3f}")
    console.print(t)
    if parity and m.alphagate_device != "cpu":
        mc = load_model(s.model_id, device="cpu", max_context=512, horizon=21)
        pc, qc = forecast_many(mc, [x] * 8, horizon=21)
        console.print(f"Max |GPU − CPU| difference: point {np.abs(point-pc).max():.2e}, quantiles {np.abs(q-qc).max():.2e} "
                      "(anything below ~1e-3 is fine)")
    console.print("[green]Smoke test passed.[/] Next: [cyan]alphagate freeze --quick[/]")


@app.command()
def freeze(
    provider: str = typer.Option("yfinance", help="yfinance (no key, fast) or tiingo (free key, keeps delisted names; US only)."),
    market: str = typer.Option("us", help="us (S&P 100 + sector ETFs) or india (NIFTY 50 on NSE)."),
    universe: Optional[str] = typer.Option(None, help="india: nifty50 (default) or nifty100 (adds NIFTY Next 50)."),
    quick: bool = typer.Option(False, help="8 big stocks + ETFs from 2014 — runs in a couple of minutes."),
    start: Optional[str] = typer.Option(None, help="First date to download, e.g. 2005-01-01."),
    add: Optional[str] = typer.Option(None, help="Extra symbols, comma-separated, e.g. TSLA,BRK.B (india: plain NSE symbols)."),
    verify_only: bool = typer.Option(False, help="Re-hash the latest frozen dataset and report any changed files."),
):
    """Download prices, index membership and covariates into a dated, hashed folder (Phase 1)."""
    from .data.freeze import run_freeze, verify

    if market not in MARKETS:
        console.print(f"[red]Unknown market {market!r}. Choose one of: {', '.join(MARKETS)}[/]"); raise typer.Exit(1)
    s = _settings(quick, start_date=start, market=market)
    if verify_only:
        v = s.latest_version()
        if not v:
            console.print("[red]No frozen dataset yet.[/]"); raise typer.Exit(1)
        bad = verify(s, v)
        console.print(f"[green]{v}: intact[/]" if not bad else "[red]" + "\n".join(bad) + "[/]")
        raise typer.Exit(0 if not bad else 1)
    extra = [x.strip() for x in add.split(",")] if add else None
    version = run_freeze(s, provider, console, extra=extra, universe_name=universe)
    console.print(f"Next: [cyan]alphagate forecast{' --quick' if quick else ''} --dataset {version}[/]")


@app.command()
def forecast(
    quick: bool = typer.Option(False, help="Use the quick settings (monthly origins from 2016)."),
    model: str = typer.Option("2.5", help=MODEL_HELP),
    dataset: Optional[str] = typer.Option(None, help="Frozen dataset version; default = latest."),
    device: str = typer.Option("auto", help="auto | mps | cpu"),
    context: Optional[int] = typer.Option(None, help="Trading days of history the model sees (default 512)."),
    horizon: Optional[int] = typer.Option(None, help="Trading days ahead (default 21)."),
    symbols: Optional[str] = typer.Option(None, help="Only these symbols, comma-separated."),
):
    """Make every forecast once and store it (Phase 2). Resumable; re-running only fills gaps."""
    from .forecast.cache import run_forecast

    s = _settings(quick, model, context=context, horizon=horizon)
    version = dataset or s.latest_version()
    if not version:
        console.print("[red]No frozen dataset. Run `alphagate freeze --quick` first.[/]"); raise typer.Exit(1)
    syms = [x.strip().upper() for x in symbols.split(",")] if symbols else None
    run_forecast(s, version, console, device=device, symbols=syms)
    flags = (" --quick" if quick else "") + (f" --model {model}" if model != "2.5" else "") + f" --dataset {version}"
    console.print(f"Next: [cyan]alphagate gate{flags}[/]")


@app.command()
def gate(
    quick: bool = typer.Option(False, help="Use the quick settings (must match how you ran forecast)."),
    model: str = typer.Option("2.5", help=MODEL_HELP),
    dataset: Optional[str] = typer.Option(None, help="Frozen dataset version; default = latest."),
    context: Optional[int] = typer.Option(None),
    horizon: Optional[int] = typer.Option(None),
):
    """Score the cached forecasts against honest baselines and print PASS / FAIL (Phase 3)."""
    from .forecast.cache import cache_path
    from .gate.run import run_gate

    s = _settings(quick, model, context=context, horizon=horizon)
    version = dataset or s.latest_version()
    if not version:
        console.print("[red]No frozen dataset.[/]"); raise typer.Exit(1)
    cf = cache_path(s, version)
    if not cf.exists():
        flags = (" --quick" if quick else "") + (f" --model {model}" if model != "2.5" else "")
        console.print(f"[red]No forecast cache at {cf}. Run `alphagate forecast{flags} --dataset {version}` first.[/]")
        raise typer.Exit(1)
    res = run_gate(s, version, cf, console)
    raise typer.Exit(0 if res["verdict"] == "PASS" else 2)


@app.command()
def compare():
    """Put every gate report side by side: model, dataset, config, headline numbers, verdict."""
    s = Settings()
    files = sorted(s.reports_dir.glob("gate_*.json")) if s.reports_dir.exists() else []
    if not files:
        console.print("[red]No gate reports yet.[/] Run `alphagate gate` first."); raise typer.Exit(1)
    t = Table(title="Gate runs — overall (ALL) numbers", pad_edge=False, padding=(0, 1))
    for col, just in [("model", "left"), ("dataset", "left"), ("config", "left"), ("fcasts", "right"),
                      ("excess", "right"), ("CI 95%", "right"), ("skill", "right"), ("cover", "right"),
                      ("DM p", "right"), ("FDR", "right"), ("verdict", "center")]:
        t.add_column(col, justify=just, no_wrap=col not in ("dataset",))
    for f in files:
        r = json.loads(f.read_text())
        a = r["folds"]["ALL"]
        lo, hi = a["excess_acc_ci"]
        v = r["verdict"]
        model_short = r["model_id"].split("/")[-1].replace("timesfm-", "").replace("-pytorch", "")
        t.add_row(model_short, r["dataset_version"].replace("_", " "), r["config"],
                  f"{a['n_forecasts']:,}", f"{a['excess_acc']*100:+.1f}%", f"{lo*100:+.1f}%…{hi*100:+.1f}%",
                  f"{a['skill_median']*100:+.1f}%", f"{a['coverage']*100:.1f}%", f"{a['dm_p']:.2f}",
                  f"{a['symbols_beating_persistence_fdr']}/{a['n_symbols']}",
                  f"[green]{v}[/]" if v == "PASS" else f"[red]{v}[/]")
    console.print(t)
    console.print("[dim]excess = directional accuracy − always-up base rate · skill = 1 − model MAE / persistence MAE "
                  "(median symbol) · cover = share inside q10–q90 (aim 80%) · FDR = symbols beating persistence after "
                  "Benjamini–Hochberg. Quick and full datasets are not comparable with each other.[/]")


@app.command()
def allocate(
    basket: str = typer.Option("stocks", help="stocks = the index names (default); etf = the US sector ETFs."),
    max_names: Optional[int] = typer.Option(None, "--max-names", help="Hold at most this many names (e.g. 20). Practical for a personal account."),
    symbols: Optional[str] = typer.Option(None, help="A hand-picked basket, comma-separated (must be in the frozen dataset)."),
    target_vol: float = typer.Option(0.12, help="Annualised volatility you are willing to live with (0.12 = 12%)."),
    cost_bps: Optional[float] = typer.Option(None, help="Trading cost per traded unit, in bps. Default: 10 (US), 15 (India, incl. STT)."),
    construction: str = typer.Option("invvol", help="invvol (inverse volatility) or minvar (minimum variance)."),
    meter: str = typer.Option("blend", help="Headline nervousness meter: ewma | vix | timesfm | blend (all four are always compared)."),
    start: str = typer.Option("2011-01-01", help="First rebalance date."),
    quick: bool = typer.Option(False, help="Use the quick dataset/cache settings."),
    model: str = typer.Option("2.5", help="Which model's forecast cache feeds the TimesFM band meter."),
    dataset: Optional[str] = typer.Option(None, help="Frozen dataset version; default = latest."),
    repair_jumps: bool = typer.Option(False, "--repair-jumps", help="Neutralise isolated one-day moves beyond ±40% (unadjusted splits/demergers in Yahoo data)."),
    open_browser: bool = typer.Option(False, "--open", help="Open the dashboard when done."),
):
    """Phase 4b: decide how much of a basket to hold from how wobbly next month looks. Writes a dashboard."""
    import subprocess

    from .allocate.backtest import AllocConfig
    from .allocate.run import run_allocate
    from .data.universe import load_market

    s = _settings(quick, model)
    version = dataset or s.latest_version()
    if not version:
        console.print("[red]No frozen dataset. Run `alphagate freeze` first.[/]"); raise typer.Exit(1)
    mk = load_market(s.frozen_dir / version)
    if cost_bps is None:
        cost_bps = float(mk.get("cost_bps_default", 10.0))
    syms = [x.strip().upper() for x in symbols.split(",")] if symbols else None
    if basket == "etf" and not syms:
        caps = {"name_cap": 0.25, "sector_cap": None}
    else:
        caps = {"name_cap": 0.10 if (max_names or syms) else 0.05, "sector_cap": 0.30}
    cfg = AllocConfig(basket=basket, target_vol=target_vol, cost_bps=cost_bps, construction=construction,
                      headline=meter, start=start, horizon=s.horizon, max_names=max_names, symbols=syms,
                      repair_jumps=repair_jumps, **caps)
    res = run_allocate(s, version, cfg, console)
    if open_browser:
        subprocess.run(["open", res["_files"]["html"]], check=False)


@app.command()
def dashboard(
    report: Optional[str] = typer.Argument(None, help="Path to an allocate_*.json report; default = newest."),
    open_browser: bool = typer.Option(True, "--open/--no-open", help="Open in the browser."),
):
    """Rebuild the 4b dashboard HTML from a saved JSON report and open it."""
    import subprocess
    from pathlib import Path

    from .allocate.dashboard import render_dashboard

    s = Settings()
    if report:
        p = Path(report)
    else:
        files = sorted(s.reports_dir.glob("allocate_*.json"), key=lambda x: x.stat().st_mtime) if s.reports_dir.exists() else []
        if not files:
            console.print("[red]No allocate reports yet. Run `alphagate allocate`.[/]"); raise typer.Exit(1)
        p = files[-1]
    out = p.with_name("dashboard_" + p.stem + ".html")
    out.write_text(render_dashboard(json.loads(p.read_text())))
    console.print(f"Dashboard → {out}")
    if open_browser:
        subprocess.run(["open", str(out)], check=False)


@app.command()
def status():
    """Show what exists: frozen datasets, forecast caches, reports."""
    from .data.universe import load_market

    s = Settings()
    t = Table(title="alphagate status")
    t.add_column("what"); t.add_column("where / detail")
    latest = s.latest_version()
    if s.frozen_dir.exists():
        for v in sorted(p.name for p in s.frozen_dir.iterdir() if p.is_dir()):
            n = len(list((s.frozen_dir / v / "prices").glob("*.parquet")))
            mk = load_market(s.frozen_dir / v)
            t.add_row(f"dataset {'(latest) ' if v == latest else ''}", f"{v} — {mk['label']} — {n} price files")
    fc = s.cache_dir / "forecasts"
    if fc.exists():
        for p in sorted(fc.rglob("*.parquet")):
            t.add_row("forecast cache", f"{p.relative_to(s.data_dir)} — {p.stat().st_size/2**20:.1f} MB")
    if s.reports_dir.exists():
        for p in sorted(s.reports_dir.glob("*.md")):
            t.add_row("report", str(p.relative_to(s.data_dir)))
        for p in sorted(s.reports_dir.glob("dashboard_*.html")):
            t.add_row("dashboard", str(p.relative_to(s.data_dir)))
    if t.row_count == 0:
        t.add_row("nothing yet", "start with `alphagate doctor`")
    console.print(t)


@app.command()
def glossary(term: Optional[str] = typer.Argument(None, help="A term to explain; omit to list all.")):
    """Plain-English definitions of every term this tool prints."""
    if term:
        hit = lookup(term)
        if not hit:
            console.print(f"[red]No entry for '{term}'.[/] Try `alphagate glossary` to list all terms.")
            raise typer.Exit(1)
        k, v = hit
        console.print(f"[bold]{k}[/]\n{v}")
        return
    for k, v in GLOSSARY.items():
        console.print(f"[bold cyan]{k}[/]\n  {v}\n")


if __name__ == "__main__":
    app()
