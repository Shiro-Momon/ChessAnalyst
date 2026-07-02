import httpx

BASE = "https://api.chess.com/pub"
USER_AGENT = "ChessAnalyst/1.0 (contact: nazirzato.a@gmail.com; github.com/Shiro-Momon/ChessAnalyst)"


class ChessComError(Exception):
    pass


def _client() -> httpx.Client:
    return httpx.Client(headers={"User-Agent": USER_AGENT}, timeout=30.0, follow_redirects=True)


def fetch_archives(username: str) -> list[str]:
    """Return the list of monthly archive URLs for a player, oldest first."""
    with _client() as client:
        resp = client.get(f"{BASE}/player/{username.lower()}/games/archives")
        if resp.status_code == 404:
            raise ChessComError(f"chess.com user '{username}' not found")
        resp.raise_for_status()
        return resp.json().get("archives", [])


def fetch_month(archive_url: str) -> list[dict]:
    """Return the raw game objects for one monthly archive URL."""
    with _client() as client:
        resp = client.get(archive_url)
        resp.raise_for_status()
        return resp.json().get("games", [])


def fetch_game_by_url(game_url: str, username_hint: str | None = None) -> dict | None:
    """Best-effort fetch of a single game object given a chess.com game URL.

    The public API has no per-game endpoint, so this extracts the player from the
    URL page is not possible without scraping; instead callers should pass the PGN
    directly. Kept as a placeholder that returns None so the ad-hoc endpoint can
    give a clear error message.
    """
    return None
