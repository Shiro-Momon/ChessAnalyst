import sqlite3

from fastapi import APIRouter, Depends, HTTPException

from ..auth.deps import get_current_user
from ..db import get_db
from ..schemas import SyncResult
from ..services import sync_service
from ..services.chesscom_client import ChessComError

router = APIRouter(prefix="/api", tags=["sync"])


@router.post("/sync", response_model=SyncResult)
def sync(user: sqlite3.Row = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    try:
        result = sync_service.sync_user_games(db, user)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except ChessComError as exc:
        raise HTTPException(status_code=502, detail=str(exc))
    return SyncResult(**result)
