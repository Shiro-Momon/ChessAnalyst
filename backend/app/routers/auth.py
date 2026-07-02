import sqlite3
import time

from fastapi import APIRouter, Depends, HTTPException, Response

from ..auth.deps import get_current_user
from ..auth.hashing import hash_password, verify_password
from ..auth.jwt import COOKIE_NAME, create_token
from ..config import settings
from ..db import get_db
from ..schemas import ChessComUsernameIn, LoginIn, RegisterIn, UserOut

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _set_session_cookie(response: Response, user_id: int) -> None:
    response.set_cookie(
        key=COOKIE_NAME,
        value=create_token(user_id),
        max_age=settings.jwt_expiry_days * 86400,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        path="/",
    )


def _user_out(row: sqlite3.Row) -> UserOut:
    return UserOut(
        id=row["id"],
        email=row["email"],
        chess_com_username=row["chess_com_username"],
        last_synced_month=row["last_synced_month"],
    )


@router.post("/register", response_model=UserOut, status_code=201)
def register(body: RegisterIn, response: Response, db: sqlite3.Connection = Depends(get_db)):
    email = body.email.lower()
    existing = db.execute("SELECT 1 FROM users WHERE email = ?", (email,)).fetchone()
    if existing:
        raise HTTPException(status_code=409, detail="An account with this email already exists")
    cur = db.execute(
        "INSERT INTO users (email, password_hash, chess_com_username, created_at) VALUES (?,?,?,?)",
        (email, hash_password(body.password), body.chess_com_username, int(time.time())),
    )
    user = db.execute("SELECT * FROM users WHERE id = ?", (cur.lastrowid,)).fetchone()
    _set_session_cookie(response, user["id"])
    return _user_out(user)


@router.post("/login", response_model=UserOut)
def login(body: LoginIn, response: Response, db: sqlite3.Connection = Depends(get_db)):
    user = db.execute("SELECT * FROM users WHERE email = ?", (body.email.lower(),)).fetchone()
    if user is None or not verify_password(body.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    _set_session_cookie(response, user["id"])
    return _user_out(user)


@router.post("/logout", status_code=204)
def logout(response: Response):
    response.delete_cookie(COOKIE_NAME, path="/")


@router.get("/me", response_model=UserOut)
def me(user: sqlite3.Row = Depends(get_current_user)):
    return _user_out(user)


@router.put("/chesscom-username", response_model=UserOut)
def set_chesscom_username(
    body: ChessComUsernameIn,
    user: sqlite3.Row = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
):
    db.execute(
        "UPDATE users SET chess_com_username = ?, last_synced_month = NULL WHERE id = ?",
        (body.chess_com_username.strip(), user["id"]),
    )
    updated = db.execute("SELECT * FROM users WHERE id = ?", (user["id"],)).fetchone()
    return _user_out(updated)
