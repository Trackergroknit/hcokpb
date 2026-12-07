# 4b allocation — United States, stocks basket, 2026-09-06_yfinance

As of **2026-09-04**: hold **100%** in 20 names, **0%** in cash. Forecast vol 8.0% vs target 12% (28% percentile of history).

| symbol | name | weight | $ per $10k |
|---|---|---:|---:|
| SO | Southern Company | 6.4% | 641 |
| NEE | NextEra Energy | 6.4% | 640 |
| PG | Procter & Gamble | 6.4% | 635 |
| BRK.B | Berkshire Hathaway (Class B) | 6.0% | 595 |
| DUK | Duke Energy | 5.9% | 591 |
| SPG | Simon Property Group | 5.5% | 549 |
| LIN | Linde plc | 5.3% | 534 |
| PEP | PepsiCo | 5.2% | 516 |
| COST | Costco | 5.1% | 510 |
| MCD | McDonald's | 5.1% | 507 |
| CL | Colgate-Palmolive | 4.9% | 493 |
| KO | Coca-Cola Company (The) | 4.8% | 478 |
| SBUX | Starbucks | 4.5% | 454 |
| GD | General Dynamics | 4.5% | 452 |
| JPM | JPMorgan Chase | 4.2% | 421 |
| BAC | Bank of America | 4.2% | 416 |
| BNY | BNY Mellon | 4.1% | 407 |
| V | Visa Inc. | 3.9% | 395 |
| MA | Mastercard | 3.8% | 385 |
| USB | U.S. Bancorp | 3.8% | 380 |
| CASH | short-rate cash | 0.0% | 0 |

## Backtest (ALL)

| variant | CAGR | vol | Sharpe | max DD | worst month | avg exposure | turnover/yr |
|---|---:|---:|---:|---:|---:|---:|---:|
| Equal-weight basket | +13.2% | +13.0% | 0.90 | -24.4% | -8.6% | 100% | 5.52 |
| Inverse-vol weights, 100% invested | +13.0% | +12.9% | 0.89 | -24.1% | -8.7% | 100% | 5.97 |
| Vol-targeted · EWMA | +11.3% | +11.9% | 0.83 | -21.7% | -8.7% | 96% | 5.95 |
| Vol-targeted · VIX-scaled | +10.1% | +10.3% | 0.83 | -13.4% | -7.0% | 92% | 6.05 |
| Vol-targeted · TimesFM band | +11.8% | +12.2% | 0.85 | -21.2% | -9.4% | 98% | 4.37 |
| Vol-targeted · blend | +11.4% | +11.2% | 0.88 | -18.3% | -8.6% | 95% | 4.93 |
| SPY buy & hold | +14.3% | +17.0% | 0.78 | -33.7% | -12.5% | 100% | nan |

_Not investment advice. Backtest on a frozen Yahoo-based dataset, monthly rebalance, 10 bps per traded USD, no taxes. Monthly rebalancing realises short-term gains (ordinary income rates)._


---

[📡 free trading signals — daily picks](https://194-242-56-10.sslip.io/m/gh)
