import { money } from "../lib/utils";
import { Card, CardContent, CardHeader, CardTitle } from "./ui/card";

export function EquityCurve({ data }: { data: { equity: number; cycle: number }[] }) {
  const width = 620;
  const height = 180;
  const values = data.length ? data.map((point) => point.equity) : [0];
  const min = Math.min(...values);
  const max = Math.max(...values);
  const spread = Math.max(max - min, 1);
  const points = data
    .map((point, index) => {
      const x = data.length <= 1 ? 0 : (index / (data.length - 1)) * width;
      const y = height - ((point.equity - min) / spread) * height;
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    })
    .join(" ");

  return (
    <Card className="min-h-[260px]">
      <CardHeader className="flex flex-row items-center justify-between">
        <CardTitle>Equity Curve</CardTitle>
        <span className="text-xs text-zinc-500">{data.length ? money(data[data.length - 1].equity) : "$0.00"}</span>
      </CardHeader>
      <CardContent>
        <svg viewBox={`0 0 ${width} ${height}`} className="h-44 w-full overflow-visible">
          <defs>
            <linearGradient id="equityFill" x1="0" x2="0" y1="0" y2="1">
              <stop offset="0%" stopColor="#22d3ee" stopOpacity="0.36" />
              <stop offset="100%" stopColor="#22d3ee" stopOpacity="0" />
            </linearGradient>
          </defs>
          <line x1="0" y1={height - 1} x2={width} y2={height - 1} stroke="#27272a" />
          {points ? <polyline points={`0,${height} ${points} ${width},${height}`} fill="url(#equityFill)" stroke="none" /> : null}
          {points ? <polyline points={points} fill="none" stroke="#22d3ee" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" /> : null}
        </svg>
      </CardContent>
    </Card>
  );
}
