from pydantic import BaseModel, EmailStr, Field


# ---- auth ----

class RegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    chess_com_username: str | None = None


class LoginIn(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    email: str
    chess_com_username: str | None
    last_synced_month: str | None


class ChessComUsernameIn(BaseModel):
    chess_com_username: str = Field(min_length=1, max_length=64)


# ---- sync ----

class SyncResult(BaseModel):
    new_games: int
    months_checked: int
    remaining_months: int


# ---- games ----

class GameSummary(BaseModel):
    id: int
    url: str | None
    time_class: str | None
    time_control: str | None
    rated: bool | None
    end_time: int | None
    white_username: str | None
    black_username: str | None
    white_rating: int | None
    black_rating: int | None
    player_color: str | None
    player_result: str | None
    eco_code: str | None
    opening_name: str | None
    analysis_status: str
    white_accuracy: float | None
    black_accuracy: float | None


class MoveOut(BaseModel):
    ply: int
    move_number: int
    side: str
    san: str
    uci: str
    fen_before: str
    fen_after: str
    clock_seconds: float | None
    move_time_seconds: float | None
    eval_cp: int | None
    eval_mate: int | None
    best_move_uci: str | None
    best_move_san: str | None
    win_pct_before: float | None
    win_pct_after: float | None
    cp_loss: float | None
    classification: str | None
    is_book: bool


class GameDetail(GameSummary):
    pgn: str
    analysis_error: str | None
    engine_name: str | None
    engine_depth: int | None
    moves: list[MoveOut]


class GameListOut(BaseModel):
    games: list[GameSummary]
    total: int


class AnalysisStatusOut(BaseModel):
    id: int
    analysis_status: str
    analysis_error: str | None
    queue_position: int | None = None


# ---- ad-hoc analysis ----

class AdhocAnalyzeIn(BaseModel):
    pgn: str | None = None
    chess_com_url: str | None = None
    depth: int | None = Field(default=None, ge=6, le=24)


class AdhocAnalyzeOut(BaseModel):
    white_username: str | None
    black_username: str | None
    opening_name: str | None
    white_accuracy: float | None
    black_accuracy: float | None
    engine_name: str | None
    engine_depth: int
    moves: list[MoveOut]
