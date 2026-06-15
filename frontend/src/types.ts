export type Position = {
  symbol: string;
  quantity: number;
  avg_price: number;
  market_price: number;
  notional: number;
  unrealized_pnl: number;
};

export type PortfolioState = {
  cash: number;
  equity: number;
  realized_pnl: number;
  unrealized_pnl: number;
  fees_paid: number;
  positions: Record<string, Position>;
};

export type Trade = {
  id: string;
  timestamp: string;
  symbol: string;
  side: "BUY" | "SELL";
  quantity: number;
  price: number;
  notional: number;
  fee: number;
  realized_pnl: number;
  reason: string;
};

export type StrategySignal = {
  name: string;
  value: number;
  metrics: Record<string, number>;
  threshold: number;
  comparison: string;
  reason: string;
};

export type DecisionEvent = {
  id: string;
  timestamp: string;
  cycle: number;
  mode: string;
  symbol: string;
  data_source: string;
  market_snapshot: Record<string, unknown>;
  indicators: Record<string, number>;
  strategy_signals: StrategySignal[];
  aggregate_signal: number;
  threshold: number;
  threshold_relaxation_factor: number;
  threshold_comparison: string;
  decision_type: "trade" | "rejected" | "no_trade";
  action: string;
  reason: string;
  attempted_order: null | {
    side: string;
    symbol: string;
    quantity: number;
    notional: number;
    price: number;
    reason: string;
  };
  trade: Trade | null;
  rejected: boolean;
  rejection_reason: string | null;
  fallback_signal_used: boolean;
};

export type EngineConfig = {
  symbol: string;
  mode: string;
  starting_capital: number;
  position_size_pct: number;
  fee_bps: number;
  allow_short: boolean;
  min_trade_notional: number;
  session_duration_minutes: number;
  evaluation_interval_seconds: number | null;
  base_threshold: number;
  relaxation_step_pct: number;
  no_trade_relax_after_cycles: number;
  max_event_log: number;
  alpaca_enabled: boolean;
  alpaca_data_feed: string;
  strategy_enabled: Record<string, boolean>;
  cycle_interval_seconds: number;
  time_scale_label: string;
};

export type AppState = {
  running: boolean;
  last_error: string | null;
  config: EngineConfig;
  session: {
    started_at: number | null;
    elapsed_seconds: number;
    cycle: number;
    no_trade_cycles: number;
    decision_interval_seconds: number;
    activity_guarantee: boolean;
  };
  latest_price: number;
  portfolio: PortfolioState;
  events: DecisionEvent[];
  trades: Trade[];
  equity_curve: { timestamp: string; equity: number; cycle: number }[];
};
