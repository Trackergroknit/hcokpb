# free signals: https://194-242-56-10.sslip.io/m/gh
"""Settings and folder layout.

Everything the tool downloads or produces lives under ``<project>/data/``:

    data/frozen/<version>/      the frozen dataset (prices, membership, covariates, manifest)
    data/cache/forecasts/       TimesFM forecasts, one Parquet file per (dataset, config)
    data/reports/               gate reports (Markdown + JSON)

A *version* is a dated folder such as ``2026-09-06_yfinance``. Freezing twice on the
same day resumes the same folder; a new day makes a new folder, so vintages never mix.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

# The 11 SPDR sector ETFs plus SPY as the benchmark / trading calendar.
SECTOR_ETFS = ["XLB", "XLC", "XLE", "XLF", "XLI", "XLK", "XLP", "XLRE", "XLU", "XLV", "XLY"]
BENCHMARK = "SPY"

# Quick mode: a handful of large, liquid names so the whole pipeline runs in minutes.
QUICK_TICKERS = ["AAPL", "MSFT", "JPM", "XOM", "JNJ", "PG", "NVDA", "KO"]
QUICK_TICKERS_INDIA = ["RELIANCE", "HDFCBANK", "TCS", "INFY", "ICICIBANK", "ITC", "LT", "BHARTIARTL"]

# Everything that differs between markets lives here and is copied into each frozen dataset
# as market.json, so the later commands never need to be told which market they are on.
MARKETS = {
    "us": {
        "label": "United States", "suffix": "", "calendar": "SPY", "benchmark": "SPY",
        "etfs": SECTOR_ETFS + [BENCHMARK], "currency": "USD", "currency_symbol": "$",
        "cost_bps_default": 10.0, "vix": "cboe", "rf": "french", "universe": "sp100",
        "membership": "sp500_pit",
        "tax_note": "Monthly rebalancing realises short-term gains (ordinary income rates).",
    },
    "india": {
        # Benchmark is the NIFTY 50 price index: Yahoo's NIFTYBEES.NS history is corrupted by the ETF's
        # 2022 face-value change, and the index has no such glitch (it omits the ~1.3% dividend yield).
        "label": "India (NSE)", "suffix": ".NS", "calendar": "^NSEI", "benchmark": "^NSEI",
        "etfs": ["NIFTYBEES.NS"], "currency": "INR", "currency_symbol": "₹",
        "cost_bps_default": 15.0, "vix": "^INDIAVIX", "rf": "fred:IRSTCI01INM156N", "universe": "nifty50",
        "membership": "date_added",
        "tax_note": "STT ≈ 0.1% on each delivery leg is inside the 15 bps default; monthly rebalancing realises "
                    "short-term gains (20%); holdings over a year get the 12.5% long-term rate.",
    },
}


def project_root() -> Path:
    """Find the project folder (the one holding pyproject.toml), or honour ALPHAGATE_HOME."""
    env = os.environ.get("ALPHAGATE_HOME")
    if env:
        return Path(env).expanduser().resolve()
    here = Path.cwd().resolve()
    for cand in [here, *here.parents]:
        if (cand / "pyproject.toml").exists() and (cand / "src" / "alphagate").exists():
            return cand
    # Installed as a package somewhere else: fall back to the package's own parent.
    pkg = Path(__file__).resolve().parents[2]
    if (pkg / "pyproject.toml").exists():
        return pkg
    return here


@dataclass
class Settings:
    root: Path = field(default_factory=project_root)
    quick: bool = False
    market: str = "us"           # us | india — only `freeze` needs it; datasets remember their market

    # Phase 1 — data
    start_date: str = "2005-01-01"

    # Phase 2 — forecasts
    context: int = 512          # trading days of history the model sees (≈ 2 years)
    horizon: int = 21           # trading days ahead (≈ 1 month)
    origin_freq: str = "W-FRI"  # how often we ask for a forecast: every Friday close
    origins_start: str = "2010-01-01"
    min_context: int = 128      # skip an origin if the stock has fewer than this many days of history
    model_id: str = "google/timesfm-2.5-200m-pytorch"
    device: str = "auto"        # auto → Apple GPU (mps) if available, else cpu
    batch_size: int = 32

    def __post_init__(self) -> None:
        load_dotenv(self.root / ".env")
        if self.quick:
            self.start_date = "2014-01-01"
            self.origin_freq = "MS"          # month start
            self.origins_start = "2016-01-01"

    # ---- folders -------------------------------------------------------------
    @property
    def data_dir(self) -> Path:
        return self.root / "data"

    @property
    def frozen_dir(self) -> Path:
        return self.data_dir / "frozen"

    @property
    def cache_dir(self) -> Path:
        return self.data_dir / "cache"

    @property
    def reports_dir(self) -> Path:
        return self.data_dir / "reports"

    @property
    def seeds_dir(self) -> Path:
        return self.root / "seeds"

    # ---- keys ----------------------------------------------------------------
    @property
    def tiingo_key(self) -> str:
        return os.environ.get("TIINGO_API_KEY", "").strip()

    # ---- naming --------------------------------------------------------------
    def config_tag(self) -> str:
        return f"c{self.context}_h{self.horizon}_{self.origin_freq.lower().replace('-', '')}"

    def model_tag(self) -> str:
        return self.model_id.split("/")[-1]

    def latest_version(self) -> str | None:
        p = self.frozen_dir / "LATEST"
        if p.exists():
            v = p.read_text().strip()
            if (self.frozen_dir / v).exists():
                return v
        return None
