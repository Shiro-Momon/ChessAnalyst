"use client";

import Link from "next/link";
import { use } from "react";
import { GameReview } from "@/components/GameReview";
import { AccuracyPill } from "@/components/AccuracyPill";
import { useAnalyzeGame, useGame } from "@/lib/hooks";

export default function GamePage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const gameId = Number(id);
  const { data: game, isLoading, error } = useGame(gameId);
  const analyze = useAnalyzeGame();

  if (isLoading) return <p className="dim">Loading…</p>;
  if (error || !game) return <p className="error-text">Game not found.</p>;

  const analyzed = game.analysis_status === "done";

  return (
    <div>
      <div style={{ display: "flex", alignItems: "baseline", gap: 12, marginBottom: 14, flexWrap: "wrap" }}>
        <Link href="/games" className="dim">← My games</Link>
        <h1 style={{ margin: 0, fontSize: 20 }}>
          {game.white_username} ({game.white_rating ?? "?"}) vs {game.black_username} ({game.black_rating ?? "?"})
        </h1>
        <span className="dim">
          {game.time_class} · {game.opening_name ?? game.eco_code ?? ""}
        </span>
        {game.url && <a href={game.url} target="_blank" rel="noreferrer">chess.com ↗</a>}
      </div>

      <div style={{ display: "flex", gap: 16, alignItems: "center", marginBottom: 14, flexWrap: "wrap" }}>
        {analyzed ? (
          <>
            <span>White accuracy: <AccuracyPill value={game.white_accuracy} /></span>
            <span>Black accuracy: <AccuracyPill value={game.black_accuracy} /></span>
            <span className="dim">
              {game.engine_name} · depth {game.engine_depth}
            </span>
          </>
        ) : game.analysis_status === "running" || game.analysis_status === "pending" ? (
          <span className="dim">Analysis {game.analysis_status}… this page refreshes automatically.</span>
        ) : (
          <>
            {game.analysis_status === "failed" && (
              <span className="error-text">Analysis failed: {game.analysis_error}</span>
            )}
            <button className="btn" onClick={() => analyze.mutate(gameId)} disabled={analyze.isPending}>
              Analyze this game
            </button>
          </>
        )}
        <span className="nav-spacer" />
        {analyzed && (
          <span style={{ display: "flex", gap: 8 }}>
            <a className="btn btn-secondary" href={`/api/games/${gameId}/export?format=pgn`}>Export PGN</a>
            <a className="btn btn-secondary" href={`/api/games/${gameId}/export?format=json`}>JSON</a>
            <a className="btn btn-secondary" href={`/api/games/${gameId}/export?format=csv`}>CSV</a>
          </span>
        )}
      </div>

      <GameReview
        moves={game.moves}
        orientation={game.player_color ?? "white"}
        analyzed={analyzed}
      />
    </div>
  );
}
