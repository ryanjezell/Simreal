import { Pause, Play, RotateCcw, TestTube2 } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import { fetchState, patchConfig, resetSession, runBacktest, startSession, stopSession } from "./api";
import { ConfigPanel } from "./components/ConfigPanel";
import { DecisionLog } from "./components/DecisionLog";
import { EquityCurve } from "./components/EquityCurve";
import { MetricTile } from "./components/MetricTile";
import { PositionsTable } from "./components/PositionsTable";
import { StrategyToggles } from "./components/StrategyToggles";
import { TradeFeed } from "./components/TradeFeed";
import { Badge } from "./components/ui/badge";
import { Button } from "./components/ui/button";
import { money, number } from "./lib/utils";
import type { AppState, EngineConfig } from "./types";

export default function App() {
  const [state, setState] = useState<AppState | null>(null);
  const [draft, setDraft] = useState<EngineConfig | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function refresh() {
    try {
      const next = await fetchState();
      setState(next);
      setDraft((current) => current ?? next.config);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to load simulator state");
    }
  }

  useEffect(() => {
    refresh();
    const handle = window.setInterval(refresh, 1000);
    return () => window.clearInterval(handle);
  }, []);

  const latestEvent = state?.events[0];
  const pnlTone = (state?.portfolio.realized_pnl ?? 0) + (state?.portfolio.unrealized_pnl ?? 0) >= 0 ? "green" : "red";
  const maxPosition = useMemo(() => {
    if (!state) return 0;
    return state.portfolio.equity * state.config.position_size_pct;
  }, [state]);

  async function handleStrategyToggle(name: string, enabled: boolean) {
    if (!state) return;
    const next = await patchConfig({ strategy_enabled: { ...state.config.strategy_enabled, [name]: enabled } });
    setState(next);
    setDraft(next.config);
  }

  async function handleApplyConfig() {
    if (!draft) return;
    const next = await patchConfig(draft);
    setState(next);
    setDraft(next.config);
  }

  async function control(action: "start" | "stop" | "reset" | "backtest") {
    const next =
      action === "start" ? await startSession() :
      action === "stop" ? await stopSession() :
      action === "reset" ? await resetSession(draft ?? undefined) :
      await runBacktest(240);
    setState(next);
    setDraft(next.config);
  }

  if (!state || !draft) {
    return <div className="flex min-h-screen items-center justify-center text-zinc-400">Loading Market Pilot Simulator...</div>;
  }

  return (
    <main className="min-h-screen bg-background px-4 py-4 text-zinc-100 md:px-6">
      <div className="mx-auto flex max-w-[1600px] flex-col gap-4">
        <header className="flex flex-wrap items-center justify-between gap-3 border-b border-border pb-4">
          <div>
            <div className="flex flex-wrap items-center gap-3">
              <h1 className="text-2xl font-semibold tracking-normal">Market Pilot Simulator</h1>
              <Badge tone={state.running ? "green" : "neutral"}>{state.running ? "RUNNING" : "STOPPED"}</Badge>
              <Badge tone={state.session.activity_guarantee ? "cyan" : "red"}>Decision &lt;= {state.session.decision_interval_seconds}s</Badge>
            </div>
            <div className="mt-1 flex flex-wrap gap-2 text-sm text-zinc-500">
              <span>{state.config.symbol}</span>
              <span>{state.config.time_scale_label}</span>
              <span>{latestEvent?.data_source ?? "synthetic"}</span>
              {state.last_error ? <span className="text-red-300">{state.last_error}</span> : null}
              {error ? <span className="text-red-300">{error}</span> : null}
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button variant="secondary" onClick={() => control("start")}><Play size={16} />Start</Button>
            <Button variant="secondary" onClick={() => control("stop")}><Pause size={16} />Stop</Button>
            <Button variant="secondary" onClick={() => control("reset")}><RotateCcw size={16} />Reset</Button>
            <Button onClick={() => control("backtest")}><TestTube2 size={16} />Backtest</Button>
          </div>
        </header>

        <section className="grid gap-3 md:grid-cols-2 xl:grid-cols-5">
          <MetricTile label="Equity" value={money(state.portfolio.equity)} sub={`Cash ${money(state.portfolio.cash)}`} tone="cyan" />
          <MetricTile label="Latest Price" value={money(state.latest_price)} sub={state.config.symbol} />
          <MetricTile label="Total PnL" value={money(state.portfolio.realized_pnl + state.portfolio.unrealized_pnl)} sub={`Fees ${money(state.portfolio.fees_paid)}`} tone={pnlTone} />
          <MetricTile label="Max Position" value={money(maxPosition)} sub={`${number(state.config.position_size_pct * 100, 1)}% sizing`} />
          <MetricTile label="Decision Cycles" value={String(state.session.cycle)} sub={`${state.session.no_trade_cycles} no-trade cycles`} />
        </section>

        <ConfigPanel draft={draft} onDraft={setDraft} onApply={handleApplyConfig} />

        <section className="grid gap-4 xl:grid-cols-[1.4fr_0.9fr]">
          <div className="space-y-4">
            <EquityCurve data={state.equity_curve} />
            <PositionsTable positions={state.portfolio.positions} />
            <StrategyToggles strategies={state.config.strategy_enabled} onToggle={handleStrategyToggle} />
          </div>
          <div className="space-y-4">
            <TradeFeed trades={state.trades} />
            <DecisionLog events={state.events} />
          </div>
        </section>
      </div>
    </main>
  );
}
