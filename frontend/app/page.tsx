"use client";

import Link from "next/link";
import { useMe } from "@/lib/hooks";

export default function Home() {
  const { data: me, isLoading } = useMe();

  return (
    <div style={{ maxWidth: 640, margin: "60px auto", textAlign: "center" }}>
      <h1 style={{ fontSize: 32 }}>♞ ChessAnalyst</h1>
      <p className="dim" style={{ fontSize: 17 }}>
        Free, self-hosted game review: sync your chess.com games, analyze them with
        Stockfish, and find out where you actually lose your games.
      </p>
      <div style={{ display: "flex", gap: 12, justifyContent: "center", marginTop: 28 }}>
        {!isLoading && me ? (
          <>
            <Link href="/games" className="btn">My games</Link>
            <Link href="/dashboard" className="btn btn-secondary">Dashboard</Link>
          </>
        ) : (
          <>
            <Link href="/register" className="btn">Create an account</Link>
            <Link href="/analyze" className="btn btn-secondary">Analyze a game without one</Link>
          </>
        )}
      </div>
    </div>
  );
}
