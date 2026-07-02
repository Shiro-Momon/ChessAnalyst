from fastapi import APIRouter, HTTPException

from ..config import settings
from ..schemas import AdhocAnalyzeIn, AdhocAnalyzeOut, MoveOut
from ..services.analysis_service import worker

router = APIRouter(prefix="/api/analyze", tags=["analyze"])

MAX_ADHOC_PLIES = 300


@router.post("/adhoc", response_model=AdhocAnalyzeOut)
def analyze_adhoc(body: AdhocAnalyzeIn):
    """Analyze a pasted PGN without persisting anything. No login required."""
    if not body.pgn:
        if body.chess_com_url:
            raise HTTPException(
                status_code=400,
                detail="Direct chess.com URLs aren't supported yet — open the game on "
                       "chess.com, use Share > PGN, and paste the PGN here.",
            )
        raise HTTPException(status_code=400, detail="Provide a PGN to analyze")

    try:
        parsed, (results, white_acc, black_acc) = worker.analyze_adhoc(body.pgn, body.depth)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if len(parsed.moves) > MAX_ADHOC_PLIES:
        raise HTTPException(status_code=400, detail="Game too long for ad-hoc analysis")

    moves = [
        MoveOut(
            ply=m.ply, move_number=m.move_number, side=m.side, san=m.san, uci=m.uci,
            fen_before=m.fen_before, fen_after=m.fen_after,
            clock_seconds=m.clock_seconds, move_time_seconds=m.move_time_seconds,
            eval_cp=r.eval_cp, eval_mate=r.eval_mate,
            best_move_uci=r.best_move_uci, best_move_san=r.best_move_san,
            win_pct_before=r.win_pct_before, win_pct_after=r.win_pct_after,
            cp_loss=r.cp_loss, classification=r.classification, is_book=bool(r.is_book),
        )
        for m, r in zip(parsed.moves, results)
    ]
    return AdhocAnalyzeOut(
        white_username=parsed.headers.get("White"),
        black_username=parsed.headers.get("Black"),
        opening_name=parsed.opening_name,
        white_accuracy=white_acc,
        black_accuracy=black_acc,
        engine_name=None,
        engine_depth=body.depth or settings.stockfish_depth,
        moves=moves,
    )
