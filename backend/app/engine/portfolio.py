from __future__ import annotations

from uuid import uuid4

from .models import OrderIntent, PortfolioState, Position, Trade, utc_now_iso


class PaperPortfolio:
    def __init__(self, starting_cash: float, fee_bps: float = 1.0, allow_short: bool = True):
        self.cash = float(starting_cash)
        self.fee_bps = float(fee_bps)
        self.allow_short = allow_short
        self.positions: dict[str, Position] = {}
        self.realized_pnl = 0.0
        self.fees_paid = 0.0

    def state(self, prices: dict[str, float]) -> PortfolioState:
        marked: dict[str, Position] = {}
        unrealized = 0.0
        market_value = 0.0
        for symbol, pos in self.positions.items():
            price = float(prices.get(symbol, pos.market_price or pos.avg_price))
            marked_pos = Position(symbol=symbol, quantity=pos.quantity, avg_price=pos.avg_price, market_price=price)
            marked[symbol] = marked_pos
            unrealized += marked_pos.unrealized_pnl
            market_value += marked_pos.quantity * price
        equity = self.cash + market_value
        return PortfolioState(
            cash=round(self.cash, 4),
            equity=round(equity, 4),
            realized_pnl=round(self.realized_pnl, 4),
            unrealized_pnl=round(unrealized, 4),
            fees_paid=round(self.fees_paid, 4),
            positions=marked,
        )

    def submit_order(self, order: OrderIntent) -> tuple[bool, Trade | None, str | None]:
        if order.quantity <= 0 or order.notional <= 0:
            return False, None, "Rejected: order quantity and notional must be positive."
        side = order.side.upper()
        if side not in {"BUY", "SELL"}:
            return False, None, f"Rejected: unsupported order side {order.side}."
        if side == "BUY":
            return self._buy(order)
        return self._sell(order)

    def _fee(self, notional: float) -> float:
        return notional * self.fee_bps / 10_000

    def _get_position(self, symbol: str) -> Position:
        return self.positions.get(symbol, Position(symbol=symbol))

    def _set_or_remove_position(self, pos: Position) -> None:
        if abs(pos.quantity) < 1e-10:
            self.positions.pop(pos.symbol, None)
        else:
            self.positions[pos.symbol] = pos

    def _buy(self, order: OrderIntent) -> tuple[bool, Trade | None, str | None]:
        fee = self._fee(order.notional)
        total_cost = order.notional + fee
        if total_cost > self.cash + 1e-9:
            return False, None, f"Rejected: cash ${self.cash:.2f} is below required buy cost ${total_cost:.2f}."

        pos = self._get_position(order.symbol)
        qty = order.quantity
        remaining = qty
        realized = 0.0
        self.cash -= total_cost
        self.fees_paid += fee

        if pos.quantity < 0:
            cover_qty = min(remaining, abs(pos.quantity))
            realized += (pos.avg_price - order.price) * cover_qty
            pos.quantity += cover_qty
            remaining -= cover_qty
            if abs(pos.quantity) < 1e-10:
                pos.quantity = 0.0
                pos.avg_price = 0.0

        if remaining > 1e-10:
            if pos.quantity > 0:
                new_qty = pos.quantity + remaining
                pos.avg_price = ((pos.avg_price * pos.quantity) + (order.price * remaining)) / new_qty
                pos.quantity = new_qty
            else:
                pos.quantity = remaining
                pos.avg_price = order.price

        pos.market_price = order.price
        self.realized_pnl += realized
        self._set_or_remove_position(pos)
        trade = Trade(str(uuid4()), utc_now_iso(), order.symbol, "BUY", qty, order.price, order.notional, fee, realized, order.reason)
        return True, trade, None

    def _sell(self, order: OrderIntent) -> tuple[bool, Trade | None, str | None]:
        pos = self._get_position(order.symbol)
        if not self.allow_short and order.quantity > max(0.0, pos.quantity) + 1e-9:
            return False, None, "Rejected: sell quantity exceeds long position and shorting is disabled."

        fee = self._fee(order.notional)
        proceeds = order.notional - fee
        qty = order.quantity
        remaining = qty
        realized = 0.0
        self.cash += proceeds
        self.fees_paid += fee

        if pos.quantity > 0:
            close_qty = min(remaining, pos.quantity)
            realized += (order.price - pos.avg_price) * close_qty
            pos.quantity -= close_qty
            remaining -= close_qty
            if abs(pos.quantity) < 1e-10:
                pos.quantity = 0.0
                pos.avg_price = 0.0

        if remaining > 1e-10:
            if not self.allow_short:
                return False, None, "Rejected: shorting is disabled."
            if pos.quantity < 0:
                new_abs_qty = abs(pos.quantity) + remaining
                pos.avg_price = ((pos.avg_price * abs(pos.quantity)) + (order.price * remaining)) / new_abs_qty
                pos.quantity = -new_abs_qty
            else:
                pos.quantity = -remaining
                pos.avg_price = order.price

        pos.market_price = order.price
        self.realized_pnl += realized
        self._set_or_remove_position(pos)
        trade = Trade(str(uuid4()), utc_now_iso(), order.symbol, "SELL", qty, order.price, order.notional, fee, realized, order.reason)
        return True, trade, None
