import sqlite3

from fastapi import Depends, HTTPException, Request

from ..db import get_db
from .jwt import COOKIE_NAME, decode_token


def _user_from_request(request: Request, db: sqlite3.Connection) -> sqlite3.Row | None:
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        return None
    user_id = decode_token(token)
    if user_id is None:
        return None
    return db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()


def get_current_user(request: Request, db: sqlite3.Connection = Depends(get_db)) -> sqlite3.Row:
    user = _user_from_request(request, db)
    if user is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return user


def get_optional_user(request: Request, db: sqlite3.Connection = Depends(get_db)) -> sqlite3.Row | None:
    return _user_from_request(request, db)
