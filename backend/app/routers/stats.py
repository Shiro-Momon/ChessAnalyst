import sqlite3

from fastapi import APIRouter, Depends, Query, Response

from ..auth.deps import get_current_user
from ..db import get_db
from ..services import export_service, stats_service

router = APIRouter(prefix="/api", tags=["stats"])


@router.get("/stats/openings")
def openings(
    time_class: str | None = None,
    color: str | None = Query(default=None, pattern="^(white|black)$"),
    user: sqlite3.Row = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    return stats_service.opening_stats(db, user["id"], time_class, color)


@router.get("/stats/accuracy-trend")
def accuracy_trend(
    time_class: str | None = None,
    color: str | None = Query(default=None, pattern="^(white|black)$"),
    user: sqlite3.Row = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    return stats_service.accuracy_trend(db, user["id"], time_class, color)


@router.get("/stats/time-management")
def time_management(
    time_class: str | None = None,
    color: str | None = Query(default=None, pattern="^(white|black)$"),
    user: sqlite3.Row = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    return stats_service.time_management(db, user["id"], time_class, color)


@router.get("/export/all")
def export_all(
    format: str = Query(default="json", pattern="^(json|csv)$"),
    user: sqlite3.Row = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    games = db.execute(
        "SELECT * FROM games WHERE user_id = ? ORDER BY end_time DESC", (user["id"],)
    ).fetchall()
    games_with_moves = [
        (g, db.execute("SELECT * FROM moves WHERE game_id = ? ORDER BY ply", (g["id"],)).fetchall())
        for g in games
    ]
    if format == "json":
        content, media = export_service.all_games_json(games_with_moves), "application/json"
    else:
        content, media = export_service.moves_csv(games_with_moves), "text/csv"
    return Response(
        content=content,
        media_type=media,
        headers={"Content-Disposition": f'attachment; filename="chessanalyst-export.{format}"'},
    )
