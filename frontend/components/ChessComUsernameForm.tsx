"use client";

import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { api, ApiError } from "@/lib/api";

export function ChessComUsernameForm() {
  const qc = useQueryClient();
  const [username, setUsername] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      await api.put("/api/auth/chesscom-username", { chess_com_username: username });
      await qc.invalidateQueries({ queryKey: ["me"] });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to save");
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={submit} style={{ display: "flex", gap: 8 }}>
      <input
        className="input"
        placeholder="chess.com username"
        value={username}
        onChange={(e) => setUsername(e.target.value)}
        required
      />
      <button className="btn" type="submit" disabled={busy}>
        Save
      </button>
      {error && <div className="error-text">{error}</div>}
    </form>
  );
}
