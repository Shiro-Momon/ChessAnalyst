from pathlib import Path

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    jwt_secret: str = "dev-only-secret-change-me-in-production-0000"
    jwt_expiry_days: int = 7
    db_path: str = str(Path(__file__).resolve().parent.parent / "data" / "chessanalyst.db")

    stockfish_path: str = "stockfish"
    stockfish_depth: int = 14
    stockfish_move_time: float = 2.0
    stockfish_threads: int = 2
    stockfish_hash_mb: int = 256

    cookie_secure: bool = True

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()
