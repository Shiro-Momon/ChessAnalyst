"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { api, ApiError } from "@/lib/api";

export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const router = useRouter();
  const params = useSearchParams();
  const qc = useQueryClient();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [chessComUsername, setChessComUsername] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      if (mode === "register") {
        await api.post("/api/auth/register", {
          email,
          password,
          chess_com_username: chessComUsername || null,
        });
      } else {
        await api.post("/api/auth/login", { email, password });
      }
      await qc.invalidateQueries({ queryKey: ["me"] });
      router.push(params.get("next") ?? "/games");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Something went wrong");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="auth-card panel">
      <h1>{mode === "login" ? "Log in" : "Create your account"}</h1>
      <form onSubmit={submit}>
        <input
          className="input"
          type="email"
          placeholder="Email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          required
        />
        <input
          className="input"
          type="password"
          placeholder={mode === "register" ? "Password (min 8 characters)" : "Password"}
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          minLength={mode === "register" ? 8 : undefined}
          required
        />
        {mode === "register" && (
          <input
            className="input"
            type="text"
            placeholder="chess.com username (optional, set later in My games)"
            value={chessComUsername}
            onChange={(e) => setChessComUsername(e.target.value)}
          />
        )}
        {error && <div className="error-text">{error}</div>}
        <button className="btn" type="submit" disabled={busy}>
          {busy ? "..." : mode === "login" ? "Log in" : "Register"}
        </button>
      </form>
      <p className="dim" style={{ marginBottom: 0 }}>
        {mode === "login" ? (
          <>No account? <a href="/register">Register</a></>
        ) : (
          <>Already have an account? <a href="/login">Log in</a></>
        )}
      </p>
    </div>
  );
}
