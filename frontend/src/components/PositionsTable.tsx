import type { Position } from "../types";
import { money, number } from "../lib/utils";
import { Badge } from "./ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "./ui/card";

export function PositionsTable({ positions }: { positions: Record<string, Position> }) {
  const rows = Object.values(positions);
  return (
    <Card>
      <CardHeader>
        <CardTitle>Active Positions</CardTitle>
      </CardHeader>
      <CardContent className="p-0">
        <table className="w-full text-left text-sm">
          <thead className="bg-panel2 text-xs uppercase text-zinc-500">
            <tr>
              <th className="px-4 py-2">Symbol</th>
              <th className="px-4 py-2">Side</th>
              <th className="px-4 py-2">Qty</th>
              <th className="px-4 py-2">Avg</th>
              <th className="px-4 py-2">Unrealized</th>
            </tr>
          </thead>
          <tbody>
            {rows.map((position) => (
              <tr key={position.symbol} className="border-t border-border">
                <td className="px-4 py-3 font-medium text-zinc-100">{position.symbol}</td>
                <td className="px-4 py-3"><Badge tone={position.quantity >= 0 ? "green" : "red"}>{position.quantity >= 0 ? "LONG" : "SHORT"}</Badge></td>
                <td className="px-4 py-3 text-zinc-300">{number(position.quantity, 4)}</td>
                <td className="px-4 py-3 text-zinc-300">{money(position.avg_price)}</td>
                <td className="px-4 py-3 text-zinc-300">{money(position.unrealized_pnl)}</td>
              </tr>
            ))}
            {!rows.length ? <tr><td className="px-4 py-5 text-zinc-500" colSpan={5}>No open positions.</td></tr> : null}
          </tbody>
        </table>
      </CardContent>
    </Card>
  );
}
