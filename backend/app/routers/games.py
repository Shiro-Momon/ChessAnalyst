import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from ..auth.deps import get_current_user
from ..db import get_db
from ..schemas import AnalysisStatusOut, GameDetail, GameListOut, GameSummary, MoveOut
from ..services import export_service
from ..services.analysis_service import worker

router = APIRouter(prefix="/api/games", tags=["games"])

SUMMARY_COLS = """id, url, time_class, time_control, rated, end_time,
    white_username, black_username, white_rating, black_rating,
    player_color, player_result, eco_code, opening_name,
    analysis_status, white_accuracy, black_accuracy"""


def _summary(row: sqlite3.Row) -> GameSummary:
    d = dict(row)
    d["rated"] = bool(d["rated"]) if d["rated"] is not None else None
    return GameSummary(**d)


def _get_owned_game(db: sqlite3.Connection, user_id: int, game_id: int) -> sqlite3.Row:
    game = db.execute(
        "SELECT * FROM games WHERE id = ? AND user_id = ?", (game_id, user_id)
    ).fetchone()
    if game is None:
        raise HTTPException(status_code=404, detail="Game not found")
    return game


def _get_moves(db: sqlite3.Connection, game_id: int) -> list[sqlite3.Row]:
    return db.execute(
        "SELECT * FROM moves WHERE game_id = ? ORDER BY ply", (game_id,)
    ).fetchall()


@router.get("", response_model=GameListOut)
def list_games(
    time_class: str | None = None,
    result: str | None = None,
    limit: int = Query(default=50, le=200),
    offset: int = 0,
    user: sqlite3.Row = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    where = "user_id = ?"
    params: list = [user["id"]]
    if time_class:
        where += " AND time_class = ?"
        params.append(time_class)
    if result:
        where += " AND player_result = ?"
        params.append(result)
    total = db.execute(f"SELECT COUNT(*) AS n FROM games WHERE {where}", params).fetchone()["n"]
    rows = db.execute(
        f"SELECT {SUMMARY_COLS} FROM games WHERE {where} ORDER BY end_time DESC LIMIT ? OFFSET ?",
        [*params, limit, offset],
    ).fetchall()
    return GameListOut(games=[_summary(r) for r in rows], total=total)


@router.get("/{game_id}", response_model=GameDetail)
def get_game(
    game_id: int,
    user: sqlite3.Row = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    game = _get_owned_game(db, user["id"], game_id)
    moves = _get_moves(db, game_id)
    d = dict(game)
    d.pop("user_id")
    d["rated"] = bool(d["rated"]) if d["rated"] is not None else None
    d["moves"] = [
        MoveOut(**{**dict(m), "is_book": bool(m["is_book"])}) for m in moves
    ]
    return GameDetail(**d)


@router.post("/{game_id}/analyze", response_model=AnalysisStatusOut, status_code=202)
def analyze_game(
    game_id: int,
    user: sqlite3.Row = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    game = _get_owned_game(db, user["id"], game_id)
    if game["analysis_status"] in ("running",):
        return AnalysisStatusOut(id=game_id, analysis_status="running", analysis_error=None)
    worker.enqueue(game_id)
    return AnalysisStatusOut(
        id=game_id, analysis_status="pending", analysis_error=None,
        queue_position=worker.queue_position(game_id),
    )


@router.post("/analyze-all", status_code=202)
def analyze_all(
    user: sqlite3.Row = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    rows = db.execute(
        "SELECT id FROM games WHERE user_id = ? AND analysis_status IN ('pending', 'failed') ORDER BY end_time DESC",
        (user["id"],),
    ).fetchall()
    for r in rows:
        worker.enqueue(r["id"])
    return {"enqueued": len(rows)}


@router.get("/{game_id}/analysis-status", response_model=AnalysisStatusOut)
def analysis_status(
    game_id: int,
    user: sqlite3.Row = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    game = _get_owned_game(db, user["id"], game_id)
    return AnalysisStatusOut(
        id=game_id,
        analysis_status=game["analysis_status"],
        analysis_error=game["analysis_error"],
        queue_position=worker.queue_position(game_id),
    )


@router.get("/{game_id}/export")
def export_game(
    game_id: int,
    format: str = Query(default="pgn", pattern="^(pgn|json|csv)$"),
    user: sqlite3.Row = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    game = _get_owned_game(db, user["id"], game_id)
    moves = _get_moves(db, game_id)
    filename = f"chessanalyst-game-{game_id}.{format}"
    if format == "pgn":
        content, media = export_service.annotated_pgn(game, moves), "application/x-chess-pgn"
    elif format == "json":
        content, media = export_service.game_json(game, moves), "application/json"
    else:
        content, media = export_service.moves_csv([(game, moves)]), "text/csv"
    return Response(
        content=content,
        media_type=media,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
