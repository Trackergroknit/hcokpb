"""Plain-English glossary. Shown by ``alphagate glossary`` and reused in the README."""

GLOSSARY: dict[str, str] = {
    "adjusted close": (
        "The closing price rewritten so that past prices are comparable with today's after "
        "splits and dividends. A 2-for-1 split halves every earlier price; a dividend nudges "
        "them down slightly. Because every new dividend rewrites the whole history, adjusted "
        "series change over time — which is why we freeze a dated copy."
    ),
    "log price / log return": (
        "log price = natural log of the adjusted close. The difference between two log prices "
        "is the log return, which adds up cleanly across days and treats a +10% and a −10% move "
        "symmetrically. TimesFM is fed log prices so that a $500 stock and a $50 stock look the "
        "same to it."
    ),
    "context": (
        "How many past trading days the model sees before it forecasts. Default 512 ≈ 2 years."
    ),
    "horizon": (
        "How many trading days ahead the forecast reaches. Default 21 ≈ 1 calendar month."
    ),
    "origin": (
        "The date a forecast is made from. We make one every Friday close (weekly) in full mode, "
        "or every month start in quick mode, and only use data up to that date."
    ),
    "quantiles (q10 / q50 / q90)": (
        "TimesFM does not give one number; it gives a range. q50 is the median ('half the time "
        "it ends above this'). q10 and q90 bracket the middle 80% of outcomes. The width of the "
        "q10–q90 band is the model's own uncertainty."
    ),
    "persistence baseline": (
        "The simplest possible forecast: 'the price will be where it is now'. Astonishingly hard "
        "to beat in liquid markets. Every forecast error here is measured against it."
    ),
    "skill": (
        "1 − (model error ÷ persistence error). Positive means the model's point forecast was "
        "closer to what happened than 'no change'. Zero or negative means it was not."
    ),
    "always-up base rate": (
        "The share of periods in which the stock simply went up. In a rising market that can be "
        "60–70%, so a model that always says 'up' scores 60–70% 'accuracy' without looking at "
        "anything. Directional accuracy only means something as an excess over this number."
    ),
    "excess directional accuracy": (
        "(How often the model called the direction right) − (the always-up base rate), on the "
        "same dates. Positive = skill. Around zero = none. This is the gate's main scoreboard."
    ),
    "coverage": (
        "How often the real outcome landed inside the model's q10–q90 band. It should be about "
        "80%. Much higher means the bands are too wide to be useful for sizing; much lower means "
        "the model is over-confident."
    ),
    "Diebold–Mariano test": (
        "A statistical test of whether one forecast's errors are smaller than another's, allowing "
        "for the fact that overlapping monthly forecasts are correlated (that is the 'Newey–West' "
        "part). A one-sided p-value below 0.05 means 'probably genuinely better'."
    ),
    "block bootstrap": (
        "A way to get an honest confidence interval from a time series: resample it in "
        "contiguous blocks (so nearby dates stay together) thousands of times and look at the "
        "spread of the statistic. If the 95% interval for excess accuracy does not include zero, "
        "the skill is unlikely to be luck."
    ),
    "FDR (Benjamini–Hochberg)": (
        "When you run 100 tests, five will look significant by chance. FDR correction raises the "
        "bar so that the tests that survive are mostly real. We apply it across tickers."
    ),
    "walk-forward folds": (
        "Non-overlapping test windows in time order (2020–21, 2022–23, 2024–26). A result that "
        "holds in all three is far more trustworthy than one that holds only overall."
    ),
    "survivorship bias": (
        "Testing only on companies that still exist today. Failed and acquired companies vanish "
        "from most free datasets, which makes any strategy look better than it was. We keep a "
        "point-in-time membership list and a source that still carries delisted names."
    ),
    "point-in-time (PIT) membership": (
        "Which stocks were in the S&P 500 on a given date — not which are in it today. Used to "
        "decide what was tradable on each rebalance date."
    ),
    "the gate": (
        "Phase 3 of the plan: a pre-registered pass/fail test of whether the forecasts contain "
        "any usable information. It has to pass before any strategy that bets on direction is "
        "built. Expect it to fail on zero-shot forecasts — that is what every published study found."
    ),
    "zero-shot": (
        "Using the model exactly as downloaded, with no training on stock data."
    ),
    "MPS": (
        "Apple's GPU backend for PyTorch (Metal Performance Shaders). On an M-series Mac it makes "
        "TimesFM several times faster than the CPU. `--device auto` picks it when available."
    ),
    "frozen dataset / manifest": (
        "A dated, hashed copy of every input file. The manifest lists each file's SHA-256, row "
        "count and date range, so a result can always be traced to the exact data that produced it."
    ),
    "bps": (
        "Basis points: 1 bp = 0.01%. Trading costs are quoted this way; 10 bps per side means "
        "0.1% to buy and 0.1% to sell."
    ),
    "Sharpe ratio": (
        "Return per unit of risk: average excess return divided by its volatility, annualised. "
        "Around 0.5 is typical for stocks; above 1 is good; above 2 is rare and suspicious."
    ),
    "max drawdown": (
        "The worst peak-to-trough loss over the period. The number you actually feel."
    ),
}


def lookup(term: str) -> tuple[str, str] | None:
    key = term.strip().lower()
    for k, v in GLOSSARY.items():
        if key == k.lower() or key in k.lower():
            return k, v
    return None
