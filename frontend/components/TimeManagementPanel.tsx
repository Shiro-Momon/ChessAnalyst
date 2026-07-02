"use client";

import Link from "next/link";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { CHART_LINE, CLASSIFICATION_META } from "@/lib/classification";
import type { TimeManagement } from "@/lib/types";

const CLASS_ORDER = ["Book", "Best", "Excellent", "Good", "Inaccuracy", "Mistake", "Blunder"];

export function TimeManagementPanel({
  data,
  loading,
}: {
  data: TimeManagement | undefined;
  loading: boolean;
}) {
  if (loading) return <div className="panel dim">Loading time management…</div>;
  if (!data) return null;

  const chartData = CLASS_ORDER.map((cls) => {
    const row = data.by_classification.find((r) => r.classification === cls);
    return row
      ? { classification: cls, avg_move_time: row.avg_move_time ?? 0, moves: row.moves }
      : null;
  }).filter((r) => r !== null);

  return (
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20 }}>
      <div className="panel">
        <h3 style={{ marginTop: 0, fontSize: 15 }}>Avg thinking time by move quality</h3>
        {chartData.length === 0 ? (
          <p className="dim" style={{ marginBottom: 0 }}>No analyzed games with clock data yet.</p>
        ) : (
          <div style={{ width: "100%", height: 200 }}>
            <ResponsiveContainer>
              <BarChart data={chartData} margin={{ top: 4, right: 8, bottom: 0, left: -18 }}>
                <CartesianGrid stroke="var(--border)" vertical={false} />
                <XAxis
                  dataKey="classification"
                  stroke="var(--text-dim)"
                  fontSize={11}
                  tickLine={false}
                />
                <YAxis stroke="var(--text-dim)" fontSize={12} tickLine={false} axisLine={false} unit="s" />
                <Tooltip
                  cursor={{ fill: "var(--bg-elevated)" }}
                  content={({ active, payload }) => {
                    if (!active || !payload?.length) return null;
                    const p = payload[0].payload as { classification: string; avg_move_time: number; moves: number };
                    return (
                      <div style={{ background: "var(--bg-elevated)", border: "1px solid var(--border)", borderRadius: 6, padding: "6px 10px", fontSize: 13 }}>
                        <strong style={{ color: CLASSIFICATION_META[p.classification]?.color }}>
                          {p.classification}
                        </strong>
                        <div className="dim">{p.avg_move_time}s avg · {p.moves} moves</div>
                      </div>
                    );
                  }}
                />
                <Bar dataKey="avg_move_time" fill={CHART_LINE} radius={[4, 4, 0, 0]} maxBarSize={36} isAnimationActive={false} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </div>

      <div className="panel" style={{ maxHeight: 260, overflowY: "auto" }}>
        <h3 style={{ marginTop: 0, fontSize: 15 }}>
          Time-trouble mistakes <span className="dim" title="Mistakes/blunders played with under 20% of your starting clock">(low clock)</span>
        </h3>
        {data.time_trouble_moves.length === 0 ? (
          <p className="dim" style={{ marginBottom: 0 }}>None found — nice clock discipline.</p>
        ) : (
          <table className="data">
            <tbody>
              {data.time_trouble_moves.slice(0, 20).map((m, i) => (
                <tr key={i}>
                  <td>
                    <Link href={`/games/${m.game_id}`}>
                      {m.move_number}. {m.san}
                    </Link>
                  </td>
                  <td style={{ color: CLASSIFICATION_META[m.classification]?.color, fontWeight: 600 }}>
                    {m.classification}
                  </td>
                  <td className="dim">{Math.round(m.clock_seconds)}s left</td>
                  <td className="dim">{m.opening_name ?? ""}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
