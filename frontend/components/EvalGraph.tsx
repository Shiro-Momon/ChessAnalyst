"use client";

import {
  ComposedChart,
  Area,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { CLASSIFICATION_HEX, evalLabel } from "@/lib/classification";
import type { Move } from "@/lib/types";

interface Props {
  moves: Move[];
  currentPly: number;
  onSelectPly: (ply: number) => void;
}

interface Point {
  ply: number;
  whiteWin: number;
  san: string;
  moveLabel: string;
  classification: string | null;
  evalText: string;
}

// severity-scaled dot radius doubles as the CVD secondary encoding
const DOT_RADIUS: Record<string, number> = { Inaccuracy: 3.5, Mistake: 4.5, Blunder: 5.5 };

function buildPoints(moves: Move[]): Point[] {
  const points: Point[] = [
    { ply: 0, whiteWin: 50, san: "start", moveLabel: "Start", classification: null, evalText: "0.0" },
  ];
  for (const m of moves) {
    const whiteWin =
      m.win_pct_after === null ? 50 : m.side === "white" ? m.win_pct_after : 100 - m.win_pct_after;
    points.push({
      ply: m.ply,
      whiteWin,
      san: m.san,
      moveLabel: `${m.move_number}.${m.side === "black" ? ".." : ""} ${m.san}`,
      classification: m.classification,
      evalText: evalLabel(m.eval_cp, m.eval_mate),
    });
  }
  return points;
}

export function EvalGraph({ moves, currentPly, onSelectPly }: Props) {
  const data = buildPoints(moves);
  const hasEvals = moves.some((m) => m.win_pct_after !== null);
  if (!hasEvals) return null;

  return (
    <div style={{ width: "100%", height: 130 }}>
      <ResponsiveContainer>
        <ComposedChart
          data={data}
          margin={{ top: 6, right: 4, bottom: 0, left: 4 }}
          onClick={(state) => {
            const ply = Number(state?.activeLabel);
            if (!Number.isNaN(ply)) onSelectPly(ply);
          }}
        >
          <XAxis dataKey="ply" hide type="number" domain={[0, "dataMax"]} />
          <YAxis hide domain={[0, 100]} />
          <ReferenceLine y={50} stroke="var(--border)" strokeWidth={1} />
          <ReferenceLine x={currentPly} stroke="#3d94dd" strokeWidth={1.5} />
          <Tooltip
            cursor={{ stroke: "var(--text-dim)", strokeWidth: 1 }}
            content={({ active, payload }) => {
              if (!active || !payload?.length) return null;
              const p = payload[0].payload as Point;
              return (
                <div
                  style={{
                    background: "var(--bg-elevated)",
                    border: "1px solid var(--border)",
                    borderRadius: 6,
                    padding: "6px 10px",
                    fontSize: 13,
                  }}
                >
                  <strong>{p.moveLabel}</strong>{" "}
                  {p.classification && (
                    <span style={{ color: CLASSIFICATION_HEX[p.classification] ?? "var(--text-dim)" }}>
                      {p.classification}
                    </span>
                  )}
                  <div className="dim">eval {p.evalText}</div>
                </div>
              );
            }}
          />
          <Area
            type="monotone"
            dataKey="whiteWin"
            stroke="#e8e6e3"
            strokeWidth={2}
            fill="#e8e6e3"
            fillOpacity={0.18}
            isAnimationActive={false}
            dot={(props: { cx?: number; cy?: number; payload?: Point; index?: number }) => {
              const cls = props.payload?.classification;
              const r = cls ? DOT_RADIUS[cls] : undefined;
              if (!r || props.cx == null || props.cy == null) return <g key={props.index} />;
              return (
                <circle
                  key={props.index}
                  cx={props.cx}
                  cy={props.cy}
                  r={r}
                  fill={CLASSIFICATION_HEX[cls!]}
                  stroke="var(--bg-panel)"
                  strokeWidth={2}
                />
              );
            }}
            activeDot={{ r: 4, fill: "#3d94dd", stroke: "var(--bg-panel)", strokeWidth: 2 }}
          />
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}
