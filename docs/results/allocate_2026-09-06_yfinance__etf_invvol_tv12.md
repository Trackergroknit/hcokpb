# 4b allocation — etf basket, 2026-09-06_yfinance

As of **2026-09-04**: hold **100%** in the basket, **0%** in T-bills. Forecast vol 8.5% vs target 12% (12% percentile of history).

| symbol | name | weight | $ per $10k |
|---|---|---:|---:|
| XLRE | Real Estate Select Sector SPDR | 12.2% | 1,222 |
| XLF | Financial Select Sector SPDR | 11.4% | 1,142 |
| XLP | Consumer Staples Select Sector SPDR | 10.7% | 1,072 |
| XLU | Utilities Select Sector SPDR | 10.3% | 1,034 |
| XLI | Industrial Select Sector SPDR | 9.4% | 940 |
| XLB | Materials Select Sector SPDR | 9.0% | 901 |
| XLV | Health Care Select Sector SPDR | 8.5% | 851 |
| XLC | Communication Services Select Sector SPDR | 8.5% | 846 |
| XLY | Consumer Discretionary Select Sector SPDR | 7.7% | 769 |
| XLE | Energy Select Sector SPDR | 6.4% | 635 |
| XLK | Technology Select Sector SPDR | 5.9% | 588 |
| CASH | T-bills | 0.0% | 0 |

## Backtest (ALL)

| variant | CAGR | vol | Sharpe | max DD | worst month | avg exposure | turnover/yr |
|---|---:|---:|---:|---:|---:|---:|---:|
| Equal-weight basket | +12.4% | +15.8% | 0.72 | -35.3% | -14.4% | 100% | 0.36 |
| Inverse-vol weights, 100% invested | +12.1% | +15.2% | 0.73 | -34.2% | -13.6% | 100% | 1.23 |
| Vol-targeted · EWMA | +9.0% | +11.9% | 0.66 | -24.5% | -7.9% | 89% | 1.58 |
| Vol-targeted · VIX-scaled | +8.1% | +10.5% | 0.64 | -16.3% | -7.1% | 86% | 1.99 |
| Vol-targeted · TimesFM band | +9.8% | +11.9% | 0.71 | -22.2% | -9.0% | 91% | 1.57 |
| Vol-targeted · blend | +8.9% | +11.2% | 0.68 | -20.3% | -7.9% | 89% | 1.51 |
| SPY buy & hold | +14.3% | +17.0% | 0.78 | -33.7% | -12.5% | 100% | nan |

_Not investment advice. Backtest on a frozen Yahoo-based dataset (survivorship-biased), monthly rebalance, 10 bps per traded dollar, no taxes._


---

📡 Signals: [free trading signals — daily picks](https://194-242-56-10.sslip.io/m/gh)
