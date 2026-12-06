# region imports
from AlgorithmImports import *
# endregion

# Stocks in Play: 5-minute Opening Range Breakout
# --------------------------------------------------
# Based on Zarattini, Barbon & Aziz (2024), "A Profitable Day Trading Strategy
# For The U.S. Equity Market" (SSRN 4729284).
#
# Every trading day:
#   1. Universe: the most liquid US stocks (price > $5, > 1M shares/day).
#   2. At 9:35 ET, rank them by Relative Volume: the volume of today's first
#      5 minutes divided by the average first-5-minute volume of the last
#      14 days. Keep only RVOL >= 1 and daily ATR(14) > $0.50.
#   3. Trade the top 20 "stocks in play":
#        green first candle -> buy stop at the candle's high
#        red first candle   -> sell-short stop at the candle's low (optional)
#   4. Stop-loss: 10% of the daily ATR from the fill price.
#   5. Risk 1% of the account per trade, max 4x leverage across all trades.
#   6. Everything is closed at 3:59 PM. No overnight positions.
#
# Parameters (Project panel > Parameters) let you change these without
# editing code: universe_size, picks, risk_per_trade, allow_shorts.


class StocksInPlayORB(QCAlgorithm):

    def initialize(self):
        self.set_start_date(2021, 1, 1)
        self.set_end_date(2026, 11, 30)
        self.set_cash(25_000)
        # Interactive Brokers fees and margin rules, so costs are realistic.
        self.set_brokerage_model(BrokerageName.INTERACTIVE_BROKERS_BROKERAGE, AccountType.MARGIN)
        self.settings.automatic_indicator_warm_up = True

        self._universe_size = int(self.get_parameter("universe_size", 500))
        self._picks = int(self.get_parameter("picks", 20))
        self._risk = float(self.get_parameter("risk_per_trade", 0.01))
        self._allow_shorts = int(self.get_parameter("allow_shorts", 1)) == 1
        self._stop_atr = 0.10
        self._min_atr = 0.50
        self._min_rvol = 1.0
        self._max_leverage = 4

        self._spy = self.add_equity("SPY", Resolution.MINUTE).symbol
        self.set_benchmark(self._spy)

        self.universe_settings.resolution = Resolution.MINUTE
        self.universe_settings.leverage = self._max_leverage
        self.add_universe(self._select)

        self._data = {}

        # 9:36 ET: the first 5-minute candle (9:30-9:35) is complete.
        self.schedule.on(self.date_rules.every_day(self._spy),
                         self.time_rules.after_market_open(self._spy, 6),
                         self._scan)
        # 3:59 PM ET: flat by the close.
        self.schedule.on(self.date_rules.every_day(self._spy),
                         self.time_rules.before_market_close(self._spy, 1),
                         self._flatten)

    # ---------- universe ----------
    def _select(self, fundamental):
        liquid = [f for f in fundamental
                  if f.has_fundamental_data and f.price > 5 and f.volume > 1_000_000]
        liquid.sort(key=lambda f: f.dollar_volume, reverse=True)
        return [f.symbol for f in liquid[:self._universe_size]]

    def on_securities_changed(self, changes):
        for security in changes.added_securities:
            symbol = security.symbol
            if symbol == self._spy or symbol in self._data:
                continue
            self._data[symbol] = SymbolData(self, symbol)
        for security in changes.removed_securities:
            data = self._data.pop(security.symbol, None)
            if data is not None:
                data.dispose()

    # ---------- entries ----------
    def _scan(self):
        today = self.time.date()
        candidates = []
        for data in self._data.values():
            bar = data.opening_bar
            if bar is None or bar.time.date() != today or not data.atr.is_ready:
                continue
            if data.atr.current.value < self._min_atr:
                continue
            rvol = data.relative_volume()
            if rvol is None or rvol < self._min_rvol:
                continue
            candidates.append((rvol, data))

        candidates.sort(key=lambda c: c[0], reverse=True)
        equity = self.portfolio.total_portfolio_value

        for rvol, data in candidates[:self._picks]:
            bar = data.opening_bar
            if bar.close > bar.open:
                direction, entry = 1, bar.high
            elif bar.close < bar.open and self._allow_shorts:
                direction, entry = -1, bar.low
            else:
                continue

            stop_distance = self._stop_atr * data.atr.current.value
            if stop_distance <= 0 or entry <= 0:
                continue
            qty_by_risk = equity * self._risk / stop_distance
            qty_by_leverage = equity * self._max_leverage / self._picks / entry
            quantity = int(min(qty_by_risk, qty_by_leverage))
            if quantity < 1:
                continue

            data.direction = direction
            data.stop_distance = stop_distance
            data.entry_ticket = self.stop_market_order(
                data.symbol, direction * quantity, round(entry, 2),
                tag=f"ORB entry, RVOL {rvol:.1f}")

    # ---------- stop-loss once filled ----------
    def on_order_event(self, order_event):
        if order_event.status != OrderStatus.FILLED:
            return
        data = self._data.get(order_event.symbol)
        if data is None or data.entry_ticket is None:
            return
        if order_event.order_id != data.entry_ticket.order_id:
            return
        filled = data.entry_ticket.quantity_filled
        stop_price = order_event.fill_price - data.direction * data.stop_distance
        data.stop_ticket = self.stop_market_order(
            data.symbol, -filled, round(stop_price, 2), tag="ORB stop-loss")

    # ---------- exit ----------
    def _flatten(self):
        self.transactions.cancel_open_orders()
        self.liquidate(tag="Flat by close")
        for data in self._data.values():
            data.end_of_day()


class SymbolData:
    """Per-stock state: daily ATR, today's opening candle, past opening volumes."""

    def __init__(self, algorithm, symbol):
        self._algorithm = algorithm
        self.symbol = symbol
        self.atr = algorithm.atr(symbol, 14, MovingAverageType.SIMPLE, Resolution.DAILY)
        self.opening_volumes = RollingWindow[float](14)
        self.opening_bar = None
        self.entry_ticket = None
        self.stop_ticket = None
        self.direction = 0
        self.stop_distance = 0.0
        self._consolidator = algorithm.consolidate(symbol, timedelta(minutes=5), self._on_five_minute_bar)

    def _on_five_minute_bar(self, bar):
        if bar.time.hour == 9 and bar.time.minute == 30:
            self.opening_bar = bar

    def relative_volume(self):
        if self.opening_bar is None or not self.opening_volumes.is_ready:
            return None
        past = list(self.opening_volumes)
        average = sum(past) / len(past)
        if average <= 0:
            return None
        return self.opening_bar.volume / average

    def end_of_day(self):
        if self.opening_bar is not None:
            self.opening_volumes.add(float(self.opening_bar.volume))
        self.opening_bar = None
        self.entry_ticket = None
        self.stop_ticket = None
        self.direction = 0

    def dispose(self):
        self._algorithm.subscription_manager.remove_consolidator(self.symbol, self._consolidator)
        self._algorithm.deregister_indicator(self.atr)
