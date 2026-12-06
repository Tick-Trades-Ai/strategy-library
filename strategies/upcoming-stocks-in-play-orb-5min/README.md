# Coming up: 5-minute opening-range breakout on "stocks in play"

**Status:** not run yet. Gets a strategy number on the day it runs.

> Paper-traded and educational only. Not financial advice.

## Where it comes from
Zarattini, Barbon & Aziz (2024), *A Profitable Day Trading Strategy For The U.S. Equity Market*, SSRN 4729284.
The paper reports returns of over 1,600% for 2016–2023. That's their backtest, not ours. Tick tests it live on paper.

## Rules (as coded in `main.py`)
1. Universe: liquid US stocks (price > $5, > 1M shares/day).
2. At 9:35 ET, rank by relative volume: first-5-minute volume ÷ the 14-day average first-5-minute volume. Keep RVOL ≥ 1 and daily ATR(14) > $0.50.
3. Trade the top 20: green first candle → buy stop at its high; red first candle → short stop at its low.
4. Stop: 10% of daily ATR from the fill.
5. Risk 1% of the account per trade, max 4× leverage.
6. Flat by 3:59 PM. No overnight positions.

## Run it
QuantConnect → new Python project → paste `main.py` → Backtest. Parameters `universe_size`, `picks`, `risk_per_trade` and `allow_shorts` can be changed in the project panel.

## Record
_Not run yet._
