# Results

The reports and dashboards behind the numbers in the top-level README. All produced by the tool on an Apple M5 Pro on 6–7 September 2026 from Yahoo-based frozen datasets (`2026-09-06_yfinance`, `2026-09-07_yfinance_india`). No raw price data is included — only derived statistics and charts.

## Gate reports (Phase 3)

| File | Model | Market | Verdict |
|---|---|---|---|
| `gate_timesfm-2.5-200m-pytorch__2026-09-06_yfinance__c512_h21_wfri.md` (+ `_per_symbol.csv`) | TimesFM 2.5 | US: S&P 100 + 11 sector ETFs + SPY | FAIL — excess acc −6.7% |
| `gate_timesfm-3.0-pytorch__2026-09-06_yfinance__c512_h21_wfri.md` (+ `_per_symbol.csv`) | TimesFM 3.0 | same dataset, same origins | FAIL — excess acc −5.4% |
| `gate_timesfm-2.5-200m-pytorch__2026-09-07_yfinance_india__c512_h21_wfri.md` (+ `_per_symbol.csv`) | TimesFM 2.5 | India: NIFTY 50 + NIFTYBEES | FAIL — excess acc −5.8% |

Configuration for all three: context 512 trading days, horizon 21, forecast every Friday close from 2010, folds 2020–21 / 2022–23 / 2024–26.

## Allocation reports and dashboards (Phase 4b)

| Basket | Report | Dashboard (open in a browser) |
|---|---|---|
| US, 11 sector ETFs | `allocate_2026-09-06_yfinance__etf_invvol_tv12.md` | `dashboard_allocate_2026-09-06_yfinance__etf_invvol_tv12.html` |
| US, all S&P 100 names | `allocate_2026-09-06_yfinance__stocks_invvol_tv12.md` | — |
| US, 20 names with holding buffer | `allocate_2026-09-06_yfinance__stocks20_invvol_tv12.md` | `dashboard_allocate_2026-09-06_yfinance__stocks20_invvol_tv12.html` |
| India, 15 NIFTY 50 names (₹) | `allocate_2026-09-07_yfinance_india__stocks15_invvol_tv12.md` | `dashboard_allocate_2026-09-07_yfinance_india__stocks15_invvol_tv12.html` |

All: inverse-volatility construction, 12% volatility target, no leverage, monthly rebalance 2011–2026, 10 bps (US) / 15 bps (India) per traded unit, no taxes.

The "today's allocation" sections are the tool's output on the date the report was generated. They are examples of what the tool prints, not recommendations.
