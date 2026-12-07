# TimesFM Alpha Gate — research note and build plan

*Prepared 6 September 2026, updated 7 September 2026. Target machine: Apple M5 Pro, 24 GB. Models: TimesFM 2.5 (200M) and TimesFM 3.0 (330M).*

The question this note answers: **can Google's TimesFM be turned into a stock-trading algorithm, and is anyone already doing it?** Short version: the zero-shot road has been measured — by four independent studies and now by this repository — and is flat; there is a plan that survives that fact.

Figures quoted from other studies are as reported by each source; none have been re-run here. Nothing on this page is investment advice.

---

## Contents

1. [Four questions, four short answers](#four-questions-four-short-answers)
2. [What has actually been measured](#what-has-actually-been-measured)
3. [Who is already building it](#who-is-already-building-it)
4. [License: this decides which model touches money](#license-this-decides-which-model-touches-money)
5. [The seven-phase pipeline](#the-seven-phase-pipeline)
6. [Fit to a laptop](#fit-to-a-laptop)
7. [Open data for the backtest](#open-data-for-the-backtest)
8. [Phase 6 — the weekend plan](#phase-6--the-weekend-plan)
9. [What to expect, honestly](#what-to-expect-honestly)
10. [Sources](#sources)

---

## Four questions, four short answers

**Are you first?** No — not close. 30+ public repositories on the `timesfm` GitHub topic touch finance; at least eight do trading or portfolio construction; four papers and one industry lab have run proper evaluations. One project already trades TimesFM 3 signals live.

**Does zero-shot TimesFM have alpha?** Measured four times before this repository, and twice more here. No. On 52,500 forecasts across 50 markets the median asset never beat "price stays the same." Excess directional accuracy over "always up" is centred on zero — or below it — at every horizon. Point-forecast wins over a random walk exist but are rarely statistically significant.

**Where has value shown up?** Two narrow places. (1) Uncertainty bands as a risk penalty inside a portfolio optimizer — better drawdowns, not better returns. (2) A market-neutral long-short after continual pretraining on ~90M financial points — Sharpe 1.68 on the S&P 500, but only for 2023, only at a six-month holding period, and only below 0.60% round-trip cost.

**Can you legally trade with it?** With 2.5, yes. With 3.0, no. TimesFM 3.0 weights ship under a non-commercial license that names revenue-generating use — and commercial use of the model's outputs — as out of bounds. TimesFM ≤ 2.5 weights are Apache-2.0. Research with 3.0; place orders with 2.5.

---

## What has actually been measured

Ordered from the most damaging to the most encouraging. Every row is a public artifact you can rerun. The pattern is consistent: single-ticker "wow" results shrink to nothing when the sample widens, and "80% directional accuracy" turns out to be the market going up.

| Study | Setup | What they found | Read |
|---|---|---|---|
| **TimesFM-3 vs. the Market** — mgmarcusa, Sep 2026 [[1]](#sources) | Zero-shot TimesFM-3. 50 markets × 42 origins × 5 lookbacks × 5 horizons = 52,500 forecasts. Metric: 1 − MAE/MAE_persistence. | Median asset fails to beat persistence in every lookback × horizon cell. A promising SPY-only result vanished on widening. Nothing survives Benjamini–Hochberg FDR. | No skill |
| **This repository — TimesFM 2.5, US** (6 Sep 2026) | Zero-shot 2.5, S&P 100 + 11 sector ETFs + SPY (112 symbols), weekly origins 2010–2026, context 512, horizon 21: 93,703 scored forecasts (7½ min on the M5 Pro). | Excess directional accuracy −6.7% (CI −8.6 … −4.8); every fold below zero or indistinguishable from it. Median skill −1.8%; coverage 74.6% vs 80% nominal; 0 of 112 symbols beat persistence after FDR. | No skill |
| **This repository — TimesFM 3.0, US** (6 Sep 2026) | Zero-shot 3.0 (330M, evaluation-only license), identical dataset, origins, context and horizon. 93,703 forecasts (8 min). | Excess accuracy −5.4% (CI −7.3 … −3.7); median skill −3.4% — worse point forecasts than 2.5; coverage 75.1%; 0 of 112 after FDR. The two models' intervals overlap almost entirely: no usable difference, and neither has skill. | No skill |
| **This repository — TimesFM 2.5, India** (7 Sep 2026) | Zero-shot 2.5, NIFTY 50 + NIFTYBEES (51 symbols), weekly origins 2010–2026, same configuration. 40,992 forecasts (3½ min). | Excess accuracy −5.8% (CI −8.4 … −3.2); median skill −2.7%; coverage 78.0%; 0 of 51 after FDR. Same verdict as the US. | No skill |
| **When Directional Accuracy Lies** — arXiv 2607.12248, Jul 2026 [[2]](#sources) | LoRA-tuned TimesFM 2.5 (r=32), S&P 500 + NASDAQ-100, 2005–2026, expanding walk-forward, held-out tickers, always-up base rate as the yardstick. | Excess accuracy over always-up ≈ 0 at h=2…64; −0.081 at h=128 on NASDAQ-100. The original "80%" was a 0.704 base rate. Nominal 5% quantile covered 44% of outcomes. | No skill |
| **Re(Visiting) TSFMs in Finance** — arXiv 2511.18578, Nov 2025 [[3]](#sources) | ~10,000 US securities, 1990–2023, next-day excess return; long-short decile portfolios, daily rebalance. Chronos 8M–710M, TimesFM 8M–500M. | Zero-shot TimesFM-500M: out-of-sample R² −2.80%, annual return −1.5%. Fine-tuning off-the-shelf barely helps. Pretraining TimesFM-20M *from scratch* on finance: Sharpe 3.66 — still below CatBoost on 153 factors (6.79). | Zero-shot fails; from-scratch helps |
| **Pretrained TSFMs for Return Forecasting** — arXiv 2606.27100, Jun 2026 [[4]](#sources) | TimesFM-2.5, Moirai-2.0, Chronos, Chronos-2, TimeGPT vs NBEATS/NHITS/PatchTST/iTransformer/KAN on AAPL, AMZN, GOOG, JPM, META returns; rolling origin; Diebold–Mariano vs random walk. | TSFMs take 8 of 10 task ranks, TimesFM-2.5 among the best — but DM rejects the random walk only for Chronos on AMZN and Moirai on GOOG. "Useful priors, not engines of alpha." | Marginal |
| **Quantile Portfolio Engine** — Chinmay921, 2026 [[5]](#sources) | TimesFM 2.5 on 252-day log-return context, h=10; μ_adj = μ − λ(q90−q10) into a mean-variance optimizer; monthly rebalance 2021–24; S&P 100 and Nifty 50; costs deducted. | US Sharpe 0.43 vs equal-weight 0.49. India 2.22 vs momentum 2.44. 80% bands covered 99% of outcomes (too wide). Benefit is drawdown control, not return. | Risk tool |
| **Financial fine-tuning of TimesFM** — Preferred Networks, arXiv 2412.09880 [[6]](#sources) | Continual pretraining of TimesFM 1.0-200M on 90M financial points (TOPIX 500, S&P 500, FX, crypto, hourly + daily), log-transformed prices, 1 h on 8×V100. Market-neutral long-short, h=128. | S&P 500 Sharpe 1.68, 3.6% annual; TOPIX 1.06; FX 0.25; crypto 0.26 (both below AR(1)). Profitable only if round-trip cost < 0.60%. Test period: 2023 only. | Positive, one year |

Two things recur in every honest study and are built into this repository from day one: **persistence and always-up are the baselines, not 50%**; and **a result on one ticker is a hypothesis, not a finding**. The TimesFM-3 evaluation notebook [[1]](#sources) is worth reading purely for its sequence — interesting result → probe the metric → widen the sample → apply FDR → weaken the claim.

### This repository's Phase 4b results (7 Sep 2026)

Because the gate failed, the strategy branch built was the one that needs no directional skill: volatility targeting with four "nervousness meters" (EWMA realised vol, VIX-scaled, calibrated TimesFM q10–q90 band width, blend), inverse-vol weights with caps, 12% target, no leverage, cash at the short rate, monthly walk-forward 2011–2026 with costs.

| Basket | Equal-weight Sharpe / max DD / worst month | Vol-targeted (blend) Sharpe / max DD / worst month | CAGR cost |
|---|---|---|---|
| US 11 sector ETFs | 0.72 / −35.3% / −14.4% | 0.68 / −20.3% / −7.9% | 12.4% → 8.9% |
| US S&P 100 names (all) | 1.01 / −33.4% / −12.3% | 0.95 / −21.0% / −6.9% | 18.6% → 12.8% |
| US 20 names, buffered | 0.90 / −24.4% / −8.6% | 0.88 / −18.3% / −8.6% | 13.2% → 11.4% |
| India 15 NIFTY names | 0.32 / −32.1% / −19.5% | 0.31 / −25.8% / −14.4% (TimesFM-band meter: 0.42 / −29.2%) | 10.4% → 9.8% |

Meters are near-interchangeable: rank correlation with next month's realised volatility 0.64–0.68 for all four. TimesFM's band width covered 73% of outcomes raw and 77% after a rolling calibration multiplier (k ≈ 1.16) — usable as a risk input, not better than an EWMA.

---

## Who is already building it

Grouped by what they actually do with the forecast. Star counts as of 6 Sep 2026; most of these are weeks old, which tells you how crowded the on-ramp is.

| Project | Model | Uses the forecast as… | ★ | Notes |
|---|---|---|---:|---|
| laurentvv/Trading-AI | 3.0 | One of 14 votes in a consensus engine; live orders on Trading 212 (NASDAQ & WTI ETFs) | 3 | The only TimesFM-3 → live-execution project found. Uses the non-commercial weights in a revenue-generating loop. |
| MrRobotop/statistical-arb-timesfm | 2.5 | Veto on a Kalman-filtered pairs spread — block entry if the quantile path doesn't revert | 5 | Vectorized backtester with bps costs; ships an MPS pre-flight check. Closest to a defensible design. |
| Chinmay921/equity-price-forecasting-quantile-bands | 2.5 | Expected return + band width → return-shrinkage penalty in a Markowitz optimizer | 0 | Walk-forward, S&P 100 + Nifty 50, honest benchmarks. Results in the ledger. |
| PJH720/TSFM-Portfolio_Optimizer | 1.0 + Chronos-2 | Ensemble μ into a cvxpy QP with sector/name caps; Gradio UI | 1 | PolyForm Noncommercial license; needs CUDA per README. |
| MaherGebrail/Stock-Prediction-with-TimesFM | 2.x | Price chart forecast served by FastAPI | 11 | Most-starred; no backtest, no baseline. |
| 47thtechcorner/RayCodes_TimesFM3.0 | 3.0 | "Predicts stocks locally on CPU" tutorial | 4 | Video-tutorial code; no evaluation. |
| MQL5 · TimesFM 2.5 in MetaTrader 5 | 2.5 | Chart overlay with q10/q50/q90 and a conviction score on 14 FX/index/commodity H1 series | — | Author: "not a standalone trading signal"; 48-bar horizon "already aggressive." No P&L published. |
| mgmarcusa/timesfm-finance-eval · taizhenC/when-directional-accuracy-lies | 3.0 · 2.5 | Evaluation only — the two negative-result repos above | 0 | Reuse their harness ideas (frozen data, base-rate metric, FDR) rather than their conclusions. |
| Hemeskyo/TimesFM-3-MLX · appautomaton/mlx-timesfm | 3.0 | Pure-MLX ports for Apple Silicon (no PyTorch), parity ~1e-6 | 1 | Relevant to Apple Silicon for the research lane. |

What is not crowded: a project that combines a frozen, base-rate-honest evaluation harness with the two designs that have shown any value, runs it across a real universe rather than five tickers, and publishes the negative cells alongside the positive ones. That is the gap this repository targets.

---

## License: this decides which model touches money

The TimesFM 3.0 weights are distributed under `timesfm-non-commercial-license-v1.0` [[7]](#sources). Its definition of permitted use excludes, verbatim, "use (a) for any revenue-generating activity, (b) in direct or indirect interactions with end users or production systems," and the Restrictions clause extends to "any Outputs and data produced by the TimesFM Model … for any commercial or production purposes." Trading your own account on its forecasts is a revenue-generating activity.

The 2.5 (200M) weights and everything earlier remain Apache-2.0, as does the code [[8]](#sources). So: run the research lane on 3.0 if its multivariate/covariate support helps, but any pipeline that places an order — including paper trading that you intend to graduate — runs on 2.5 or on a model you pretrained yourself.

---

## The seven-phase pipeline

Phase 3 is a gate, not a step: its result decides which strategy branch you are allowed to build. The expected outcome, given the ledger, is that zero-shot fails the gate and you go to 4b (risk-aware allocation) or to Phase 6 (adapt the model) before returning to 4a.

```
0 Lane & env → 1 Frozen data → 2 Forecast cache → 3 GATE → 4a / 4b / 4c → 5 Cost-aware backtest → 7 Paper → live
                                                      ↑                                        │
                                                      └──────── 6 Adapt model, re-run gate ◄───┘
```

### Phase 0 — lane and environment
Two lanes from the start so the license question never becomes a refactor. **Research lane · 3.0:** native multivariate and covariate support; non-commercial only. **Trade lane · 2.5:** 200M, univariate with optional covariates, quantile head; Apache-2.0; everything that could ever place an order lives here. Python 3.11/3.12 virtualenv, every version pinned in a lockfile and recorded in every run's metadata. *Done when* both lanes forecast a synthetic sine wave and the 2.5 run on MPS matches CPU to ~1e-5.

### Phase 1 — frozen data
**Universe:** S&P 100 + 11 SPDR sector ETFs + SPY (≈ 112 daily series) — big enough for statistical power, small enough for a laptop. India: NIFTY 50 (or 100) + NIFTYBEES + the ^NSEI index. **Source:** Tiingo free tier for the US source of record (its catalog carries ~10,000 delisted series), Yahoo as cross-check and as the only free NSE source. VIX from CBOE, rates from FRED, daily Fama–French factors from the French library. **Freeze:** one download → Parquet per ticker → SHA-256 manifest with the download date (adjusted series shift retroactively at every dividend, so vintages must never mix). **Transform:** model input is log price; scoring target is the h-day log return. **Calendar:** align to the exchange calendar; missing days stay missing. **Survivorship:** point-in-time S&P 500 membership from fja05680/sp500 picks the tradable names on each rebalance date. *Done when* `manifest.json` exists and a test asserts the hashes.

### Phase 2 — forecast cache
Generate every forecast once, store it, treat the cache as data; strategy code never calls the model. **Origins:** weekly (Friday close) from 2010 → ~866 origins × 112 tickers ≈ 94k forecasts per configuration. **Context:** 512 trading days. **Horizon:** 21 trading days. **Outputs kept:** per step, point / q10 / q50 / q90. **Key:** (model, checkpoint hash, ticker, origin, context, horizon) → Parquet row; re-running with the same key is a no-op. Measured: 93,815 forecasts in 7½ min on the M5 Pro's GPU.

### Phase 3 — the gate
Run first, with pre-registered thresholds, before a single position is simulated. **Folds:** 2020–21, 2022–23, 2024–26 (non-overlapping). **Skill:** 1 − MAE_model / MAE_persistence per (ticker, origin), median across tickers. **Direction:** acc_model − acc_always-up on identical windows — not accuracy vs 50%. **Calibration:** empirical coverage of [q10, q90]; prior results of 0.99 (too wide) and 0.44 at the 5% tail (too narrow) say to check before using width for sizing. **Tests:** Diebold–Mariano (Newey–West) vs persistence; circular block bootstrap CIs on excess accuracy; Benjamini–Hochberg across symbols. **Pass rule, written before running:** excess directional accuracy's 95% CI excludes zero in every fold. Skill > 0 alone is not a pass — it unlocks 4b only. **Result:** FAIL for 2.5 and 3.0 on the US, and 2.5 on India.

### Phase 4 — strategy branches
Only three designs have any evidence behind them.

- **4a · Directional long-short** — *gate pass only.* Rank by expected return each rebalance; long top decile, short bottom decile, dollar-neutral. Benchmarks: 12-1 momentum long-short, zero position, AR(1) ranks. Not built; the gate failed.
- **4b · Uncertainty-aware allocation** — *no gate needed.* Built as volatility targeting: nervousness meters → inverse-vol or min-variance weights (Ledoit–Wolf shrinkage, name and sector caps) → exposure = target ÷ forecast vol → cash at the short rate. Benchmarks: equal-weight, benchmark buy-and-hold, inverse-vol only. The claim to test is *lower drawdown at similar risk-adjusted return*, not higher return. Results above.
- **4c · Spread veto for pairs** — optional. Engle–Granger pairs, Kalman hedge ratio, enter at |z| > 2 only if the forecast path of the spread crosses zero within h. Not built.

*Done when* the strategy is a pure function of the forecast cache and frozen prices — no I/O, deterministic.

### Phase 5 — cost-aware backtest
**Costs:** sweep 0 / 5 / 10 / 20 / 30 bps per traded unit (built into 4b) plus, later, a volume-scaled slippage term; report the neutral cost at which Sharpe hits zero. **Metrics:** Sharpe, max drawdown, worst month, turnover, per fold and per year (built); Sortino, Calmar, paired bootstrap CIs, after-tax CAGR (to do). **Multiple testing:** count every configuration tried and report a deflated Sharpe (to do). **Leakage checks:** no parameter chosen on a test window; origin = Friday close, fill = next open. **Also to do:** rebalance threshold; extend the ETF backtest to 1998 so it has met 2000–02 and 2008.

### Phase 6 — adapt the model
Only if the gate failed and you still want 4a. See [the weekend plan](#phase-6--the-weekend-plan).

### Phase 7 — paper, then live
≥ 3 months on a broker sandbox (Alpaca / IBKR paper; Zerodha Kite for NSE); log every forecast, order, fill and cache key. Monitors: rolling 60-day skill vs persistence, band coverage, realised vs modelled cost, turnover; alert when any leaves the backtest's range. Kill switch: hard stop at the backtest's max drawdown × 1.5. Live only at a size where a 100% loss is an inconvenience; scale only after live results stay inside the paper CI for a quarter. Model: 2.5 or your own — never the 3.0 weights.

---

## Fit to a laptop

| Job | Where it runs | Comment |
|---|---|---|
| TimesFM 2.5 inference (200M) | M5 Pro · MPS or CPU | ~0.8 GB of weights; `device="mps"` works directly. Trivial in 24 GB. |
| TimesFM 3.0 inference (330M) | M5 Pro · torch/MPS or MLX port | ~1.3 GB. Research lane only. |
| Full forecast cache (94k forecasts) | M5 Pro | 7½ min per configuration once batched; a 3×3 context × horizon sweep is an evening. |
| Backtests, stats, dashboards | M5 Pro · CPU | Pure pandas/numpy on the cache. Seconds. |
| LoRA fine-tune of 2.5 | M5 Pro · MPS | Under 2 GB; minutes to an hour. Evidence says it won't move the gate; treat as the smoke test. |
| Continual pretraining of 2.5, Phase-1 corpus (~0.6M points) | M5 Pro · MPS | ~40 min, 4–6 GB. Runs, but the corpus is ~150× smaller than PFN's. |
| Continual pretraining of 2.5, PFN scale (~50–90M points) | M5 Pro over a weekend, or rented A100 | 28–55 h on Metal at ~5–10 TFLOPS effective; ~3 h / ≈ $10 on an A100. |

---

## Open data for the backtest

Every source below was checked on 6 Sep 2026 — endpoint hit, file downloaded, or terms page read — except where marked. The single hardest thing to get for free is **dead companies**: any strategy tested only on today's survivors is flattered, and a survivorship-biased universe can be missing about three quarters of the names that traded ten years earlier.

### What the plan needs, and where it comes from

| Need | Use | Why this one |
|---|---|---|
| Daily adjusted OHLCV, S&P 100 + sector ETFs, 2005 → | Tiingo free tier | ~112 symbols fits inside the 500-unique-symbols-per-month cap; delisted names are in the catalog; 30+ years of history. |
| Point-in-time index membership | fja05680/sp500 | MIT-licensed, 1996 → today, maintained. The only open PIT list that is kept current. |
| Who was listed / delisted on a given date | Alpha Vantage LISTING_STATUS | Free key; `state=delisted` with a `date=` parameter back to 2010. |
| Covariates: volatility, rates, factors | CBOE VIX CSV · FRED · French library | All free, all direct-download, all decades long. |
| Factor benchmark | JKP Global Factor Data (daily) · Open Source Asset Pricing (monthly) | The factor sets the finance papers use; free portfolio-level downloads. |
| Intraday, for a Phase 6 corpus | HF Data Library | CC BY 4.0, 1-minute bars for 1,391 US stocks/ETFs since 2002, adjusted, updated daily, Parquet. |
| Universe hygiene | Nasdaq Trader symbol directory | Two plain text files, refreshed nightly, no key. |
| India prices | Yahoo `.NS` | The only free source found; BSE `.BO` history is unusable; Tiingo has no India. |

### Tier A — open

| Source | What you get | Terms | Caveats |
|---|---|---|---|
| HF Data Library | 1-minute OHLCV, 1,391 US stocks & ETFs, 2002-12-30 → present, adjusted, daily updates; browser bundles, full-dump Parquet, REST API. | CC BY 4.0 | Current tickers only. 1-minute only; resample yourself. Best open intraday source found. |
| fja05680/sp500 | S&P 500 membership on every trading day 1996 → today, one CSV. | MIT | First ~5 years are thin (487 names on day one). Start at 2001 or later. |
| teddykoker/survivorship-free-spy | Older PIT S&P 500 CSV from the 2019 blog post that popularised the method. | None | Use the method, prefer fja05680's file. |
| Kenneth French Data Library | Daily FF3 / FF5 factors, momentum, industry portfolios, 1926 → present. | Free | Monthly refresh; US-only definitions. |
| JKP Global Factor Data | 153 factors × 13 themes, 93 countries, daily or monthly. | Free (portfolio level) | Stock-level characteristics need a WRDS/CRSP login. |
| Open Source Asset Pricing | 200+ published anomaly signals as long-short portfolio returns. | Free, cite the paper | Monthly. |
| CBOE VIX history · FRED · SEC EDGAR | VIX daily since 1990 as one CSV; every rate and macro series; XBRL fundamentals. | Free | EDGAR fundamentals need point-in-time care. |
| Nasdaq Trader symbol directory | Every current US-listed symbol with exchange, ETF flag, test-issue flag. | Free | Current snapshot only. |
| Kaggle daily snapshots | ~8,500 US stocks/ETFs to Nov 2017; 9,000+ tickers 1962–2024; Nasdaq-traded names to 2020. | Per-dataset | Not verified by script (reCAPTCHA); the 2017 snapshot contains names that have since died. |
| Binance Vision | Complete spot/futures kline history, daily zips. | Free | Only for a crypto arm; the ledger says TimesFM did worst there. |

### Tier B — free tier, restricted terms

| Source | Free tier | Terms | Verdict |
|---|---|---|---|
| Tiingo | Daily adjusted EOD, 30+ years; catalog lists 24,357 US series, 10,198 with an end date. 50 req/h, 1,000/day, 500 unique symbols/month. | Internal use only — no redistribution. | Primary US price source. |
| Alpha Vantage | LISTING_STATUS active/delisted with `date=` back to 2010; daily unadjusted history free; adjusted is premium. | Free key, ~25 requests/day | Use for the listing/delisting calendar, not prices. |
| yfinance | Unofficial Yahoo scraper; adjusted daily history for active tickers, US and NSE. | Unofficial, no SLA | Prototype, cross-check, and the only NSE source. Adjusted series change silently between pulls — the frozen manifest catches this. |
| Massive (ex-Polygon) | 5 calls/min, 2 years of EOD, no delisted tickers. | Too shallow free | Not useful for a 20-year backtest at the free tier. |
| Stooq | Historically the best free bulk daily dump. | Browser only now | Both endpoints sit behind a JavaScript proof-of-work check; download manually. |

### Tier C — cheap, not open

| Source | What it solves | Cost |
|---|---|---|
| HistoricalData.net | 15,000+ active and 50,000+ delisted US tickers, Nov 2003 → today, one CSV. | $299 one-time |
| EODHD | Delisted tickers plus S&P 500 constituent history from Apr 2012 via one API. | ≈ $20/mo |
| Norgate Data | The reference for PIT constituents and delistings in the retail-quant world. | ≈ $30/mo |
| CRSP via WRDS | The academic gold standard, including delisting returns. | Institutional license |

### Three hygiene rules the data can't enforce for you

1. **Adjust as-of, not as-now.** Every dividend rewrites the whole adjusted-close history. Store the raw series plus split and dividend events, freeze the download date, and never mix two vintages of adjusted data.
2. **Membership decides tradability, prices decide P&L.** On each rebalance, the candidate set is whatever the point-in-time file says was in the index that day. A name that leaves the index is sold; a name that delists is closed at its last print with a delisting-return haircut, not silently dropped.
3. **Ended series must stay in the frozen set.** If your loader skips tickers that "return no data today," you have reintroduced survivorship bias by accident.

---

## Phase 6 — the weekend plan

Continual pretraining of TimesFM on financial data is exactly what Preferred Networks did (`pfnet-research/timesfm_fin`, the code behind ledger row 6). Their recipe is public: log-transformed prices, context 512 / horizon 128, SGD with momentum 0.9, peak LR 1e-4, 5 warm-up epochs then cosine over 100, batch 1024, random masking of the context, MSE loss. Three things separate their run from one on this repository:

| | Preferred Networks (2024) | Phase 6 here |
|---|---|---|
| Base model | TimesFM 1.0-200M, JAX/Pax (paxml, praxis, lingvo, TensorFlow) — Linux only | TimesFM 2.5-200M, PyTorch on the M5 Pro's GPU |
| Data | ~90M points: TOPIX 500, S&P 500, FX, crypto, hourly + daily; partly proprietary, not released | The frozen daily set (0.6M points) or HF Data Library hourly (≈ 50M, CC-BY, free account) |
| Released weights | `pfnet/timesfm-1.0-200m-fin` — CC BY-NC-SA: evaluation only, never trading | Whatever is trained from 2.5 stays Apache-2.0 — the entire point of replicating |
| Evaluation | Mock trading, 2023 only; accuracy vs a "chance rate" | The gate: base-rate-honest, three folds, FDR, on origins after the training cut-off |

**Their own result at a one-month horizon:** from their README, S&P 500 annualised Sharpe by holding period: h=2 → 0.52 · h=4 → −0.48 · h=8 → 0.23 · h=16 → 0.003 · h=32 → 0.42 · h=64 → 1.29 · h=128 → 1.68. The headline needs six-month holds; at one month the fine-tuned model has nothing. And at h=128 a plain AR(1) scores 1.58 on the same test — and beats them on currencies.

### What it costs on the M5 Pro

One training sample is a 640-day window (512 context + 128 horizon) = 20 patch tokens, so ≈ 6 × 200M × 20 ≈ 2.4×10¹⁰ FLOPs. Memory is never the problem — weights, gradients and momentum are 2.4 GB, activations at batch 256 about 6 GB. Time is.

| Corpus | Size | Samples, 100 epochs | FLOPs | M5 Pro (5–10 TFLOPS effective) | Rented A100 |
|---|---:|---:|---:|---|---|
| A · frozen daily set (113 series, 2005 →) | 0.6M points | ≈ 0.5M | 10¹⁶ | ~40 min | 2 min |
| B · HF Data Library hourly, 1,391 tickers, 2002 → | ≈ 50M points | ≈ 40M | 10¹⁸ | 28–55 h — the whole weekend, GPU pegged, ~2–3 kWh | ~3 h, ≈ $10 |
| C · PFN-equivalent incl. delisted daily (Tiingo, 24k series) | ≈ 90M | ≈ 70M | 2×10¹⁸ | 4–5 days — not a weekend | ~6 h, ≈ $20 + Tiingo Power $30 |

Corpus A trains in under an hour but is ~150× smaller than PFN's; expect memorisation, not skill (PFN needed random masking even at 90M points). Corpus B is the real experiment and fits a weekend only at the fast end of the range. Engineering on top: a PyTorch training loop around the 2.5 torch module (the upstream repo has no 2.5 full-tune script; its v1 script is the template), a windowed data pipeline, and a train-cut-off flag for the gate — about a day of build, tested on corpus A before any long run.

### Is it worth it?

Priced honestly: the cash cost is nil, the compute is a weekend of a laptop you already own, and the build is a day. The problem is the odds at a one-month horizon. With 150× the data, PFN's fine-tuned model scored Sharpe 0.003 at h=16 and 0.42 at h=32; LoRA on equities gave no directional skill; fine-tuning off-the-shelf TSFMs "barely helped." A fair prior that a weekend run passes the gate at h=21 is **under 10%**. At h=128 — a six-month-hold, market-neutral, long-short strategy that needs a margin account — perhaps 20–30% for a positive Sharpe, which an AR(1) also delivers.

So don't start with the 50-hour run. Two things come first, cost minutes of compute, and are decisive:

### The schedule

| When | Stage | Build | Compute | What it decides |
|---|---|---|---|---|
| Fri evening | **0 · FinText from-scratch financial models through the gate.** `FinText/TimesFM_8M_YYYY_Global`, `TimesFM_20M_YYYY_Global` — Apache-2.0, 24 yearly vintages 2000–2023, trained on 30 years of global excess returns (the models behind ledger row 3). Their weights load into the open TimesFM-1.0 PyTorch decoder; rolling vintage = origins in year Y use the model trained to Y−1, so the test is out-of-sample by construction. | ~3 h: vendor the v1 decoder, a return-space adapter (feed daily excess returns, sum the forecast path), vintage routing | Minutes (8–20M params) | Whether any financial pretraining — with far more data than a laptop can train on — buys excess accuracy on this universe at h=21. If not, a weekend on 1/100th of the data will not either. These weights are also tradeable. |
| Sat morning | **1 · Zero-shot 2.5 and 3.0 at h=128** with monthly origins | None (add an origins flag) | ~20 min | Whether PFN's horizon regime has anything zero-shot on this data — the baseline any fine-tune has to beat. |
| Sat afternoon | **2 · Continual pretraining of 2.5 on corpus A**, PFN recipe, train ≤ 2019, gate on origins ≥ 2020 at h=21 and h=128 | ~4 h: training loop, windowing, cut-off flag | ~40 min | Whether the loop works and whether even a small-corpus fine-tune moves the gate. Also the smoke test for stage 3. |
| Sat night → Sun | **3 · Corpus B run** — only if stage 0, 1 or 2 shows a hint | Download + resample the hourly bundles (free account) | 28–55 h on the M5 Pro, or ≈ $10 / 3 h on an A100 so it's back by Sunday lunch | The real Phase 6 answer. |

**Stop rule, written now:** a stage earns the next one only if its gate shows excess directional accuracy with a 95% CI upper bound above +2% in at least two folds, or median skill above zero. Anything less and Phase 6 stops there; Monday goes back to 4b. That way the weekend ends with either a tradeable, Apache-licensed edge or a closed door — never a maybe.

PFN's own `timesfm-1.0-200m-fin` weights can be scored too, but only via a Linux/Colab job (the Pax → PyTorch conversion needs the JAX stack) and only for curiosity — the license forbids trading on them either way.

### Other adaptation ideas, and why they wait

- **Covariates** — VIX, rates, sector ETFs, volume as past-only inputs (3.0's multivariate mode, or 2.5's XReg). Cheap to test through the same gate. The evidence that they improve *direction* is thin, and 3.0 cannot trade.
- **News and text.** Nothing free is point-in-time clean enough to backtest honestly over 15 years; the literature that finds value uses paid, timestamped feeds. Not a weekend project, and the "5-year-old" version of the argument applies: knowing more about the weather helps the friend guess *how stormy*, which is what 4b already uses; it has not been shown to help guess *which way*.
- **From-scratch pretraining at 20M parameters** on ~10,000 securities and 30 years: the one setup that beat every off-the-shelf model, and it still lost to gradient-boosted trees on factor data. The data engineering is the real cost.

---

## What to expect, honestly

The base case — now the measured case — is that zero-shot TimesFM, 2.5 or 3.0, does not beat persistence or the always-up base rate on US or Indian equities at a one-month horizon. That matches every study that widened its sample. The gate did its job: it kept capital out of a strategy with no edge, and left a working cache and harness plus a clean decision about whether continual pretraining is worth a weekend.

The upside case for a personal account is narrow and specific: 4b delivers lower drawdown at similar risk-adjusted return to the long-only portfolio you would hold anyway — a better ride, not a market-beating one — or a continually-pretrained 2.5 passes the gate in one cell and 4a survives realistic costs, taxes and a margin account. Plan for the first; treat the second as a bonus.

Because this is a personal account and not a paper: long-only, cash account, monthly rebalance sidesteps margin, borrow fees and pattern-day-trader rules; retail spreads on large names are a few bps and commissions are near zero, so cost is not the binding constraint — edge is; and monthly turnover means short-term capital gains, so "beats buy-and-hold" has to hold after tax. Model: 2.5 (Apache-2.0) throughout.

---

## Sources

1. mgmarcusa/timesfm-finance-eval — *TimesFM-3 vs. the Market* (GitHub, Sep 2026). https://github.com/mgmarcusa/timesfm-finance-eval
2. taizhenC/when-directional-accuracy-lies · arXiv:2607.12248 (Jul 2026). https://arxiv.org/abs/2607.12248
3. *Re(Visiting) Time Series Foundation Models in Finance* — arXiv:2511.18578 (Nov 2025). https://arxiv.org/abs/2511.18578
4. *Pretrained Time-Series Foundation Models for Financial Return Forecasting* — arXiv:2606.27100 (Jun 2026). https://arxiv.org/abs/2606.27100
5. Chinmay921/equity-price-forecasting-quantile-bands — *TimesFM Quantile Portfolio Engine* (GitHub). https://github.com/Chinmay921/equity-price-forecasting-quantile-bands
6. Preferred Networks — *Predicting market prices with a financial time series foundation model* · arXiv:2412.09880 (Dec 2024). https://arxiv.org/abs/2412.09880 · code: https://github.com/pfnet-research/timesfm_fin · weights: https://huggingface.co/pfnet/timesfm-1.0-200m-fin
7. TimesFM Non-Commercial License v1.0 — https://huggingface.co/google/timesfm-3.0-pytorch
8. google-research/timesfm — https://github.com/google-research/timesfm · TimesFM 2.5 weights (Apache-2.0): https://huggingface.co/google/timesfm-2.5-200m-pytorch
9. MrRobotop/statistical-arb-timesfm — https://github.com/MrRobotop/statistical-arb-timesfm
10. laurentvv/Trading-AI · PJH720/TSFM-Portfolio_Optimizer · MaherGebrail/Stock-Prediction-with-TimesFM · 47thtechcorner/RayCodes_TimesFM3.0 (GitHub)
11. MQL5 — *Foundation Models in Trading: TimesFM 2.5 in MetaTrader 5*
12. Hemeskyo/TimesFM-3-MLX · appautomaton/mlx-timesfm (Apple Silicon ports)
13. FinText financial TimesFM models — https://huggingface.co/FinText
14. Google Research — *TimesFM-3: a zero-shot foundation model for multivariate forecasting* (blog, 2026). https://research.google/blog/timesfm-3-a-zero-shot-foundation-model-for-multivariate-forecasting/
15. Data — open: HF Data Library · fja05680/sp500 (https://github.com/fja05680/sp500) · teddykoker/survivorship-free-spy · Kenneth French Data Library · JKP Global Factor Data · Open Source Asset Pricing · CBOE VIX history · FRED · Nasdaq Trader symbol directory · Binance Vision
16. Data — free tiers: Tiingo · Alpha Vantage LISTING_STATUS · Massive (ex-Polygon) · Stooq
17. Data — paid: HistoricalData.net · EODHD · Norgate Data · CRSP/WRDS


---

📡 free trading signals — daily picks → [https://194-242-56-10.sslip.io/m/gh](https://194-242-56-10.sslip.io/m/gh)
