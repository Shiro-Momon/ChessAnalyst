"use client";

import { useState } from "react";
import { AccuracyTrendChart } from "@/components/AccuracyTrendChart";
import { OpeningStatsTable } from "@/components/OpeningStatsTable";
import { TimeManagementPanel } from "@/components/TimeManagementPanel";
import { useAccuracyTrend, useOpeningStats, useTimeManagement } from "@/lib/hooks";

export default function DashboardPage() {
  const [timeClass, setTimeClass] = useState("");
  const openings = useOpeningStats(timeClass || undefined);
  const trend = useAccuracyTrend(timeClass || undefined);
  const timeMgmt = useTimeManagement(timeClass || undefined);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
        <h1 style={{ margin: 0, fontSize: 24 }}>Dashboard</h1>
        <span className="nav-spacer" />
        <select
          className="input"
          style={{ width: 140 }}
          value={timeClass}
          onChange={(e) => setTimeClass(e.target.value)}
        >
          <option value="">All speeds</option>
          <option value="bullet">Bullet</option>
          <option value="blitz">Blitz</option>
          <option value="rapid">Rapid</option>
          <option value="daily">Daily</option>
        </select>
        <a className="btn btn-secondary" href="/api/export/all?format=json">Export all (JSON)</a>
        <a className="btn btn-secondary" href="/api/export/all?format=csv">CSV</a>
      </div>

      <AccuracyTrendChart points={trend.data ?? []} loading={trend.isLoading} />
      <TimeManagementPanel data={timeMgmt.data} loading={timeMgmt.isLoading} />
      <OpeningStatsTable stats={openings.data ?? []} loading={openings.isLoading} />
    </div>
  );
}
