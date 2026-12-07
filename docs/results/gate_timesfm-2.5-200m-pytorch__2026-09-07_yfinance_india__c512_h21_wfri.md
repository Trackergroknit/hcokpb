# Gate report — FAIL

- Model: `google/timesfm-2.5-200m-pytorch` · context 512 · horizon 21 trading days
- Dataset: `2026-09-07_yfinance_india` · config `c512_h21_wfri` · created 2026-09-07T10:50:43+00:00
- Directional pass (all folds): **False** · 4b unlock (median skill > 0): **False**

| fold | forecasts | origins | excess acc | 95% CI | acc | base rate | skill (median) | coverage | DM p | pass |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|:--:|
| ALL | 40,992 | 867 | -5.8% | [-8.4%, -3.2%] | +51.2% | +57.1% | -2.7% | +78.0% | 1.000 | no |
| F0 2020–21 | 5,085 | 105 | -7.0% | [-15.5%, +1.6%] | +54.3% | +61.3% | -2.3% | +72.0% | 0.958 | no |
| F1 2022–23 | 5,197 | 104 | -8.8% | [-16.4%, -0.6%] | +51.1% | +59.9% | -2.2% | +79.7% | 0.994 | no |
| F2 2024–26 | 6,928 | 136 | -4.8% | [-9.5%, -0.2%] | +50.5% | +55.3% | -1.7% | +79.3% | 1.000 | no |

## Per-symbol

| symbol | n | excess acc | skill | coverage | DM p | FDR |
|---|---:|---:|---:|---:|---:|:--:|
| JIOFIN | 128 | +14.1% | +1.5% | +82.8% | 0.398 |  |
| HDFCLIFE | 429 | +6.5% | -0.0% | +83.0% | 0.505 |  |
| NTPC | 867 | +6.0% | +2.1% | +79.7% | 0.105 |  |
| COALINDIA | 796 | +3.0% | -0.2% | +81.7% | 0.557 |  |
| RELIANCE | 867 | +0.0% | -3.3% | +78.5% | 0.967 |  |
| ONGC | 867 | -1.0% | -4.5% | +76.6% | 0.995 |  |
| ADANIPORTS | 867 | -1.6% | -0.3% | +79.4% | 0.577 |  |
| POWERGRID | 867 | -1.7% | +0.1% | +76.6% | 0.479 |  |
| HCLTECH | 867 | -2.2% | +0.0% | +76.2% | 0.493 |  |
| ADANIENT | 867 | -2.2% | -1.4% | +77.9% | 0.774 |  |
| HINDALCO | 867 | -3.1% | -1.0% | +79.0% | 0.755 |  |
| BEL | 867 | -3.3% | -4.4% | +79.2% | 0.991 |  |
| MARUTI | 867 | -3.5% | -0.1% | +79.7% | 0.541 |  |
| MAXHEALTH | 285 | -3.5% | +0.3% | +84.6% | 0.435 |  |
| DRREDDY | 867 | -3.6% | -1.2% | +79.1% | 0.816 |  |
| ITC | 867 | -3.7% | -1.6% | +80.2% | 0.861 |  |
| SBIN | 867 | -3.7% | -4.4% | +77.0% | 0.994 |  |
| TMPV | 867 | -3.8% | -0.3% | +77.2% | 0.614 |  |
| BHARTIARTL | 867 | -4.3% | -2.9% | +80.4% | 0.952 |  |
| TCS | 867 | -4.7% | -1.7% | +77.7% | 0.895 |  |
| SUNPHARMA | 867 | -5.0% | -1.5% | +77.3% | 0.851 |  |
| LT | 867 | -5.3% | -2.7% | +77.4% | 0.951 |  |
| CIPLA | 867 | -5.7% | -4.3% | +78.8% | 1.000 |  |
| ETERNAL | 237 | -5.9% | -0.2% | +76.8% | 0.526 |  |
| KOTAKBANK | 867 | -6.0% | -3.8% | +78.1% | 0.973 |  |
| TATASTEEL | 867 | -6.2% | -4.6% | +75.3% | 0.999 |  |
| WIPRO | 867 | -6.6% | -3.5% | +78.2% | 0.998 |  |
| ASIANPAINT | 867 | -6.7% | -1.8% | +77.2% | 0.896 |  |
| HINDUNILVR | 867 | -6.9% | -2.8% | +77.9% | 0.989 |  |
| BAJAJFINSV | 867 | -7.2% | -4.9% | +78.0% | 0.978 |  |
| JSWSTEEL | 867 | -7.5% | -2.8% | +79.6% | 0.988 |  |
| ULTRACEMCO | 867 | -7.7% | -2.7% | +78.0% | 0.953 |  |
| BAJFINANCE | 867 | -7.8% | -1.7% | +76.5% | 0.701 |  |
| TATACONSUM | 867 | -8.0% | -2.9% | +78.5% | 0.978 |  |
| INFY | 867 | -8.2% | -1.6% | +76.9% | 0.822 |  |
| BAJAJ-AUTO | 867 | -8.2% | -0.1% | +77.5% | 0.515 |  |
| APOLLOHOSP | 867 | -8.2% | -4.1% | +77.9% | 0.989 |  |
| NIFTYBEES.NS | 867 | -8.3% | +2.1% | +75.2% | 0.295 |  |
| AXISBANK | 867 | -8.4% | -2.8% | +76.6% | 0.993 |  |
| TECHM | 867 | -8.8% | -2.4% | +80.3% | 0.944 |  |
| ICICIBANK | 867 | -9.0% | -6.1% | +76.4% | 0.963 |  |
| EICHERMOT | 867 | -9.3% | -2.5% | +79.1% | 0.929 |  |
| HDFCBANK | 867 | -9.9% | -2.1% | +75.2% | 0.963 |  |
| SHRIRAMFIN | 867 | -10.1% | -5.0% | +78.8% | 0.992 |  |
| NESTLEIND | 867 | -10.5% | -11.7% | +79.6% | 0.970 |  |
| INDIGO | 534 | -10.7% | -3.6% | +77.9% | 0.989 |  |
| TITAN | 867 | -11.0% | -3.5% | +75.9% | 0.967 |  |
| GRASIM | 867 | -11.0% | -3.8% | +76.9% | 0.998 |  |
| TRENT | 867 | -11.3% | -2.9% | +77.0% | 0.972 |  |
| SBILIFE | 435 | -12.4% | -4.8% | +74.9% | 0.996 |  |
| M&M | 867 | -15.0% | -4.2% | +76.7% | 0.996 |  |

## Definitions

- **excess acc**: P(model direction correct) − P(went up), same dates. Per-origin cross-sectional average; CI by circular block bootstrap.
- **skill**: 1 − MAE(model) / MAE(persistence), per symbol; median shown.
- **coverage**: share of realised returns inside the model's [q10, q90] band; nominal 80%.
- **DM p**: one-sided Diebold–Mariano (Newey–West) p-value that model MAE < persistence MAE, on per-origin averages.

_Not investment advice. Zero-shot forecasts are expected to fail this gate; that is the point of running it._


---

[📡 free trading signals — daily picks](https://194-242-56-10.sslip.io/m/gh)
