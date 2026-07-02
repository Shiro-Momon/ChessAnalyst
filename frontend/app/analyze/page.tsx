"use client";

import { useState } from "react";
import { GameReview } from "@/components/GameReview";
import { AccuracyPill } from "@/components/AccuracyPill";
import { ApiError } from "@/lib/api";
import { useAdhocAnalyze } from "@/lib/hooks";

export default function AnalyzePage() {
  const [pgn, setPgn] = useState("");
  const analyze = useAdhocAnalyze();

  return (
    <div>
      <h1 style={{ fontSize: 24 }}>Quick analyze</h1>
      <p className="dim">
        Paste a PGN (on chess.com: Share → PGN on any game) and get a full engine
        review. No account needed — nothing is stored.
      </p>

      {!analyze.data && (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            analyze.mutate({ pgn });
          }}
          className="panel"
          style={{ display: "flex", flexDirection: "column", gap: 10 }}
        >
          <textarea
            className="input"
            rows={10}
            placeholder={'[Event "..."]\n\n1. e4 e5 2. Nf3 ...'}
            value={pgn}
            onChange={(e) => setPgn(e.target.value)}
            required
            style={{ fontFamily: "monospace", fontSize: 13 }}
          />
          {analyze.isError && (
            <div className="error-text">
              {analyze.error instanceof ApiError ? analyze.error.message : "Analysis failed"}
            </div>
          )}
          <div>
            <button className="btn" type="submit" disabled={analyze.isPending}>
              {analyze.isPending ? "Analyzing… (can take a minute)" : "Analyze"}
            </button>
          </div>
        </form>
      )}

      {analyze.data && (
        <div>
          <div style={{ display: "flex", gap: 16, alignItems: "center", marginBottom: 14, flexWrap: "wrap" }}>
            <strong>
              {analyze.data.white_username ?? "White"} vs {analyze.data.black_username ?? "Black"}
            </strong>
            {analyze.data.opening_name && <span className="dim">{analyze.data.opening_name}</span>}
            <span>White: <AccuracyPill value={analyze.data.white_accuracy} /></span>
            <span>Black: <AccuracyPill value={analyze.data.black_accuracy} /></span>
            <span className="nav-spacer" />
            <button className="btn btn-secondary" onClick={() => { analyze.reset(); setPgn(""); }}>
              Analyze another
            </button>
          </div>
          <GameReview moves={analyze.data.moves} analyzed />
        </div>
      )}
    </div>
  );
}
