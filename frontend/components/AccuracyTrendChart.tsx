"use client";

import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { CHART_LINE } from "@/lib/classification";
import type { TrendPoint } from "@/lib/types";

function fmtDate(epoch: number): string {
  return new Date(epoch * 1000).toLocaleDateString(undefined, { month: "short", day: "numeric" });
}

// one measure per chart (no dual axes): accuracy and rating are separate panels
function TrendPanel({
  title,
  data,
  dataKey,
  domain,
  unit,
}: {
  title: string;
  data: TrendPoint[];
  dataKey: "accuracy" | "rating";
  domain: [number | string, number | string];
  unit: string;
}) {
  const points = data.filter((p) => p[dataKey] != null);
  return (
    <div className="panel">
      <h3 style={{ marginTop: 0, fontSize: 15 }}>{title}</h3>
      {points.length < 2 ? (
        <p className="dim" style={{ marginBottom: 0 }}>
          Not enough analyzed games yet.
        </p>
      ) : (
        <div style={{ width: "100%", height: 180 }}>
          <ResponsiveContainer>
            <LineChart data={points} margin={{ top: 4, right: 8, bottom: 0, left: -18 }}>
              <CartesianGrid stroke="var(--border)" strokeDasharray="0" vertical={false} />
              <XAxis
                dataKey="end_time"
                tickFormatter={fmtDate}
                stroke="var(--text-dim)"
                fontSize={12}
                tickLine={false}
              />
              <YAxis domain={domain} stroke="var(--text-dim)" fontSize={12} tickLine={false} axisLine={false} />
              <Tooltip
                content={({ active, payload }) => {
                  if (!active || !payload?.length) return null;
                  const p = payload[0].payload as TrendPoint;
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
                      <strong>{p[dataKey]}{unit}</strong>{" "}
                      <span className={`result-${p.player_result}`}>{p.player_result}</span>
                      <div className="dim">
                        {fmtDate(p.end_time)} · {p.time_class}
                      </div>
                    </div>
                  );
                }}
              />
              <Line
                type="monotone"
                dataKey={dataKey}
                stroke={CHART_LINE}
                strokeWidth={2}
                dot={false}
                activeDot={{ r: 4, stroke: "var(--bg-panel)", strokeWidth: 2 }}
                isAnimationActive={false}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}
    </div>
  );
}

export function AccuracyTrendChart({ points, loading }: { points: TrendPoint[]; loading: boolean }) {
  if (loading) return <div className="panel dim">Loading trends…</div>;
  return (
    <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 20 }}>
      <TrendPanel title="Accuracy over time" data={points} dataKey="accuracy" domain={[0, 100]} unit="%" />
      <TrendPanel title="Rating over time" data={points} dataKey="rating" domain={["auto", "auto"]} unit="" />
    </div>
  );
}
