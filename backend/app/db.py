import sqlite3
from contextlib import contextmanager
from pathlib import Path

from .config import settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    chess_com_username TEXT,
    last_synced_month TEXT,
    created_at INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS games (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    chess_com_uuid TEXT,
    url TEXT,
    pgn TEXT NOT NULL,
    time_class TEXT,
    time_control TEXT,
    rated INTEGER,
    rules TEXT DEFAULT 'chess',
    end_time INTEGER,
    white_username TEXT,
    black_username TEXT,
    white_rating INTEGER,
    black_rating INTEGER,
    white_result TEXT,
    black_result TEXT,
    player_color TEXT,
    player_result TEXT,
    eco_code TEXT,
    eco_url TEXT,
    opening_name TEXT,
    final_fen TEXT,
    synced_at INTEGER,
    analysis_status TEXT NOT NULL DEFAULT 'pending',
    analysis_error TEXT,
    analyzed_at INTEGER,
    engine_name TEXT,
    engine_depth INTEGER,
    white_accuracy REAL,
    black_accuracy REAL,
    UNIQUE(user_id, chess_com_uuid)
);
CREATE INDEX IF NOT EXISTS idx_games_user ON games(user_id);
CREATE INDEX IF NOT EXISTS idx_games_status ON games(analysis_status);

CREATE TABLE IF NOT EXISTS moves (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    game_id INTEGER NOT NULL REFERENCES games(id) ON DELETE CASCADE,
    ply INTEGER NOT NULL,
    move_number INTEGER NOT NULL,
    side TEXT NOT NULL,
    san TEXT NOT NULL,
    uci TEXT NOT NULL,
    fen_before TEXT NOT NULL,
    fen_after TEXT NOT NULL,
    clock_seconds REAL,
    move_time_seconds REAL,
    eval_cp INTEGER,
    eval_mate INTEGER,
    best_move_uci TEXT,
    best_move_san TEXT,
    win_pct_before REAL,
    win_pct_after REAL,
    cp_loss REAL,
    classification TEXT,
    is_book INTEGER NOT NULL DEFAULT 0,
    UNIQUE(game_id, ply)
);
CREATE INDEX IF NOT EXISTS idx_moves_game ON moves(game_id);
"""


def _configure(conn: sqlite3.Connection) -> None:
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=5000")
    conn.execute("PRAGMA foreign_keys=ON")


def init_db() -> None:
    Path(settings.db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(settings.db_path)
    try:
        _configure(conn)
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()


@contextmanager
def get_conn():
    conn = sqlite3.connect(settings.db_path)
    try:
        _configure(conn)
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_db():
    """FastAPI dependency."""
    with get_conn() as conn:
        yield conn
