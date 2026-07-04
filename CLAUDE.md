# ChessAnalyst

A self-hosted, free alternative to chess.com's "Game Review": pulls a user's games from chess.com, runs Stockfish analysis, and presents an interactive review (board, eval graph, move classifications, best-move suggestions) with export.

**Sync is chunked**: `POST /api/sync` processes up to 12 archive months per call and
returns `remaining_months`; the frontend loops until 0. Never make it a single
long request — a full history (200+ months) blows past proxy timeouts.

## Stack

- **Backend**: Python (FastAPI) + `python-chess` + Stockfish (UCI engine), SQLite (WAL mode).
- **Frontend**: Next.js (App Router) + `react-chessboard` + `chess.js` + `@tanstack/react-query` + Recharts.
- **Auth**: email/password, JWT in an httpOnly cookie, issued by the backend. Multi-user — each account connects its own chess.com username. One-off "paste a PGN" analysis works without an account; syncing/persisting a game history requires login.
- **Deploy**: two Docker services (`backend`, `frontend`) behind an existing Traefik instance on the VPS, path-based routing on one hostname (`/api/*` → backend, everything else → frontend) so the auth cookie stays same-origin.

## Layout

```
backend/app/
  main.py            # FastAPI app, lifespan starts the analysis worker thread
  config.py          # env-driven settings (JWT_SECRET, DB_PATH, STOCKFISH_*, COOKIE_SECURE)
  db.py, schemas.py
  auth/              # hashing.py, jwt.py, deps.py (get_current_user / get_optional_user)
  routers/           # auth.py, sync.py, games.py, stats.py, analyze.py (ad-hoc)
  services/          # chesscom_client.py, pgn_parser.py, sync_service.py,
                      #   analysis_service.py, export_service.py, stats_service.py
frontend/
  proxy.ts            # Next 16 proxy (ex-middleware): redirects protected routes to /login
  app/                # login/, register/, analyze/, games/, games/[id]/, dashboard/
  components/         # GameReview.tsx (shared review shell), Board/ReviewBoard.tsx,
                      #   EvalBar.tsx, EvalGraph.tsx, MoveList.tsx, dashboard charts, ...
  lib/                # api.ts (fetch wrapper), hooks.ts (react-query), types.ts, classification.ts
docker-compose.yml        # production, Traefik labels (needs .env)
docker-compose.local.yml  # local test without Traefik, port 3000
```

Backend dev runs in `backend/.venv`. react-chessboard is v5 (options-prop API).
Chart colors were validated with the dataviz skill's palette validator against the
dark surface `#302e2b`; the chart line color is `#3d94dd` (see `lib/classification.ts`).

## Data model (SQLite)

- `users`: email, password_hash, chess_com_username, last_synced_month.
- `games`: one row per game, scoped by `user_id`; chess.com metadata + `analysis_status` (`pending|running|done|failed`) + per-side `accuracy`. `chess_com_uuid` is nullable (ad-hoc analyses aren't persisted at all by default — see below).
- `moves`: one row per ply — SAN/UCI, FEN before/after, clock time, `eval_cp`/`eval_mate`, `best_move_uci`, `win_pct_before/after`, `cp_loss`, `classification`, `is_book`.

Full DDL lives in `backend/app/db.py`.

## Analysis pipeline

- One persistent `chess.engine.SimpleEngine` per worker; a single sequential pass through a game's positions is enough (each position's eval also scores the move that produced it — no redundant double analysis).
- Default budget: `depth=14, time=2.0s cap, Threads=2, Hash=256MB` (tuned for a modest 1–2 vCPU VPS; ~30–90s per game). Configurable via `STOCKFISH_DEPTH`/`STOCKFISH_THREADS`/`STOCKFISH_HASH_MB`, with a per-request `?depth=` override.
- Win% conversion (lichess formula): `win% = 50 + 50*(2/(1+exp(-0.00368208*cp)) - 1)`; forced mate → 100/0 directly.
- `cp_loss = win_pct_before - win_pct_after` (mover's perspective, clamped ≥ 0) drives classification:

  | win% loss | Classification |
  |---|---|
  | <2, matches engine's top move | Best |
  | <2, other move | Excellent |
  | 2–5 | Good |
  | 5–10 | Inaccuracy |
  | 10–20 | Mistake |
  | ≥20 | Blunder |

- Book-move heuristic (v1): `ply <= 20` and win%-loss below the "Good" threshold — not a real polyglot book lookup yet.
- Per-side accuracy: `103.1668*exp(-0.04354*avg_win_pct_loss) - 3.1669`, clamped to [0, 100].
- Time management: `move_time_seconds` derived from consecutive same-side clock readings + increment (parsed from PGN `TimeControl`, e.g. `"600+5"`); "time-trouble" mistakes/blunders are flagged when clock remaining < ~20% of starting time.

## Auth model

- `POST /api/auth/register|login|logout`, `GET /api/auth/me`, `PUT /api/auth/chesscom-username`.
- JWT in an httpOnly, Secure, SameSite=Lax cookie (`user_id`, ~7 day expiry).
- `get_current_user` (401 if missing/invalid) guards `/sync`, `/games*`, `/stats/*`, profile endpoints. `get_optional_user` guards `/analyze/adhoc`, which works logged in or out.
- Ad-hoc analysis (paste a PGN or chess.com game URL) is **not persisted** — it returns analysis in the response only, regardless of login state. Only sync'd games are stored, and always scoped to the owning `user_id`.

## Running locally

```
docker compose up --build
```

Backend on :8000, frontend on :3000. `.env` needs `JWT_SECRET` at minimum; see `.env.example`. Set a `CHESSCOM_USERNAME` per-user via the profile endpoint/UI after registering, not via env (it's per-account, not global).

## Deploying

Two containers behind the existing Traefik instance, same hostname, path-based routing (`PathPrefix('/api')` → backend, higher priority than the frontend's catch-all router) so the auth cookie is same-origin. See `docker-compose.yml` labels. No Traefik basicauth layer needed — the app's own login is the access control.

## Explicitly out of v1 scope

Scheduled/cron sync (sync is a manual button/endpoint), OAuth login, email verification / password reset, precise polyglot-book move detection, multi-container scaling beyond the two services above.
