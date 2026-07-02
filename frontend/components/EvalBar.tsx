"use client";

import { evalLabel } from "@/lib/classification";
import type { Move } from "@/lib/types";

interface Props {
  moves: Move[];
  currentPly: number;
  orientation: "white" | "black";
}

export function EvalBar({ moves, currentPly, orientation }: Props) {
  let whiteWinPct = 50;
  let label = "0.0";
  if (currentPly > 0) {
    const m = moves[currentPly - 1];
    if (m.win_pct_after !== null) {
      whiteWinPct = m.side === "white" ? m.win_pct_after : 100 - m.win_pct_after;
    }
    label = evalLabel(m.eval_cp, m.eval_mate);
  }

  const whiteFraction = Math.max(0.03, Math.min(0.97, whiteWinPct / 100));
  const whiteOnBottom = orientation === "white";

  return (
    <div
      title={`White win chance ${whiteWinPct.toFixed(0)}% · eval ${label}`}
      style={{
        width: 28,
        borderRadius: 4,
        overflow: "hidden",
        display: "flex",
        flexDirection: whiteOnBottom ? "column" : "column-reverse",
        border: "1px solid var(--border)",
        position: "relative",
        minHeight: 200,
      }}
    >
      <div style={{ flex: 1 - whiteFraction, background: "#403d39", transition: "flex 0.2s" }} />
      <div style={{ flex: whiteFraction, background: "#e8e6e3", transition: "flex 0.2s" }} />
      <span
        style={{
          position: "absolute",
          left: 0,
          right: 0,
          textAlign: "center",
          fontSize: 10,
          fontWeight: 700,
          color: whiteWinPct >= 50 ? "#262421" : "#e8e6e3",
          ...(whiteOnBottom === whiteWinPct >= 50 ? { bottom: 4 } : { top: 4 }),
        }}
      >
        {label}
      </span>
    </div>
  );
}
