import io
import re
from dataclasses import dataclass, field

import chess
import chess.pgn

CLK_RE = re.compile(r"\[%clk (\d+):(\d+):(\d+(?:\.\d+)?)\]")

# chess.com per-side result codes that mean a draw
DRAW_RESULTS = {"agreed", "repetition", "stalemate", "insufficient", "50move", "timevsinsufficient"}


@dataclass
class ParsedMove:
    ply: int
    move_number: int
    side: str
    san: str
    uci: str
    fen_before: str
    fen_after: str
    clock_seconds: float | None = None
    move_time_seconds: float | None = None


@dataclass
class ParsedGame:
    headers: dict
    moves: list[ParsedMove] = field(default_factory=list)
    final_fen: str = chess.STARTING_FEN
    eco_code: str | None = None
    eco_url: str | None = None
    opening_name: str | None = None


def opening_name_from_eco_url(eco_url: str | None) -> str | None:
    if not eco_url:
        return None
    slug = eco_url.rstrip("/").rsplit("/", 1)[-1]
    # strip trailing move-list part like "...2.Nf3-Nc6-3.Bb5" for a cleaner name
    slug = re.sub(r"[-.]?\d+\..*$", "", slug)
    name = slug.replace("-", " ").strip(" .")
    return name or None


def parse_time_control(time_control: str | None) -> tuple[float | None, float]:
    """Return (base_seconds, increment_seconds) from a PGN TimeControl like '600+5' or '600'."""
    if not time_control:
        return None, 0.0
    m = re.match(r"^(\d+)(?:\+(\d+))?$", time_control.strip())
    if not m:
        return None, 0.0
    return float(m.group(1)), float(m.group(2) or 0)


def _clock_from_comment(comment: str) -> float | None:
    m = CLK_RE.search(comment)
    if not m:
        return None
    hours, minutes, seconds = int(m.group(1)), int(m.group(2)), float(m.group(3))
    return hours * 3600 + minutes * 60 + seconds


def normalize_result(white_result: str | None, black_result: str | None, player_color: str) -> str:
    my_result = white_result if player_color == "white" else black_result
    if my_result == "win":
        return "win"
    if my_result in DRAW_RESULTS:
        return "draw"
    return "loss"


def parse_pgn(pgn_text: str, time_control: str | None = None) -> ParsedGame:
    game = chess.pgn.read_game(io.StringIO(pgn_text))
    if game is None:
        raise ValueError("Could not parse PGN")

    headers = dict(game.headers)
    tc = time_control or headers.get("TimeControl")
    _, increment = parse_time_control(tc)

    parsed = ParsedGame(
        headers=headers,
        eco_code=headers.get("ECO"),
        eco_url=headers.get("ECOUrl"),
        opening_name=opening_name_from_eco_url(headers.get("ECOUrl")),
    )

    board = game.board()
    prev_clock: dict[str, float | None] = {"white": None, "black": None}

    for ply, node in enumerate(game.mainline(), start=1):
        move = node.move
        side = "white" if board.turn == chess.WHITE else "black"
        move_number = board.fullmove_number
        fen_before = board.fen()
        san = board.san(move)
        uci = move.uci()
        board.push(move)

        clock = _clock_from_comment(node.comment or "")
        move_time = None
        if clock is not None and prev_clock[side] is not None:
            move_time = max(0.0, prev_clock[side] + increment - clock)
        prev_clock[side] = clock

        parsed.moves.append(ParsedMove(
            ply=ply,
            move_number=move_number,
            side=side,
            san=san,
            uci=uci,
            fen_before=fen_before,
            fen_after=board.fen(),
            clock_seconds=clock,
            move_time_seconds=move_time,
        ))

    parsed.final_fen = board.fen()
    return parsed
