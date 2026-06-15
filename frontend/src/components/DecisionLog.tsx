import type { DecisionEvent } from "../types";
import { number } from "../lib/utils";
import { Badge } from "./ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "./ui/card";

function tone(event: DecisionEvent): "green" | "red" | "amber" | "cyan" | "neutral" {
  if (event.decision_type === "trade") return event.action === "BUY" ? "green" : "red";
  if (event.decision_type === "rejected") return "amber";
  if (event.fallback_signal_used) return "cyan";
  return "neutral";
}

export function DecisionLog({ events }: { events: DecisionEvent[] }) {
  return (
    <Card className="min-h-[520px]">
      <CardHeader>
        <CardTitle>Decision Log</CardTitle>
      </CardHeader>
      <CardContent className="max-h-[620px] space-y-3 overflow-auto scrollbar-thin">
        {events.map((event) => (
          <details key={event.id} className="rounded-md border border-border bg-zinc-950 p-3" open={event.cycle === events[0]?.cycle}>
            <summary className="cursor-pointer list-none">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge tone={tone(event)}>{event.action}</Badge>
                  <span className="text-sm font-medium text-zinc-100">Cycle {event.cycle}</span>
                  <span className="text-xs text-zinc-500">{event.data_source}</span>
                </div>
                <div className="text-xs text-zinc-400">Signal {number(event.aggregate_signal, 3)} / Threshold {number(event.threshold, 3)}</div>
              </div>
              <p className="mt-2 text-sm text-zinc-300">{event.reason}</p>
            </summary>
            <div className="mt-3 grid gap-3 text-xs text-zinc-400 xl:grid-cols-2">
              <div className="rounded-md bg-panel2 p-3">
                <div className="mb-1 font-semibold text-zinc-200">Threshold Comparison</div>
                <div>{event.threshold_comparison}</div>
                {event.rejection_reason ? <div className="mt-2 text-amber-300">{event.rejection_reason}</div> : null}
              </div>
              <div className="rounded-md bg-panel2 p-3">
                <div className="mb-1 font-semibold text-zinc-200">Market Snapshot</div>
                <pre className="whitespace-pre-wrap break-words">{JSON.stringify(event.market_snapshot, null, 2)}</pre>
              </div>
              <div className="rounded-md bg-panel2 p-3 xl:col-span-2">
                <div className="mb-2 font-semibold text-zinc-200">Strategy Signals</div>
                <div className="grid gap-2 md:grid-cols-2">
                  {event.strategy_signals.map((signal) => (
                    <div key={`${event.id}-${signal.name}`} className="rounded-md border border-border p-2">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-medium text-zinc-200">{signal.name}</span>
                        <span>{number(signal.value, 3)}</span>
                      </div>
                      <div className="mt-1 text-zinc-500">{signal.comparison}</div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </details>
        ))}
        {!events.length ? <div className="text-sm text-zinc-500">Waiting for the first decision cycle.</div> : null}
      </CardContent>
    </Card>
  );
}
