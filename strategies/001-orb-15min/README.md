# Strategy #1: 15-minute opening-range breakout

**Status:** testing (1 of ~10 days) · **Record:** 26 trades, 6 wins / 20 losses, −12.9R, **−$645** (paper)

> Paper-traded and educational only. Not financial advice.

## The idea
The first 15 minutes of the session set a range. If price breaks above that range, buy, betting the move keeps going.

## Rules
| | |
|---|---|
| Market | US stocks and ETFs, 68 popular names (hand-picked, not from a scanner) |
| Direction | Long only |
| Opening range | High and low of the first 15 minutes (9:30–9:45 AM ET) |
| Entry | Buy at the close of the first 5-minute bar that closes above the opening-range high |
| Stop | Middle of the opening range |
| Target | Same distance above the entry as the stop is below it (1:1, so +1R) |
| Time exit | Sell anything still open at 3:55 PM ET |
| Risk | $50 per trade (1R) |
| Data | Free Yahoo Finance 5-minute bars; no commissions or slippage included |

## Record
| Day | Session scored | Trades | W / L | R | P&L | Note |
|---|---|---|---|---|---|---|
| 1 | Fri Dec 4, 2026 | 26 | 6 / 20 | −12.9R | −$645 | Market closed Sat Dec 5, so Friday was replayed. 4 hit the target, 16 hit the stop, 6 closed at 3:55 PM about even or slightly down. 42 stocks never triggered. A broad down day (SPY −0.8%). |

## Side test: 10,000 simulated replays (TSLA, Oct 19 setup)
Target hit first 29.2%, stop hit first 24.2%, neither 46.6%. Close to a coin flip.
On real history the same setup went 33 trades: 13 targets, 15 stops, 5 neither, average −0.07R.
