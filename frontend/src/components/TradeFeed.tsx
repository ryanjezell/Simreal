import type { Trade } from "../types";
import { money, number } from "../lib/utils";
import { Badge } from "./ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "./ui/card";

export function TradeFeed({ trades }: { trades: Trade[] }) {
  return (
    <Card>
      <CardHeader>
        <CardTitle>Trade Feed</CardTitle>
      </CardHeader>
      <CardContent className="max-h-[360px] overflow-auto p-0 scrollbar-thin">
        <table className="w-full text-left text-sm">
          <thead className="sticky top-0 bg-panel2 text-xs uppercase text-zinc-500">
            <tr>
              <th className="px-4 py-2">Side</th>
              <th className="px-4 py-2">Qty</th>
              <th className="px-4 py-2">Price</th>
              <th className="px-4 py-2">PnL</th>
            </tr>
          </thead>
          <tbody>
            {trades.map((trade) => (
              <tr key={trade.id} className="border-t border-border">
                <td className="px-4 py-3"><Badge tone={trade.side === "BUY" ? "green" : "red"}>{trade.side}</Badge></td>
                <td className="px-4 py-3 text-zinc-300">{number(trade.quantity, 4)}</td>
                <td className="px-4 py-3 text-zinc-300">{money(trade.price)}</td>
                <td className="px-4 py-3 text-zinc-300">{money(trade.realized_pnl)}</td>
              </tr>
            ))}
            {!trades.length ? <tr><td className="px-4 py-5 text-zinc-500" colSpan={4}>Awaiting first attempted trade.</td></tr> : null}
          </tbody>
        </table>
      </CardContent>
    </Card>
  );
}
