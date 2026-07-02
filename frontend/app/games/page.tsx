"use client";

import Link from "next/link";
import { useState } from "react";
import { ApiError } from "@/lib/api";
import {
  useAnalyzeAll,
  useGames,
  useMe,
  useSync,
} from "@/lib/hooks";
import { ChessComUsernameForm } from "@/components/ChessComUsernameForm";
import { AccuracyPill } from "@/components/AccuracyPill";

const PAGE_SIZE = 50;

function fmtDate(epoch: number | null): string {
  if (!epoch) return "—";
  return new Date(epoch * 1000).toLocaleDateString(undefined, {
    year: "2-digit",
    month: "short",
    day: "numeric",
  });
}

export default function GamesPage() {
  const { data: me } = useMe();
  const [timeClass, setTimeClass] = useState("");
  const [result, setResult] = useState("");
  const [page, setPage] = useState(0);
  const { data, isLoading } = useGames({
    time_class: timeClass,
    result,
    limit: PAGE_SIZE,
    offset: page * PAGE_SIZE,
  });
  const sync = useSync();
  const analyzeAll = useAnalyzeAll();

  const totalPages = data ? Math.max(1, Math.ceil(data.total / PAGE_SIZE)) : 1;

  if (me && !me.chess_com_username) {
    return (
      <div className="auth-card panel">
        <h1>Connect chess.com</h1>
        <p className="dim">
          Set the chess.com username whose games you want to pull and analyze.
        </p>
        <ChessComUsernameForm />
      </div>
    );
  }

  return (
    <div>
      <div style={{ display: "flex", alignItems: "center", gap: 12, marginBottom: 16, flexWrap: "wrap" }}>
        <h1 style={{ margin: 0, fontSize: 24 }}>My games</h1>
        {me?.chess_com_username && (
          <span className="dim">chess.com: {me.chess_com_username}</span>
        )}
        <span className="nav-spacer" />
        <button className="btn" onClick={() => sync.mutate()} disabled={sync.isPending}>
          {sync.isPending ? "Syncing…" : "Sync from chess.com"}
        </button>
        <button
          className="btn btn-secondary"
          onClick={() => analyzeAll.mutate()}
          disabled={analyzeAll.isPending}
        >
          Analyze all
        </button>
      </div>

      {sync.isSuccess && (
        <p className="dim">
          Synced: {sync.data.new_games} new game{sync.data.new_games === 1 ? "" : "s"} ({sync.data.months_checked} month{sync.data.months_checked === 1 ? "" : "s"} checked)
        </p>
      )}
      {sync.isError && (
        <p className="error-text">
          {sync.error instanceof ApiError ? sync.error.message : "Sync failed"}
        </p>
      )}
      {analyzeAll.isSuccess && (
        <p className="dim">Queued {analyzeAll.data.enqueued} games for analysis.</p>
      )}

      <div style={{ display: "flex", gap: 8, marginBottom: 12 }}>
        <select
          className="input"
          style={{ width: 140 }}
          value={timeClass}
          onChange={(e) => { setTimeClass(e.target.value); setPage(0); }}
        >
          <option value="">All speeds</option>
          <option value="bullet">Bullet</option>
          <option value="blitz">Blitz</option>
          <option value="rapid">Rapid</option>
          <option value="daily">Daily</option>
        </select>
        <select
          className="input"
          style={{ width: 140 }}
          value={result}
          onChange={(e) => { setResult(e.target.value); setPage(0); }}
        >
          <option value="">All results</option>
          <option value="win">Wins</option>
          <option value="loss">Losses</option>
          <option value="draw">Draws</option>
        </select>
      </div>

      <div className="panel" style={{ padding: 0, overflowX: "auto" }}>
        <table className="data">
          <thead>
            <tr>
              <th>Date</th>
              <th>Players</th>
              <th>Result</th>
              <th>Speed</th>
              <th>Opening</th>
              <th>Accuracy</th>
              <th>Analysis</th>
            </tr>
          </thead>
          <tbody>
            {isLoading && (
              <tr><td colSpan={7} className="dim">Loading…</td></tr>
            )}
            {data?.games.length === 0 && (
              <tr><td colSpan={7} className="dim">No games yet — hit “Sync from chess.com”.</td></tr>
            )}
            {data?.games.map((g) => {
              const myAccuracy = g.player_color === "white" ? g.white_accuracy : g.black_accuracy;
              return (
                <tr key={g.id}>
                  <td className="dim">{fmtDate(g.end_time)}</td>
                  <td>
                    <Link href={`/games/${g.id}`}>
                      {g.white_username} ({g.white_rating ?? "?"}) vs {g.black_username} ({g.black_rating ?? "?"})
                    </Link>
                  </td>
                  <td className={`result-${g.player_result}`}>{g.player_result}</td>
                  <td className="dim">{g.time_class}</td>
                  <td>{g.opening_name ?? g.eco_code ?? "—"}</td>
                  <td><AccuracyPill value={myAccuracy} /></td>
                  <td className="dim">{g.analysis_status === "done" ? "✓" : g.analysis_status}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {data && data.total > PAGE_SIZE && (
        <div style={{ display: "flex", gap: 8, marginTop: 12, alignItems: "center" }}>
          <button className="btn btn-secondary" disabled={page === 0} onClick={() => setPage(page - 1)}>
            ← Prev
          </button>
          <span className="dim">Page {page + 1} / {totalPages} · {data.total} games</span>
          <button
            className="btn btn-secondary"
            disabled={page + 1 >= totalPages}
            onClick={() => setPage(page + 1)}
          >
            Next →
          </button>
        </div>
      )}
    </div>
  );
}
