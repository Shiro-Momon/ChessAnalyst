import csv
import io
import json
import sqlite3

import chess
import chess.pgn

# NAG codes: $1 good, $2 mistake, $4 blunder, $6 inaccuracy
NAG_BY_CLASSIFICATION = {
    "Best": 1,
    "Mistake": 2,
    "Blunder": 4,
    "Inaccuracy": 6,
}

MOVE_EXPORT_FIELDS = [
    "ply", "move_number", "side", "san", "uci", "clock_seconds", "move_time_seconds",
    "eval_cp", "eval_mate", "best_move_san", "win_pct_before", "win_pct_after",
    "cp_loss", "classification", "is_book",
]


def _eval_comment(row: sqlite3.Row) -> str | None:
    if row["eval_mate"] is not None:
        return f"[%eval #{row['eval_mate']}]"
    if row["eval_cp"] is not None:
        return f"[%eval {row['eval_cp'] / 100:.2f}]"
    return None


def annotated_pgn(game: sqlite3.Row, moves: list[sqlite3.Row]) -> str:
    """Rebuild the PGN with %eval comments, NAGs, and best-move variations."""
    import io as _io
    original = chess.pgn.read_game(_io.StringIO(game["pgn"]))
    if original is None:
        return game["pgn"]

    by_ply = {m["ply"]: m for m in moves}
    board = original.board()
    for ply, node in enumerate(original.mainline(), start=1):
        row = by_ply.get(ply)
        if row is None:
            board.push(node.move)
            continue
        parts = [node.comment] if node.comment else []
        ev = _eval_comment(row)
        if ev:
            parts.append(ev)
        cls = row["classification"]
        if cls and cls not in ("Book", "Best", "Excellent", "Good"):
            parts.append(f"{cls}. Best was {row['best_move_san']}.")
            if row["best_move_uci"] and row["best_move_uci"] != row["uci"]:
                node.parent.add_variation(chess.Move.from_uci(row["best_move_uci"]))
        if cls in NAG_BY_CLASSIFICATION:
            node.nags.add(NAG_BY_CLASSIFICATION[cls])
        node.comment = " ".join(p for p in parts if p)
        board.push(node.move)

    exporter = chess.pgn.StringExporter(headers=True, variations=True, comments=True)
    return original.accept(exporter)


def game_json(game: sqlite3.Row, moves: list[sqlite3.Row]) -> str:
    g = {k: game[k] for k in game.keys() if k not in ("user_id",)}
    g["moves"] = [{k: m[k] for k in MOVE_EXPORT_FIELDS} for m in moves]
    return json.dumps(g, indent=2)


def moves_csv(games_with_moves: list[tuple[sqlite3.Row, list[sqlite3.Row]]]) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["game_id", "game_url", "end_time", "time_class", "opening_name",
                     "player_color", "player_result", *MOVE_EXPORT_FIELDS])
    for game, moves in games_with_moves:
        for m in moves:
            writer.writerow([
                game["id"], game["url"], game["end_time"], game["time_class"],
                game["opening_name"], game["player_color"], game["player_result"],
                *[m[f] for f in MOVE_EXPORT_FIELDS],
            ])
    return buf.getvalue()


def all_games_json(games_with_moves: list[tuple[sqlite3.Row, list[sqlite3.Row]]]) -> str:
    out = []
    for game, moves in games_with_moves:
        g = {k: game[k] for k in game.keys() if k not in ("user_id",)}
        g["moves"] = [{k: m[k] for k in MOVE_EXPORT_FIELDS} for m in moves]
        out.append(g)
    return json.dumps(out, indent=2)
