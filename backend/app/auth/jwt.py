import time

import jwt as pyjwt

from ..config import settings

ALGORITHM = "HS256"
COOKIE_NAME = "chessanalyst_session"


def create_token(user_id: int) -> str:
    now = int(time.time())
    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + settings.jwt_expiry_days * 86400,
    }
    return pyjwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)


def decode_token(token: str) -> int | None:
    """Return the user_id, or None if the token is invalid/expired."""
    try:
        payload = pyjwt.decode(token, settings.jwt_secret, algorithms=[ALGORITHM])
        return int(payload["sub"])
    except (pyjwt.InvalidTokenError, KeyError, ValueError):
        return None
