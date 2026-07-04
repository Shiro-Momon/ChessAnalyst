"use client";

import { AccuracyPill } from "./AccuracyPill";
import type { OpeningStat } from "@/lib/types";

export function OpeningStatsTable({ stats, loading }: { stats: OpeningStat[]; loading: boolean }) {
  return (
    <div className="panel" style={{ padding: 0 }}>
      <h3 style={{ fontSize: 15, padding: "14px 16px 0" }}>Openings</h3>
      <div style={{ overflowX: "auto" }}>
        <table className="data">
          <thead>
            <tr>
              <th>Opening</th>
              <th>ECO</th>
              <th>Games</th>
              <th>W / D / L</th>
              <th>Win rate</th>
              <th>Avg accuracy</th>
            </tr>
          </thead>
          <tbody>
            {loading && <tr><td colSpan={6} className="dim">Loading…</td></tr>}
            {!loading && stats.length === 0 && (
              <tr><td colSpan={6} className="dim">No games synced yet.</td></tr>
            )}
            {stats.map((s) => (
              <tr key={s.opening}>
                <td>{s.opening}</td>
                <td className="dim">{s.eco_code ?? "—"}</td>
                <td>{s.games}</td>
                <td>
                  <span className="result-win">{s.wins}</span> /{" "}
                  <span className="result-draw">{s.draws}</span> /{" "}
                  <span className="result-loss">{s.losses}</span>
                </td>
                <td style={{ minWidth: 140 }}>
                  <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                    <div
                      style={{
                        flex: 1,
                        height: 8,
                        borderRadius: 4,
                        background: "var(--bg-elevated)",
                        overflow: "hidden",
                      }}
                    >
                      <div
                        style={{
                          width: `${s.win_rate}%`,
                          height: "100%",
                          borderRadius: 4,
                          background: "#3d94dd",
                        }}
                      />
                    </div>
                    <span style={{ minWidth: 44, textAlign: "right" }}>{s.win_rate}%</span>
                  </div>
                </td>
                <td><AccuracyPill value={s.avg_accuracy} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
