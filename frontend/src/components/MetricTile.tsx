import { Card, CardContent } from "./ui/card";

export function MetricTile({ label, value, sub, tone = "neutral" }: { label: string; value: string; sub?: string; tone?: "neutral" | "green" | "red" | "cyan" }) {
  const color = tone === "green" ? "text-green-300" : tone === "red" ? "text-red-300" : tone === "cyan" ? "text-cyan-200" : "text-zinc-100";
  return (
    <Card>
      <CardContent className="space-y-1 p-3">
        <div className="text-xs uppercase tracking-normal text-zinc-500">{label}</div>
        <div className={`text-xl font-semibold ${color}`}>{value}</div>
        {sub ? <div className="text-xs text-zinc-500">{sub}</div> : null}
      </CardContent>
    </Card>
  );
}
