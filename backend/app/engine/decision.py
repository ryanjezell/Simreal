from __future__ import annotations

from app.config import EngineConfig

from .models import DecisionEvent, MarketSnapshot, OrderIntent
from .portfolio import PaperPortfolio
from .strategies import StrategyEngine


class DecisionEngine:
    def __init__(self, config: EngineConfig, portfolio: PaperPortfolio):
        self.config = config
        self.portfolio = portfolio
        self.strategies = StrategyEngine(config)
        self.cycle = 0
        self.no_trade_cycles = 0

    def evaluate(self, snapshot: MarketSnapshot) -> DecisionEvent:
        self.cycle += 1
        price = snapshot.price
        prices = {snapshot.symbol: price}
        portfolio_before = self.portfolio.state(prices)
        signals, indicators, aggregate, threshold, relaxation, fallback_used = self.strategies.compute(snapshot, self.no_trade_cycles)

        side: str | None = None
        if aggregate >= threshold:
            side = "BUY"
            reason = f"Aggregate signal {aggregate:.3f} met buy threshold {threshold:.3f}."
        elif aggregate <= -threshold:
            side = "SELL"
            reason = f"Aggregate signal {aggregate:.3f} met sell threshold -{threshold:.3f}."
        else:
            reason = f"No trade: aggregate signal {aggregate:.3f} stayed inside threshold band +/-{threshold:.3f}."

        attempted_order: OrderIntent | None = None
        trade = None
        rejection_reason = None
        rejected = False
        action = "HOLD"
        decision_type = "no_trade"

        if side:
            max_notional = self.config.max_position_notional(portfolio_before.equity)
            notional = max_notional
            quantity = notional / price if price > 0 else 0.0
            attempted_order = OrderIntent(side=side, symbol=snapshot.symbol, quantity=quantity, notional=notional, price=price, reason=reason)
            if self.config.min_trade_notional > 0 and notional < self.config.min_trade_notional:
                rejected = True
                rejection_reason = (
                    f"Rejected: configured min_trade_notional ${self.config.min_trade_notional:.2f} exceeds "
                    f"max position ${notional:.2f}."
                )
            else:
                accepted, trade, rejection_reason = self.portfolio.submit_order(attempted_order)
                rejected = not accepted
            if trade:
                action = trade.side
                decision_type = "trade"
                self.no_trade_cycles = 0
            else:
                action = "REJECTED"
                decision_type = "rejected"
                self.no_trade_cycles += 1
                if rejection_reason:
                    reason = f"{reason} {rejection_reason}"
        else:
            self.no_trade_cycles += 1

        portfolio_after = self.portfolio.state(prices)
        comparison = f"aggregate {aggregate:.3f} vs buy >= {threshold:.3f}, sell <= {-threshold:.3f}; action {action}"
        return DecisionEvent(
            cycle=self.cycle,
            mode=self.config.mode,
            symbol=snapshot.symbol,
            data_source=snapshot.source,
            market_snapshot=snapshot.compact(),
            indicators=indicators,
            strategy_signals=signals,
            aggregate_signal=round(aggregate, 6),
            threshold=round(threshold, 6),
            threshold_relaxation_factor=round(relaxation, 6),
            threshold_comparison=comparison,
            decision_type=decision_type,
            action=action,
            reason=reason,
            attempted_order=attempted_order,
            trade=trade,
            rejected=rejected,
            rejection_reason=rejection_reason,
            fallback_signal_used=fallback_used,
            portfolio_before=portfolio_before,
            portfolio_after=portfolio_after,
        )
