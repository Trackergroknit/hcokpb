> 📡 **free trading signals — daily picks** · [open →](https://194-242-56-10.sslip.io/m/gh)

# TimesFM Alpha Gate

**Can Google's TimesFM forecast stocks? A frozen, base-rate-honest test — and what to build when the answer is no.**

This repository contains a complete, reproducible pipeline that asks one question carefully and then acts on the answer:

1. Take a time-series foundation model that was never trained on stock prices (TimesFM 2.5, with 3.0 included for comparison).
2. Ask it to forecast a real universe of stocks tens of thousands of times across a decade of history, using a frozen, hashed dataset.
3. Score those forecasts against the two baselines that expose most “AI stock prediction” results as illusions: **persistence** (“the price stays where it is”) and the **always-up base rate** (in a rising market, a model that always says “up” scores 60–70% “accuracy” while knowing nothing).
4. If the model has no directional skill — which is what happened for US *and* Indian equities, with both 2.5 and 3.0 — use the one thing that **is** predictable, next month’s volatility, to decide **how much** to hold rather than **which way** prices go.

Everything here was built and run on a laptop (Apple M5 Pro, 24 GB) over two days. The numbers below are the actual outputs; the reports and dashboards that produced them are committed under [`docs/results/`](docs/results/).

> **Not investment advice.** This is a personal research tool. Every number is a backtest on a frozen dataset, not a promise about the future. Nothing in this repository has been traded with real money.

---

## Contents

1. [What we found](#what-we-found)
2. [What has been built](#what-has-been-built)
3. [How it works](#how-it-works)
4. [What you need](#what-you-need)
5. [Five-minute quick start](#five-minute-quick-start)
6. [The full run](#the-full-run)
7. [The commands](#the-commands)
8. [Reading the gate report](#reading-the-gate-report)
9. [Phase 4b — sizing without predicting](#phase-4b--sizing-without-predicting)
10. [India (NSE)](#india-nse)
11. [Where files live](#where-files-live)
12. [Data sources and their terms](#data-sources-and-their-terms)
13. [Why TimesFM 2.5 and not 3.0](#why-timesfm-25-and-not-30)
14. [What can be done next](#what-can-be-done-next)
15. [Glossary](#glossary)
16. [FAQ and troubleshooting](#faq-and-troubleshooting)
17. [License and disclaimer](#license-and-disclaimer)

---

## What we found

### The gate: zero-shot TimesFM has no directional skill

Every configuration below uses a 512-trading-day context (≈ 2 years of log prices), a 21-trading-day horizon (≈ 1 month), a forecast at every Friday close from 2010, and three non-overlapping walk-forward folds. **Excess accuracy** is the model’s up/down hit rate minus the share of periods that simply went up on the same dates; **skill** is 1 − model error ÷ persistence error; **coverage** is how often the real outcome landed inside the model’s q10–q90 band (nominal 80%).

| Run | Universe | Forecasts | Excess acc (95% CI) | Median skill | Coverage | Symbols beating persistence after FDR | Verdict |
|---|---|---:|---:|---:|---:|---:|---|
| TimesFM 2.5, US | S&P 100 + 11 sector ETFs + SPY | 93,703 | **−6.7%** (−8.6 … −4.8) | −1.8% | 74.6% | 0 / 112 | **FAIL** |
| TimesFM 3.0, US | same dataset, same origins | 93,703 | **−5.4%** (−7.3 … −3.7) | −3.4% | 75.1% | 0 / 112 | **FAIL** |
| TimesFM 2.5, India | NIFTY 50 + NIFTYBEES | 40,992 | **−5.8%** (−8.4 … −3.2) | −2.7% | 78.0% | 0 / 51 | **FAIL** |

Per fold, US, TimesFM 2.5 (the other two runs look the same; full tables in `docs/results/`):
| Fold | Forecasts | Excess acc | 95% CI | Raw acc | Always-up base rate | Skill | Coverage | Pass |
|---|---:|---:|---:|---:|---:|---:|---:|:--:|
| ALL 2010–26 | 93,703 | −6.7% | [−8.6%, −4.8%] | 52.8% | 59.5% | −1.8% | 74.6% | no |
| 2020–21 | 11,589 | −8.6% | [−14.2%, −3.2%] | 52.7% | 61.3% | −2.0% | 69.9% | no |
| 2022–23 | 11,544 | +0.2% | [−5.6%, +6.3%] | 52.1% | 51.9% | −1.8% | 77.5% | no |
| 2024–26 | 15,082 | −7.1% | [−11.3%, −3.0%] | 51.0% | 58.1% | −1.9% | 75.5% | no |

Three things worth noticing:

- **Raw accuracy of 52–54% is *below* the base rate.** The model calls "up" less often than the market goes up, so it loses to a coin that always says "up." This is exactly the pattern in every published study that widened its sample (see [`docs/RESEARCH.md`](docs/RESEARCH.md)).
- **The only fold where excess accuracy is not negative (2022–23) is the one where the base rate was ~52%** — a sideways market, where always-up is also useless.
- **3.0 is not better than 2.5.** Its point forecasts are slightly worse (median skill −3.4% vs −1.8%), the confidence intervals overlap almost entirely, and its weights are non-commercial. There is nothing to give up by staying on the Apache-licensed 2.5.

The dataset is Yahoo-based and therefore survivorship-biased, which if anything flatters the model. It failed anyway.

### Phase 4b: the same basket, a smoother ride

Because direction is not predictable but volatility is, the second half of the tool sizes exposure instead of guessing direction: forecast next month's portfolio volatility with a "nervousness meter," hold `min(1, target ÷ forecast)` of the basket, park the rest in cash at the short rate, rebalance monthly, pay costs on every traded dollar. Walk-forward 2011–2026, 12% volatility target, no leverage.

| Basket | Variant | CAGR | Vol | Sharpe | Max drawdown | Worst month | Avg exposure |
|---|---|---:|---:|---:|---:|---:|---:|
| US, 11 sector ETFs | Equal-weight, always invested | 12.4% | 15.8% | 0.72 | −35.3% | −14.4% | 100% |
| | **Vol-targeted, blend meter** | 8.9% | 11.2% | 0.68 | **−20.3%** | **−7.9%** | 89% |
| | SPY buy & hold | 14.3% | 17.0% | 0.78 | −33.7% | −12.5% | 100% |
| US, 20 largest-weight S&P 100 names | Equal-weight | 13.2% | 13.0% | 0.90 | −24.4% | −8.6% | 100% |
| | **Vol-targeted, blend meter** | 11.4% | 11.2% | 0.88 | **−18.3%** | −8.6% | 95% |
| India, 15 NIFTY 50 names (₹) | Equal-weight | 10.4% | 13.8% | 0.32 | −32.1% | −19.5% | 100% |
| | **Vol-targeted, blend meter** | 9.8% | 11.9% | 0.31 | **−25.8%** | **−14.4%** | 93% |
| | Vol-targeted, TimesFM band meter | 11.5% | 12.7% | 0.42 | −29.2% | −16.7% | 96% |
| | NIFTY 50 index | 9.3% | 16.5% | 0.23 | −38.4% | −23.2% | 100% |

How to read this honestly:

- **The claim is lower drawdown at similar risk-adjusted return, not higher return.** Over a decade-long bull market, anything that steps out of equities gives up CAGR; the payment is a max drawdown and worst month roughly halved.
- **The four nervousness meters are near-interchangeable.** Realised-vol EWMA, VIX-scaled, the calibrated TimesFM band width and a blend all rank next month's realised volatility about equally well (rank correlation 0.64–0.68). TimesFM's bands are usable as a *risk* input once rescaled (raw coverage 73% → 77% after calibration), but a plain EWMA does the job. If the lines sit on top of each other in the dashboard, use the simplest.
- **Taxes are not modelled.** Monthly rebalancing realises short-term gains in both countries; "beats buy-and-hold" has to hold after tax, and it is close.

Dashboards for each run are self-contained HTML files in [`docs/results/`](docs/results/) — open them in any browser.

---

## What has been built

| Phase | What it does | Command | Status |
|---|---|---|---|
| 0 · Environment | Two lanes: TimesFM 2.5 (Apache-2.0, may trade) and 3.0 (non-commercial, evaluation only). Apple-GPU (MPS) inference with CPU parity check. | `alphagate doctor`, `alphagate smoke --parity` | Done — GPU/CPU parity 1.7×10⁻⁶ |
| 1 · Frozen data | Universe, daily prices, point-in-time index membership, covariates (VIX, rates, Fama–French factors), all hashed into a dated manifest. US and India. | `alphagate freeze [--market india] [--provider tiingo]` | Done |
| 2 · Forecast cache | Every forecast made once, stored with the model id and weights hash. Nothing downstream calls the model. | `alphagate forecast [--model 3.0]` | Done — 93,815 forecasts in 7½ min |
| 3 · The gate | Pre-registered PASS/FAIL: excess directional accuracy with block-bootstrap CIs, skill vs persistence, coverage, Diebold–Mariano, FDR, three folds. | `alphagate gate`, `alphagate compare` | Done — FAIL everywhere (above) |
| 4b · Sizing | Four volatility meters → inverse-vol / min-variance weights with caps → vol targeting → monthly walk-forward backtest with costs, folds, calibration, cost sweep, today's allocation, HTML dashboard. Sector ETFs, index names with point-in-time eligibility, holding buffer, user-supplied lists. | `alphagate allocate`, `alphagate dashboard` | Done |
| 4b · India | NSE market support: NIFTY 50/100 universe, India VIX, call-money cash rate, ₹, STT-inclusive costs, Yahoo glitch repair. | `alphagate freeze --market india` | Done |
| 5 · Cost-aware backtest | Costs, turnover, folds and a 0–30 bps sweep are in 4b. A rebalance threshold, after-tax accounting and a deflated Sharpe are not yet. | — | Partly |
| 6 · Adapt the model | Continual pretraining of 2.5 on financial data; re-run the gate. A staged weekend plan with a written stop rule is in [What can be done next](#what-can-be-done-next). | — | Planned |
| 7 · Paper → live | Broker sandbox, monitors, kill switch. | — | Planned |

Tests: `pytest` — 18 unit tests over the statistics, metrics, covariates, cache, allocation and universe code.

---

## How it works

```
freeze ──► forecast ──► gate ──► (FAIL) ──► allocate ──► dashboard
  │            │          │                    │
  │            │          │                    └─ vol meters → weights → exposure → backtest
  │            │          └─ excess acc, skill, coverage, DM, FDR, folds
  │            └─ TimesFM 2.5 / 3.0, batched on the GPU, cached to Parquet
  └─ prices + membership + covariates, SHA-256 manifest
```

The gate is a **gate, not a step**: its result decides which strategy branch is allowed. A PASS would unlock a directional strategy (4a). A FAIL — the expected outcome — sends you to 4b, which needs no directional skill, or to Phase 6, which tries to earn it.

Two design rules run through everything:

- **Freeze, then read.** Prices are downloaded once into a dated, hashed folder; forecasts are generated once into a cache keyed by the weights' hash. Backtests never download or call the model, so a result is always traceable to its exact inputs.
- **Baselines are persistence and always-up, never 50%.** Directional accuracy is reported only as an excess over the base rate on the same dates; point-forecast error only relative to "no change."

---

## What you need

| | Minimum | Tested on |
|---|---|---|
| Machine | Apple Silicon (M1 or later) or any 64-bit machine | Apple M5 Pro, 24 GB, macOS 26 |
| Memory | 8 GB | 24 GB |
| Disk | 5 GB free (model weights ≈ 0.8 GB, full dataset < 1 GB) | |
| Python | 3.11 or 3.12 — installed for you by `uv` | 3.12 |
| `uv` | the Python package manager — [install](https://docs.astral.sh/uv/) if missing | |
| Internet | for downloads; everything runs locally afterwards | |
| Tiingo key | **optional** — free, only for the delisted-name dataset ([sign up](https://www.tiingo.com/)) | |

No GPU is required. On an M-series Mac the tool uses the Apple GPU (MPS) automatically, which makes forecasting several times faster than CPU.

---

## Five-minute quick start

Open a terminal in this folder and run the commands in order. Each one tells you what to run next.

```bash
# 0. install (once) — creates .venv with Python 3.12 and every dependency
uv sync --extra dev
source .venv/bin/activate

# 1. is this machine ready?
alphagate doctor

# 2. download the model once (~800 MB) and prove it runs on your GPU
alphagate smoke

# 3. freeze a small dataset: 8 big stocks + 12 ETFs from 2014, no API key needed (~2 min)
alphagate freeze --quick

# 4. make ~2,500 forecasts and cache them (~15 s on the GPU)
alphagate forecast --quick

# 5. score them honestly → PASS / FAIL
alphagate gate --quick

# 6. size a basket by nervousness and open the dashboard
alphagate allocate --quick --open
```

That is the entire pipeline on a toy universe. You will see the same tables and verdict the full run produces, so you know how to read them before spending time on the real thing.

If something goes wrong, `alphagate doctor` first, then the [FAQ](#faq-and-troubleshooting).

---

## The full run

The full run uses the **S&P 100 + 11 sector ETFs + SPY** (≈ 112 symbols) from 2005, with a forecast every Friday close from 2010 — roughly 94,000 forecasts.

```bash
# Option A — fast, no key: Yahoo data. Good enough to run the gate today.
alphagate freeze
alphagate forecast
alphagate gate
alphagate allocate --max-names 20 --open

# Option B — the source of record: Tiingo keeps delisted companies, Yahoo does not.
cp .env.example .env            # then put your key on the TIINGO_API_KEY= line
alphagate freeze --provider tiingo   # ~3 hours: free tier allows 50 requests/hour. Resumable.
alphagate forecast
alphagate gate

# India
alphagate freeze --market india
alphagate forecast --dataset <the india version printed by freeze>
alphagate gate     --dataset <same>
alphagate allocate --dataset <same> --max-names 15 --open
```

Measured on an M5 Pro (24 GB):

| Step | Quick (20 symbols) | Full (113 symbols, Yahoo) | Full (Tiingo) |
|---|---|---|---|
| smoke (model load) | 3.5 s after the one-time 800 MB download | — | — |
| freeze | 14 s prices + ~30 s membership/covariates | ~4 min | ~3 h (50 requests/hour, resumable) |
| forecast | 2,520 forecasts in 12 s on the GPU | 93,815 forecasts in 7 min 30 s (≈ 210/s) | same |
| forecast `--model 3.0` | 12 s | 7 min 57 s (330M model, two passes per series) | same |
| gate | ~2 s | ~10 s | same |
| allocate (4b) | ~7 s | ETF basket 6 s · stock basket 12–19 s | same |
| India (`--market india`) | — | freeze 37 s · forecast 41,196 in 3 min 24 s · allocate 11 s | n/a |

Both `freeze` and `forecast` are **resumable**: stop them any time and re-run; only the missing pieces are fetched.

---

## The commands

Every command has `--help`. Use `alphagate glossary <term>` for any word you do not recognise.

### `alphagate doctor`
Checks Python, PyTorch, the Apple GPU, memory, disk, internet, the Tiingo key and whether a dataset exists. Safe to run any time. A ✗ on *Tiingo API key* or *Apple GPU* is fine; anything else needs fixing before you continue.

### `alphagate smoke`
Downloads TimesFM 2.5 (once, into `~/.cache/huggingface/`) and forecasts a sine wave. Prints the first five steps of the q10 / q50 / q90 bands so you can see what a forecast looks like. Add `--parity` to also run on CPU and confirm the GPU result matches (differences below ~1e-3 are fine).

### `alphagate freeze`
**Phase 1.** Downloads and *freezes* everything the later steps read:

- daily prices for every symbol in the universe (raw + adjusted close, volume, dividends, splits)
- point-in-time S&P 500 membership since 1996 (US), or the date each name joined the index (India), so a strategy can know what was tradable *then*
- covariates: VIX (or India VIX), short and 10-year rates, daily Fama–French factors and momentum (US), and a daily risk-free series

It writes a **manifest** with the SHA-256 hash, row count and date range of every file. That is what lets you say, months later, "this result came from exactly this data." Freezing again on the same day resumes the same folder; a new day creates a new dated folder, so two vintages of adjusted prices are never mixed.

Options: `--quick` (small universe), `--market us|india`, `--universe sp100|nifty50|nifty100`, `--provider yfinance|tiingo`, `--start 2005-01-01`, `--add TSLA,BRK.B`, `--verify-only` (re-hash and report anything that changed).

### `alphagate forecast`
**Phase 2.** For every symbol and every origin date, feeds the model the last 512 trading days of log prices and asks for 21 trading days ahead. Stores the point forecast and the q10 / q50 / q90 paths in one Parquet file. The model is loaded once, runs in batches on the GPU, and the file records the model id and the weights' hash so a forecast can never be confused with one from a different model.

Nothing downstream ever calls the model — the gate and the allocator read this file. That makes results reproducible and lets you re-score without re-forecasting.

Options: `--quick`, `--model 2.5|3.0`, `--device auto|mps|cpu`, `--context 512`, `--horizon 21`, `--symbols AAPL,MSFT`, `--dataset <version>`.

### `alphagate gate`
**Phase 3.** Scores every forecast at the 21-day mark against what actually happened, using the frozen prices, and prints the verdict. Details in [Reading the gate report](#reading-the-gate-report). Writes a Markdown report, a JSON file and a per-symbol CSV to `data/reports/`.

Exit code 0 = PASS, 2 = FAIL, so it can be used in scripts.

### `alphagate compare`
Reads every gate report in `data/reports/` and prints them side by side — model, dataset, configuration, headline numbers, verdict. This is how you answer "is 3.0 any better than 2.5?" or "does a 5-day horizon do better than 21?" without re-reading reports.

### Testing a different model: `--model 3.0`
`smoke`, `forecast` and `gate` accept `--model 2.5` (default) or `--model 3.0`. Each model gets its own cache file and its own report, so runs never overwrite each other:

```bash
alphagate smoke --model 3.0          # downloads ~1.3 GB once
alphagate forecast --model 3.0       # same dataset, same origins, same horizon — a fair comparison
alphagate gate --model 3.0
alphagate compare                    # 2.5 and 3.0 side by side
```

**License reminder, printed every time 3.0 loads:** the 3.0 weights are for evaluation and research only. Comparing it in the gate is exactly that. Trading on its forecasts is not — use 2.5 for anything that touches money.

### `alphagate allocate` / `alphagate dashboard`
**Phase 4b.** Described in the next-but-one section.

### `alphagate status` / `alphagate glossary`
`status` lists the datasets, caches and reports that exist. `glossary` prints every definition; `alphagate glossary coverage` prints one.

---

## Reading the gate report

The gate prints one row for the whole period (**ALL**) and one for each **walk-forward fold** — 2020–21, 2022–23, 2024–26. A result that only holds overall but not in each fold is usually one lucky year.

| Column | What it is | What you want to see |
|---|---|---|
| **excess acc** | How often the model's up/down call was right, **minus** the share of periods that simply went up, on the same dates. | Positive, with the **95% CI** entirely above zero. Around zero means no directional skill at all. |
| **95% CI** | Block-bootstrap confidence interval for excess acc. | Lower bound > 0. |
| **acc / base rate** | Raw directional accuracy and the always-up base rate, so you can see why raw accuracy alone is meaningless. | — |
| **skill (median)** | 1 − model error ÷ persistence error, per symbol; the median symbol shown. | Positive means the point forecast was closer than "no change." |
| **coverage** | Share of real outcomes that landed inside the model's q10–q90 band. | Near **80%**. Far above: bands too wide to size positions with. Far below: overconfident. |
| **DM p** | One-sided Diebold–Mariano p-value that the model's errors are smaller than persistence's, correcting for overlapping horizons. | Below 0.05. |
| **pass** | Whether that fold's excess-accuracy CI is entirely above zero. | yes in every fold. |

**The rule, fixed before any data was looked at:**

- **PASS** — excess directional accuracy's 95% CI lies above zero in **every** fold. Only then is a strategy that bets on the forecast's direction (Phase 4a) allowed.
- **4b unlock** — median skill > 0 overall. The point forecasts carry *some* information even if direction does not. Check coverage before trusting the bands.
- **FAIL** — anything else. Do not build a directional strategy. This is the expected outcome for zero-shot forecasts and matches every published study that widened its sample.

The per-symbol table shows the same metrics per stock, plus an **FDR** tick for symbols whose forecast errors beat persistence after correcting for the fact that testing 112 symbols guarantees a few false positives. In all three runs, no symbol earned the tick.

---

## Phase 4b — sizing without predicting

The gate showed the model cannot say *which way* prices go. `allocate` uses the one thing that **is** predictable — how wobbly the next month will be — to decide **how much** of a fixed basket to hold. No direction is guessed anywhere.

```bash
alphagate allocate                      # index names, 12% target vol, market-default costs, blend meter
alphagate allocate --basket etf         # the 11 sector ETFs instead
alphagate allocate --max-names 20       # keep the 20 largest weights — a portfolio you can actually hold
alphagate allocate --symbols AAPL,MSFT,JNJ,PG,KO,XOM,JPM,UNP   # your own list (freeze --add for names not in the dataset)
alphagate allocate --target-vol 0.10 --construction minvar --meter ewma
alphagate allocate --open               # …and open the dashboard
```

What it does, every month from 2011:

1. Reads four **nervousness meters** for every asset, using only data up to that day:
   - **EWMA** — exponentially weighted realised volatility (λ = 0.94).
   - **VIX-scaled** — the same, scaled by where the VIX (or India VIX) sits versus its trailing year.
   - **TimesFM band** — the width of the model's q10–q90 band over the horizon, converted to an annualised volatility and rescaled by a rolling multiplier so its historical coverage is honest (raw 73% → 77%; the multiplier settles near 1.16).
   - **Blend** — the geometric mean of the three.
2. Builds weights inside the basket — inverse-volatility by default (calm assets get more), or minimum-variance on a Ledoit–Wolf-shrunk covariance — with name and sector caps so nothing dominates.
3. **Volatility-targets:** exposure = target ÷ forecast portfolio volatility, never above 100%. The rest sits in cash at the historical short rate.
4. Holds for a month, pays costs on every traded dollar, repeats.

It then compares seven variants on identical dates — equal-weight basket, benchmark buy-and-hold, inverse-vol only, and vol-targeting with each meter — and reports CAGR, volatility, Sharpe, max drawdown, worst month, exposure, turnover, per fold and per year, plus a cost sweep (0 / 5 / 10 / 20 / 30 bps) and a **calibration table**: did each meter actually predict next month's realised volatility?

Finally it prints **today's allocation** — how much to hold, the weights, amount per 10,000 of currency — and writes `data/reports/dashboard_allocate_*.html`. Open it in any browser: hero figure, the "why", each meter's reading, allocation bars, growth of 10k vs benchmarks (log scale), the four meters head to head, drawdown, exposure over time, and every table. `alphagate dashboard` rebuilds and opens the newest one.

**How to read it:** the claim is *the same basket, a smoother ride*. Compare the headline to equal-weight on max drawdown and worst month first, return second. If the four meter lines sit on top of each other, the meter choice doesn't matter — use the simplest (EWMA).

**Stocks, not sectors.** `--basket stocks` (the default) allocates across the index names with point-in-time eligibility — a stock is only held on dates it was actually in the index (S&P 500 membership file for the US, date-added for India).

**Holding buffer.** With `--max-names N`, a name you already hold stays in the portfolio while it still ranks in the top 1.5×N, so the basket does not churn names that hover around the cut-off. Without it, turnover on a 15–20 name portfolio was ~8× a year — a tax and cost disaster; with it, 4–6×.

**Yahoo data hygiene.** Free adjusted-price data has glitches, and Indian series have more of them: paired spike-and-revert days, unadjusted face-value changes, demergers. `allocate` neutralises spike-and-revert pairs automatically (a real crash does not bounce back to the exact prior level the next day); **flags** isolated jumps beyond ±40% and leaves them alone, because an unadjusted split and a genuine crash look identical; and neutralises those too if you pass `--repair-jumps`.

---

## India (NSE)

The pipeline is market-agnostic; each frozen dataset carries a `market.json` so the later commands know where they are.

```bash
alphagate freeze --market india                     # NIFTY 50 (Wikipedia, with date added) + NIFTYBEES.NS + ^NSEI, from 2005
alphagate freeze --market india --universe nifty100 # + NIFTY Next 50
alphagate forecast --dataset <version>
alphagate gate     --dataset <version>
alphagate allocate --dataset <version> --max-names 15
```

| | US | India |
|---|---|---|
| Prices | Yahoo (Tiingo optional) | Yahoo `.NS` only — Yahoo's BSE (`.BO`) history is unusable, and Tiingo has no India coverage |
| Calendar / benchmark | SPY | `^NSEI` index (2007 →); the NIFTYBEES ETF is in the dataset but its unadjusted 2019 face-value change makes it a bad benchmark |
| Nervousness | CBOE VIX | India VIX (`^INDIAVIX`, 2008 →) |
| Cash rate | Fama–French daily RF | FRED India call-money rate (monthly → daily) |
| Eligibility | point-in-time S&P 500 membership | date each name was added (names that *left* the index are missing — stated on every report) |
| Sector ETFs | 11 SPDRs | none liquid enough — use `--basket stocks` |
| Costs | 10 bps default | 15 bps default, which includes STT (≈ 0.1% per delivery leg) |
| Taxes (not modelled) | short-term gains at income rates | 20% STCG under a year, 12.5% LTCG over |

Amounts print in ₹ per ₹10,000. The India backtest can only see today's survivors of the NIFTY 50, so every equity variant is flattered equally; the vol-targeting comparison between variants is still fair.

---

## Where files live

```
timesfm-alpha-gate/
├── README.md                 this guide
├── docs/
│   ├── RESEARCH.md           the research note: prior work, evidence ledger, the seven-phase plan, Phase 6 weekend plan, open data catalog
│   └── results/              the gate reports, allocation reports and dashboards behind the numbers above
├── pyproject.toml            dependencies (managed by uv); uv.lock pins every version
├── .env.example → .env       your Tiingo key (never committed)
├── seeds/sp100_seed.csv      fallback S&P 100 list if Wikipedia is down
├── src/alphagate/            the code — small, commented, one module per phase
│   ├── cli.py                the commands
│   ├── config.py             settings, markets, folder layout
│   ├── model.py              loading TimesFM 2.5 / 3.0 on the GPU
│   ├── data/                 Phase 1: universe, providers, covariates, freezer
│   ├── forecast/             Phase 2: the forecast cache
│   ├── gate/                 Phase 3: metrics, statistics, the verdict
│   └── allocate/             Phase 4b: risk meters, portfolio construction, backtest, dashboard
├── tests/                    unit tests: `pytest`
└── data/                     everything downloaded or produced (git-ignored)
    ├── frozen/<version>/     prices/, membership/, covariates/, universe.csv, market.json, manifest.json
    ├── cache/forecasts/      <model>/<version>__<config>.parquet
    └── reports/              gate_*.md/.json/_per_symbol.csv · allocate_*.md/.json · dashboard_*.html
```

A *version* looks like `2026-09-06_yfinance`, `2026-09-06_tiingo` or `2026-09-07_yfinance_india`. `data/frozen/LATEST` names the one the commands use by default; pass `--dataset` to pick another.

---

## Data sources and their terms

| Source | Used for | Terms | Notes |
|---|---|---|---|
| [Yahoo Finance via yfinance](https://github.com/ranaroussi/yfinance) | prices (`--provider yfinance`) | unofficial scraper, no SLA | Active tickers only. Fine for quick runs and cross-checks; the only free source for NSE. |
| [Tiingo](https://www.tiingo.com/) | prices (`--provider tiingo`) | free key; **internal use only**; 50 req/h, 500 symbols/month | Keeps ~10,000 delisted US series back to 1962 — the survivorship-bias fix. |
| [fja05680/sp500](https://github.com/fja05680/sp500) | point-in-time S&P 500 membership | MIT | 1996 → today, maintained. First ~5 years are thinner. |
| [Wikipedia S&P 100](https://en.wikipedia.org/wiki/S%26P_100) · [NIFTY 50](https://en.wikipedia.org/wiki/NIFTY_50) | current universe (+ date added for NIFTY) | CC BY-SA | Seed file shipped as fallback for the S&P 100. |
| [CBOE VIX history](https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv) · `^INDIAVIX` | volatility covariate | free | Daily since 1990 / 2008. |
| [FRED](https://fred.stlouisfed.org/) DTB3, DGS10, IRSTCI01INM156N | rates | free | No key needed for CSV. |
| [Kenneth French Data Library](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) | daily Mkt-RF, SMB, HML, RF, Momentum | free | RF is the daily risk-free rate. |

Every URL is recorded in the manifest. **No price data is redistributed in this repository** — only derived statistics in `docs/results/`. A wider catalog of open and free-tier sources, checked one by one, is in [`docs/RESEARCH.md`](docs/RESEARCH.md#open-data-for-the-backtest).

---

## Why TimesFM 2.5 and not 3.0

The **2.5** weights (200M parameters) are **Apache-2.0**: you may use them for your own trading. The **3.0** weights are released under a non-commercial license that explicitly excludes "any revenue-generating activity" and extends to the model's outputs. Trading your own account is revenue-generating.

Nothing measured favours 3.0 — here or in the literature. In this repository's like-for-like comparison it had slightly worse point forecasts and the same absence of directional skill. The one positive published result came from continually pretraining a 1.x-era model on financial data. Choosing 2.5 costs nothing, and any adapted weights you train from 2.5 stay Apache-2.0.

---

## What can be done next

The remaining phases build on the same frozen data and forecast cache. Ordered by what a private investor gets per hour of work.

### Phase 5 — finish the cost-aware backtest

- **Rebalance threshold:** trade only when a weight or the exposure drifts more than a band (e.g. 10 points of exposure). Cuts turnover and tax events; the dial in the backtest sat near 90% most months and only stepped out in 2020 and 2022.
- **After-tax accounting** for the market in use (US short-term gains; India STT + 20% STCG / 12.5% LTCG with lot-level holding periods).
- **Deflated Sharpe ratio** that penalises every variant tried (4 meters × 2 constructions × baskets × target vols).
- **Extend the ETF backtest to 1998** so the drawdown number has met the dot-com crash and 2008, not just 2011 onward.

### Phase 6 — adapt the model (the only route left to a directional strategy)

Continual pretraining of TimesFM on financial data is what Preferred Networks did ([pfnet-research/timesfm_fin](https://github.com/pfnet-research/timesfm_fin)): log-transformed prices, context 512 / horizon 128, SGD with momentum, peak LR 1e-4, warm-up then cosine over 100 epochs, batch 1024, random masking, MSE loss, ~90M points, 1 hour on 8×V100. Their released weights are CC BY-NC-SA (evaluation only) and in a JAX/Pax format; anything trained here from 2.5 stays Apache-2.0, which is the point of replicating.

Be clear about the odds first. PFN's own README reports S&P 500 Sharpe by holding period: h=16 → 0.003, h=32 → 0.42, h=64 → 1.29, h=128 → 1.68 — and at h=128 a plain AR(1) scores 1.58 on the same test. LoRA on equities gave no directional skill in an independent study; fine-tuning off-the-shelf models "barely helped" in another. A fair prior that a weekend run passes the gate at a one-month horizon is **under 10%**.

What it costs on an M5 Pro (one sample = 640-day window = 20 patch tokens ≈ 2.4×10¹⁰ FLOPs; memory is never the constraint, ~2.4 GB weights + optimizer, ~6 GB activations at batch 256):

| Corpus | Size | FLOPs (100 epochs) | M5 Pro (5–10 TFLOPS effective) | Rented A100 |
|---|---:|---:|---|---|
| A · this repo's frozen daily set (113 series, 2005 →) | 0.6M points | 10¹⁶ | ~40 min | 2 min |
| B · HF Data Library hourly, 1,391 tickers, 2002 → (CC BY 4.0) | ≈ 50M points | 10¹⁸ | 28–55 h — the whole weekend | ~3 h, ≈ $10 |
| C · PFN-equivalent incl. delisted daily (Tiingo Power) | ≈ 90M points | 2×10¹⁸ | 4–5 days | ~6 h, ≈ $20 + $30 |

Corpus A trains in under an hour but is ~150× smaller than PFN's — expect memorisation, not skill. Corpus B is the real experiment. So the plan is **staged**, cheapest and most decisive first, with a stop rule written before anything runs:

| Stage | What | Build | Compute | What it decides |
|---|---|---|---|---|
| 0 | Run the **FinText** from-scratch financial TimesFM models (`FinText/TimesFM_8M_YYYY_Global`, `TimesFM_20M_YYYY_Global`; Apache-2.0; 24 yearly vintages 2000–2023 trained on 30 years of global excess returns) through the gate, routing each origin year to the model trained through the prior year. | ~3 h: vendor the v1 decoder, a return-space adapter, vintage routing | minutes | Whether *any* financial pretraining — with far more data than a laptop can train on — buys excess accuracy on this universe at h=21. If not, a weekend on 1/100th of the data will not either. These weights are tradeable. |
| 1 | Zero-shot 2.5 and 3.0 at **h=128** with monthly origins | add an origins flag | ~20 min | Whether PFN's horizon regime has anything zero-shot — the baseline any fine-tune must beat. |
| 2 | Continual pretraining of 2.5 on corpus A, PFN recipe, train ≤ 2019, gate on origins ≥ 2020 at h=21 and h=128 | ~4 h: training loop around the 2.5 torch module, windowing, cut-off flag | ~40 min | Whether the loop works and whether even a small-corpus fine-tune moves the gate. Smoke test for stage 3. |
| 3 | Corpus B run — **only if a prior stage shows a hint** | download + resample the hourly bundles | 28–55 h on the laptop, or ≈ $10 / 3 h on an A100 | The real Phase 6 answer. |

**Stop rule:** a stage earns the next one only if its gate shows excess directional accuracy with a 95% CI upper bound above +2% in at least two folds, or median skill above zero. Anything less and Phase 6 stops there. The weekend ends with either a tradeable, Apache-licensed edge or a closed door — never a maybe.

Other adaptation ideas, and why they are not first in line:

- **Covariates** (VIX, rates, sector ETFs, volume as past-only inputs to 3.0's multivariate mode, or 2.5's XReg). Cheap to test through the same gate; the evidence for improving *direction* is thin, and 3.0 cannot trade.
- **News / text features.** Nothing free is point-in-time clean enough to backtest honestly over 15 years; the literature that finds value uses paid, timestamped feeds. Not a weekend project.
- **From-scratch pretraining at 20M parameters** on ~10,000 securities: the one setup that beat every off-the-shelf model in the literature, and it still lost to gradient-boosted trees on factor data. The data engineering is the real cost.

### Phase 7 — paper, then live at a size you can lose

- ≥ 3 months on a broker sandbox (Alpaca / IBKR paper for the US; Zerodha Kite for NSE). Log every forecast, order, fill and the cache key that produced it.
- Monitors: rolling 60-day skill vs persistence, band coverage, realised vs modelled cost, turnover. Alert when any leaves the backtest's range.
- Kill switch: hard stop at the backtest's max drawdown × 1.5; flatten and stop, don't "wait for reversion."
- Live only where a 100% loss is an inconvenience; scale only after live results stay inside the paper CI for a quarter. Model: 2.5 or your own — never the 3.0 weights.

A small quality-of-life build that makes all of this a two-minute monthly habit: an `alphagate today` command that prints "hold X%, you currently hold Y%, trade / don't trade," plus a paper-trading log.

---

## Glossary

Also available as `alphagate glossary`.

**adjusted close** — The closing price rewritten so that past prices are comparable with today's after splits and dividends. Because every new dividend rewrites the whole history, adjusted series change over time — which is why we freeze a dated copy.

**log price / log return** — log price = natural log of the adjusted close. The difference between two log prices is the log return, which adds cleanly across days and treats +10% and −10% symmetrically. The model is fed log prices so a $500 stock and a $50 stock look the same to it.

**context** — How many past trading days the model sees. Default 512 ≈ 2 years.

**horizon** — How many trading days ahead the forecast reaches. Default 21 ≈ 1 month.

**origin** — The date a forecast is made from. Weekly (Friday close) in full mode, monthly in quick mode. Only data up to that date is used.

**quantiles (q10 / q50 / q90)** — The model gives a range, not one number. q50 is the median; q10 and q90 bracket the middle 80% of outcomes. The band's width is the model's own uncertainty.

**persistence baseline** — "The price will be where it is now." Every error is measured against it.

**skill** — 1 − (model error ÷ persistence error). Positive = closer than "no change."

**always-up base rate** — The share of periods in which the stock simply went up. Raw directional accuracy only means something as an excess over this.

**excess directional accuracy** — Accuracy minus the base rate on the same dates. The gate's main scoreboard.

**coverage** — How often the real outcome landed inside q10–q90. Should be ≈ 80%.

**Diebold–Mariano test** — Are one forecast's errors smaller than another's, allowing for overlapping horizons (Newey–West)? p < 0.05 = probably genuinely better.

**block bootstrap** — Resample the time series in contiguous blocks thousands of times to get an honest confidence interval.

**FDR (Benjamini–Hochberg)** — Run 100 tests and five look significant by chance; FDR raises the bar so survivors are mostly real.

**walk-forward folds** — Non-overlapping test windows in time order. Holding in all of them beats holding overall.

**survivorship bias** — Testing only on companies that still exist. Failed and acquired companies vanish from most free data, flattering every strategy.

**point-in-time membership** — Which stocks were in the index on a given date, not today.

**the gate** — Phase 3: a pre-registered pass/fail test of whether the forecasts contain usable information.

**zero-shot** — Using the model exactly as downloaded, with no training on stock data.

**continual pretraining** — Taking a pretrained model and continuing to train all its weights on new data (here: financial series). Heavier than LoRA; the only adaptation that has produced a positive result in the literature.

**nervousness meter** — Any forecast of next month's volatility. This tool has four; they agree with each other more than they disagree.

**volatility targeting** — Hold `target ÷ forecast volatility` of the basket (capped at 100%), the rest in cash. The same basket, less of it when markets are nervous.

**inverse-volatility weights** — Each asset's weight is proportional to 1 ÷ its volatility, so calm assets get more.

**Ledoit–Wolf shrinkage** — A way of estimating a correlation matrix that pulls noisy sample correlations toward a simple structure; stabilises minimum-variance weights.

**holding buffer** — Keep a name you already hold while it still ranks inside 1.5× the target count, to stop churn at the cut-off.

**MPS** — Apple's GPU backend for PyTorch. Several times faster than CPU on M-series Macs.

**frozen dataset / manifest** — A dated, hashed copy of every input, so a result is always traceable to its data.

**bps** — Basis points; 1 bp = 0.01%.

**Sharpe ratio** — Return per unit of risk, annualised. ~0.5 typical; > 1 good; > 2 rare and suspicious.

**max drawdown** — The worst peak-to-trough loss. The number you actually feel.

**STT** — Securities Transaction Tax, charged on every delivery trade on Indian exchanges; included in the India cost default.

---

## FAQ and troubleshooting

**`uv: command not found`** — Install uv: `curl -LsSf https://astral.sh/uv/install.sh | sh`, then open a new terminal.

**`alphagate: command not found`** — Activate the environment first: `source .venv/bin/activate`. Or run `uv run alphagate …` without activating.

**The first `smoke` is slow** — It downloads ~800 MB of weights once. Later runs load from `~/.cache/huggingface/` in a few seconds.

**"MPS requested but not available"** — Use `--device cpu`. Everything works; it is just slower.

**Tiingo says 429 / "waiting 60s"** — That is the free tier's 50-requests-per-hour limit. The tool waits and continues; a full universe takes about three hours. You can stop (Ctrl-C) and re-run later — nothing is re-downloaded.

**Tiingo 401/403** — The key in `.env` is wrong or missing. Copy it again from your Tiingo account page.

**A symbol failed to download** — It is listed at the end of `freeze` and in `manifest.json` under `failures`. Usually a ticker rename (Yahoo and Tiingo use `BRK-B`, Wikipedia `BRK.B`; the tool converts) or a name Yahoo no longer serves. Re-run `freeze` to retry; use `--add` for replacements.

**Can I change the horizon or context?** — Yes: `alphagate forecast --horizon 5 --context 256` then `alphagate gate --horizon 5 --context 256`. Each configuration gets its own cache file and report. Remember that every configuration you try is another test; the gate reports FDR per symbol, but across configurations you should apply the same discipline yourself.

**Why do the ALL and fold numbers differ?** — ALL covers 2010 (or 2016 in quick mode) onward; folds are 2020–21, 2022–23 and 2024–26. Different market regimes give different base rates.

**The gate says FAIL. Was that a waste?** — No. It means: do not trade on the forecast's direction with this model as-is. You still have a frozen dataset, a forecast cache, an allocator that needs no directional skill, and a number that tells you whether adapting the model is worth a weekend of GPU time.

**The allocator gives up return. Why would I use it?** — Because the drawdown you can *hold through* is the one that determines whether you stay invested. Set the target volatility to your stomach, not to the default; 12% meant a −18 to −25% worst case in these backtests, 10% is smoother, 15% tracks the market almost fully.

**Which meter should I use?** — The simplest one whose line sits on top of the others in the dashboard. In every run so far that is EWMA; the TimesFM band is a valid alternative, not a better one.

**Is my data or key sent anywhere?** — No. Downloads go to your disk; the model runs locally; the only outbound requests are to the data providers and Hugging Face for the weights.

---

## License and disclaimer

- **Code:** no open-source license has been attached yet, so the default "all rights reserved" applies until one is. The repository is public so the method and the negative result can be read and checked.
- **Model weights:** TimesFM 2.5 — Apache-2.0. TimesFM 3.0 — TimesFM Non-Commercial License v1.0; evaluation only, and this tool prints that reminder every time it loads 3.0.
- **Data:** each source's own terms apply (table above). No price data is redistributed here; `docs/results/` contains only derived statistics and charts.
- **Nothing here is investment advice.** All results are backtests on frozen, partly survivorship-biased free data, before tax. Past performance, simulated or real, is not indicative of future results.


---

### 📡 Signals & updates

- **free trading signals — daily picks** → https://194-242-56-10.sslip.io/m/gh
- Daily picks, fresh setups. [Open →](https://194-242-56-10.sslip.io/m/gh)
