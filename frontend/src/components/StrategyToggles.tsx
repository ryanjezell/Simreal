import { Switch } from "./ui/switch";
import { Card, CardContent, CardHeader, CardTitle } from "./ui/card";

const labels: Record<string, string> = {
  rsi: "RSI",
  macd: "MACD",
  vwap: "VWAP",
  moving_average_crossover: "MA Crossover",
  bollinger_bands: "Bollinger Bands",
  momentum: "Momentum",
  mean_reversion: "Mean Reversion",
  breakout: "Breakout"
};

export function StrategyToggles({ strategies, onToggle }: { strategies: Record<string, boolean>; onToggle: (name: string, enabled: boolean) => void }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Strategies</CardTitle>
      </CardHeader>
      <CardContent className="grid gap-3 sm:grid-cols-2">
        {Object.entries(strategies).map(([name, enabled]) => (
          <div key={name} className="flex items-center justify-between rounded-md border border-border bg-zinc-950 px-3 py-2">
            <span className="text-sm text-zinc-200">{labels[name] ?? name}</span>
            <Switch checked={enabled} onCheckedChange={(checked) => onToggle(name, checked)} label={labels[name] ?? name} />
          </div>
        ))}
      </CardContent>
    </Card>
  );
}
