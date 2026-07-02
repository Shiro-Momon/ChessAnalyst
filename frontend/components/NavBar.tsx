"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { api } from "@/lib/api";
import { useMe } from "@/lib/hooks";

export function NavBar() {
  const { data: me } = useMe();
  const router = useRouter();
  const qc = useQueryClient();

  async function logout() {
    await api.post("/api/auth/logout");
    qc.clear();
    router.push("/login");
  }

  return (
    <nav className="nav">
      <Link href="/" className="nav-brand">
        ♞ ChessAnalyst
      </Link>
      <Link href="/analyze">Quick analyze</Link>
      {me && (
        <>
          <Link href="/games">My games</Link>
          <Link href="/dashboard">Dashboard</Link>
        </>
      )}
      <span className="nav-spacer" />
      {me ? (
        <>
          <span className="dim">{me.email}</span>
          <button className="btn btn-secondary" onClick={logout}>
            Log out
          </button>
        </>
      ) : (
        <>
          <Link href="/login">Log in</Link>
          <Link href="/register">Register</Link>
        </>
      )}
    </nav>
  );
}
