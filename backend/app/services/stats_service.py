import sqlite3

from .pgn_parser import parse_time_control

TIME_TROUBLE_FRACTION = 0.20


def _filters(user_id: int, time_class: str | None, color: str | None) -> tuple[str, list]:
    where = "g.user_id = ?"
    params: list = [user_id]
    if time_class:
        where += " AND g.time_class = ?"
        params.append(time_class)
    if color:
        where += " AND g.player_color = ?"
        params.append(color)
    return where, params


def opening_stats(db: sqlite3.Connection, user_id: int,
                  time_class: str | None = None, color: str | None = None) -> list[dict]:
    where, params = _filters(user_id, time_class, color)
    rows = db.execute(
        f"""SELECT COALESCE(g.opening_name, g.eco_code, 'Unknown') AS opening,
                   g.eco_code,
                   COUNT(*) AS games,
                   SUM(g.player_result = 'win') AS wins,
                   SUM(g.player_result = 'loss') AS losses,
                   SUM(g.player_result = 'draw') AS draws,
                   AVG(CASE WHEN g.player_color = 'white' THEN g.white_accuracy
                            ELSE g.black_accuracy END) AS avg_accuracy
            FROM games g
            WHERE {where}
            GROUP BY opening
            ORDER BY games DESC""",
        params,
    ).fetchall()
    return [
        {
            "opening": r["opening"],
            "eco_code": r["eco_code"],
            "games": r["games"],
            "wins": r["wins"],
            "losses": r["losses"],
            "draws": r["draws"],
            "win_rate": round(100.0 * r["wins"] / r["games"], 1) if r["games"] else 0.0,
            "avg_accuracy": round(r["avg_accuracy"], 1) if r["avg_accuracy"] is not None else None,
        }
        for r in rows
    ]


def accuracy_trend(db: sqlite3.Connection, user_id: int,
                   time_class: str | None = None, color: str | None = None) -> list[dict]:
    where, params = _filters(user_id, time_class, color)
    rows = db.execute(
        f"""SELECT g.id, g.end_time,
                   CASE WHEN g.player_color = 'white' THEN g.white_accuracy ELSE g.black_accuracy END AS accuracy,
                   CASE WHEN g.player_color = 'white' THEN g.white_rating ELSE g.black_rating END AS rating,
                   g.player_result, g.time_class
            FROM games g
            WHERE {where} AND g.end_time IS NOT NULL
            ORDER BY g.end_time ASC""",
        params,
    ).fetchall()
    return [dict(r) for r in rows]


def time_management(db: sqlite3.Connection, user_id: int,
                    time_class: str | None = None, color: str | None = None) -> dict:
    where, params = _filters(user_id, time_class, color)
    # per-classification move-time stats for the player's own moves
    rows = db.execute(
        f"""SELECT m.classification,
                   COUNT(*) AS moves,
                   AVG(m.move_time_seconds) AS avg_move_time,
                   AVG(m.clock_seconds) AS avg_clock_remaining
            FROM moves m JOIN games g ON g.id = m.game_id
            WHERE {where} AND m.side = g.player_color
              AND m.classification IS NOT NULL AND m.move_time_seconds IS NOT NULL
            GROUP BY m.classification""",
        params,
    ).fetchall()
    by_classification = [
        {
            "classification": r["classification"],
            "moves": r["moves"],
            "avg_move_time": round(r["avg_move_time"], 1) if r["avg_move_time"] is not None else None,
            "avg_clock_remaining": round(r["avg_clock_remaining"], 1) if r["avg_clock_remaining"] is not None else None,
        }
        for r in rows
    ]

    # time-trouble blunders: player mistakes/blunders with clock < 20% of base time
    tt_rows = db.execute(
        f"""SELECT g.id AS game_id, g.url, g.opening_name, g.time_control, g.end_time,
                   m.ply, m.move_number, m.san, m.classification, m.clock_seconds, m.cp_loss
            FROM moves m JOIN games g ON g.id = m.game_id
            WHERE {where} AND m.side = g.player_color
              AND m.classification IN ('Mistake', 'Blunder')
              AND m.clock_seconds IS NOT NULL
            ORDER BY g.end_time DESC, m.ply ASC""",
        params,
    ).fetchall()
    time_trouble = []
    for r in tt_rows:
        base, _ = parse_time_control(r["time_control"])
        if base and r["clock_seconds"] < base * TIME_TROUBLE_FRACTION:
            d = dict(r)
            d.pop("time_control")
            time_trouble.append(d)

    return {"by_classification": by_classification, "time_trouble_moves": time_trouble[:100]}
