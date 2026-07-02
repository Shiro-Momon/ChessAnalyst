import sqlite3
import time
from datetime import datetime, timezone

from . import chesscom_client
from .pgn_parser import normalize_result, parse_pgn


def _month_key(archive_url: str) -> str:
    """'.../games/2024/01' -> '2024-01'"""
    parts = archive_url.rstrip("/").split("/")
    return f"{parts[-2]}-{parts[-1]}"


def _months_to_fetch(archive_urls: list[str], last_synced_month: str | None) -> list[str]:
    """All archive months not yet fully synced. Re-checks the last synced month and
    one before it, since recent months may gain games after a sync."""
    if not last_synced_month:
        return archive_urls
    keys = [(url, _month_key(url)) for url in archive_urls]
    keys.sort(key=lambda x: x[1])
    synced_keys = [k for _, k in keys if k <= last_synced_month]
    recheck_from = synced_keys[-2] if len(synced_keys) >= 2 else (synced_keys[0] if synced_keys else "")
    return [url for url, k in keys if k >= recheck_from]


def sync_user_games(db: sqlite3.Connection, user: sqlite3.Row, max_months: int = 12) -> dict:
    """Sync up to `max_months` archive months (oldest unsynced first) and report how
    many remain. Long histories are synced across several calls — the client loops
    until remaining_months is 0 — so no single request runs for minutes."""
    username = user["chess_com_username"]
    if not username:
        raise ValueError("No chess.com username configured for this account")

    archives = chesscom_client.fetch_archives(username)
    to_fetch = _months_to_fetch(archives, user["last_synced_month"])
    chunk, remaining = to_fetch[:max_months], to_fetch[max_months:]

    new_games = 0
    latest_month = user["last_synced_month"]
    now = int(time.time())
    current_month = datetime.now(timezone.utc).strftime("%Y-%m")

    for archive_url in chunk:
        month = _month_key(archive_url)
        for g in chesscom_client.fetch_month(archive_url):
            if g.get("rules", "chess") != "chess" or not g.get("pgn"):
                continue  # skip variants (chess960 etc.) — engine analysis assumes standard chess
            inserted = _insert_game(db, user, g, now)
            new_games += inserted
        if latest_month is None or month > latest_month:
            # never mark a future/current month as "done" beyond what exists
            latest_month = min(month, current_month)
        db.execute(
            "UPDATE users SET last_synced_month = ? WHERE id = ?",
            (latest_month, user["id"]),
        )
        db.commit()  # keep progress if a later month fails

    return {
        "new_games": new_games,
        "months_checked": len(chunk),
        "remaining_months": len(remaining),
    }


def _insert_game(db: sqlite3.Connection, user: sqlite3.Row, g: dict, synced_at: int) -> int:
    uuid = g.get("uuid")
    existing = db.execute(
        "SELECT 1 FROM games WHERE user_id = ? AND chess_com_uuid = ?",
        (user["id"], uuid),
    ).fetchone()
    if existing:
        return 0

    white = g.get("white", {})
    black = g.get("black", {})
    username_lower = user["chess_com_username"].lower()
    player_color = "white" if white.get("username", "").lower() == username_lower else "black"
    player_result = normalize_result(white.get("result"), black.get("result"), player_color)

    try:
        parsed = parse_pgn(g["pgn"], g.get("time_control"))
    except ValueError:
        return 0

    cur = db.execute(
        """INSERT INTO games (
            user_id, chess_com_uuid, url, pgn, time_class, time_control, rated, rules,
            end_time, white_username, black_username, white_rating, black_rating,
            white_result, black_result, player_color, player_result,
            eco_code, eco_url, opening_name, final_fen, synced_at
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            user["id"], uuid, g.get("url"), g["pgn"], g.get("time_class"),
            g.get("time_control"), int(bool(g.get("rated"))), g.get("rules", "chess"),
            g.get("end_time"), white.get("username"), black.get("username"),
            white.get("rating"), black.get("rating"),
            white.get("result"), black.get("result"), player_color, player_result,
            parsed.eco_code, parsed.eco_url, parsed.opening_name, parsed.final_fen, synced_at,
        ),
    )
    game_id = cur.lastrowid

    db.executemany(
        """INSERT INTO moves (
            game_id, ply, move_number, side, san, uci, fen_before, fen_after,
            clock_seconds, move_time_seconds
        ) VALUES (?,?,?,?,?,?,?,?,?,?)""",
        [
            (game_id, m.ply, m.move_number, m.side, m.san, m.uci,
             m.fen_before, m.fen_after, m.clock_seconds, m.move_time_seconds)
            for m in parsed.moves
        ],
    )
    return 1
