import type { ReactNode } from "react";
import { cn } from "../../lib/utils";

export function Badge({ tone = "neutral", children }: { tone?: "neutral" | "green" | "amber" | "red" | "cyan"; children: ReactNode }) {
  const tones = {
    neutral: "border-zinc-700 bg-zinc-800 text-zinc-200",
    green: "border-green-500/30 bg-green-500/10 text-green-300",
    amber: "border-amber-500/30 bg-amber-500/10 text-amber-300",
    red: "border-red-500/30 bg-red-500/10 text-red-300",
    cyan: "border-cyan-500/30 bg-cyan-500/10 text-cyan-200"
  };
  return <span className={cn("inline-flex items-center rounded-md border px-2 py-0.5 text-xs font-medium", tones[tone])}>{children}</span>;
}
