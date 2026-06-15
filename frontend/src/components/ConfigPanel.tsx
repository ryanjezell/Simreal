import type { EngineConfig } from "../types";
import { Button } from "./ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "./ui/card";
import { Input } from "./ui/input";
import { Switch } from "./ui/switch";

export function ConfigPanel({ draft, onDraft, onApply }: { draft: EngineConfig; onDraft: (draft: EngineConfig) => void; onApply: () => void }) {
  const update = (patch: Partial<EngineConfig>) => onDraft({ ...draft, ...patch });
  return (
    <Card>
      <CardHeader>
        <CardTitle>Configuration</CardTitle>
      </CardHeader>
      <CardContent className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
        <label className="space-y-1 text-xs text-zinc-500">
          Symbol
          <Input value={draft.symbol} onChange={(event) => update({ symbol: event.target.value.toUpperCase() })} />
        </label>
        <label className="space-y-1 text-xs text-zinc-500">
          Starting Capital
          <Input type="number" value={draft.starting_capital} min={1} onChange={(event) => update({ starting_capital: Number(event.target.value) })} />
        </label>
        <label className="space-y-1 text-xs text-zinc-500">
          Position Size %
          <Input type="number" value={draft.position_size_pct * 100} min={1} max={100} onChange={(event) => update({ position_size_pct: Number(event.target.value) / 100 })} />
        </label>
        <label className="space-y-1 text-xs text-zinc-500">
          Session Minutes
          <Input type="number" value={draft.session_duration_minutes} min={1} onChange={(event) => update({ session_duration_minutes: Number(event.target.value) })} />
        </label>
        <label className="space-y-1 text-xs text-zinc-500">
          Base Threshold
          <Input type="number" value={draft.base_threshold} min={0.01} max={1.5} step={0.01} onChange={(event) => update({ base_threshold: Number(event.target.value) })} />
        </label>
        <label className="space-y-1 text-xs text-zinc-500">
          Min Trade Notional
          <Input type="number" value={draft.min_trade_notional} min={0} onChange={(event) => update({ min_trade_notional: Number(event.target.value) })} />
        </label>
        <div className="flex items-center justify-between rounded-md border border-border bg-zinc-950 px-3 py-2 sm:col-span-2 xl:col-span-1">
          <span className="text-sm text-zinc-200">Allow Short Positions</span>
          <Switch checked={draft.allow_short} onCheckedChange={(checked) => update({ allow_short: checked })} label="Allow short positions" />
        </div>
        <div className="flex items-center justify-between rounded-md border border-border bg-zinc-950 px-3 py-2 sm:col-span-2 xl:col-span-1">
          <span className="text-sm text-zinc-200">Use Alpaca When Available</span>
          <Switch checked={draft.alpaca_enabled} onCheckedChange={(checked) => update({ alpaca_enabled: checked })} label="Use Alpaca" />
        </div>
        <div className="flex items-end sm:col-span-2 xl:col-span-1">
          <Button className="w-full" onClick={onApply}>Apply Config</Button>
        </div>
      </CardContent>
    </Card>
  );
}
