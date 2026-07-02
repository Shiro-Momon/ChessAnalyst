# ♞ ChessAnalyst

Free, self-hosted alternative to chess.com's Game Review. Sync your chess.com games,
analyze them with Stockfish, and get an interactive review — board, eval bar, eval
graph, move classifications (Best → Blunder), best-move arrows — plus opening
win-rate stats, accuracy/rating trends, time-management insights, and full export
of every analysis (annotated PGN / JSON / CSV).

**Stack**: FastAPI + python-chess + Stockfish + SQLite · Next.js + react-chessboard + Recharts · Docker behind Traefik.

## Features

- **Sync** your chess.com history via the public API (no chess.com credentials needed) — incremental, deduped, chunked so long histories sync reliably.
- **Engine analysis** with Stockfish: per-move eval, best move, win-% based classification (lichess formulas), per-side accuracy.
- **Interactive review**: step through games with keyboard arrows, eval bar + clickable eval graph, color-coded move list, engine best-move arrows.
- **Dashboard**: win rate by opening, accuracy & rating over time, average thinking time by move quality, time-trouble blunder list.
- **Quick analyze**: paste any PGN and get a full review without an account (nothing stored).
- **Multi-user**: email/password accounts (JWT cookie), each with its own chess.com username and private game history.
- **Export**: annotated PGN (`[%eval]` comments + NAGs + best-move variations — loads in lichess), JSON, CSV; per game or everything at once.

## Run locally

```sh
docker compose -f docker-compose.local.yml up --build
# then open http://localhost:3000
```

## Deploy behind Traefik

**From prebuilt images (recommended)** — no source checkout needed on the VPS.
Grab `docker-compose.release.yml` and `.env.example` from the [latest release](https://github.com/Shiro-Momon/ChessAnalyst/releases):

```sh
cp .env.example .env   # set JWT_SECRET, CHESS_HOSTNAME, TRAEFIK_NETWORK, CERT_RESOLVER
docker compose -f docker-compose.release.yml pull
docker compose -f docker-compose.release.yml up -d
```

**From source:**

```sh
cp .env.example .env
docker compose up -d --build
```

Releases are cut by pushing a version tag (`git tag v1.x.y && git push origin v1.x.y`) —
GitHub Actions builds both images, pushes them to GHCR, and publishes the release.

Both containers join your existing external Traefik network; `/api/*` routes to the
FastAPI backend and everything else to the Next.js frontend, on the same hostname —
so the auth cookie is same-origin, no CORS. SQLite lives in the `chessanalyst_data`
volume.

## Development without Docker

```sh
# backend (needs a stockfish binary on PATH or STOCKFISH_PATH set)
cd backend && python -m venv .venv && .venv/Scripts/pip install -r requirements.txt
COOKIE_SECURE=false .venv/Scripts/python -m uvicorn app.main:app --port 8000

# frontend
cd frontend && npm install
BACKEND_URL=http://localhost:8000 npm run dev
```

## Configuration (env vars)

| Var | Default | Purpose |
|---|---|---|
| `JWT_SECRET` | — (required in prod) | signs session tokens |
| `DB_PATH` | `/data/chessanalyst.db` (Docker) | SQLite location |
| `STOCKFISH_DEPTH` | 14 | analysis depth per position |
| `STOCKFISH_THREADS` | 2 | engine threads |
| `STOCKFISH_HASH_MB` | 256 | engine hash table |
| `COOKIE_SECURE` | true | set `false` only for plain-HTTP local dev |

## License

GPLv3 — see [LICENSE](LICENSE).
