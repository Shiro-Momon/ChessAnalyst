import math
import queue
import sqlite3
import threading
import time

import chess
import chess.engine

from ..config import settings
from ..db import get_conn
from .pgn_parser import ParsedMove, parse_pgn

BOOK_PLY_LIMIT = 20

# win% loss thresholds (see CLAUDE.md)
GOOD_MAX = 5.0
EXCELLENT_MAX = 2.0
INACCURACY_MAX = 10.0
MISTAKE_MAX = 20.0


def win_percent(score: chess.engine.PovScore, pov: chess.Color) -> float:
    """Lichess win% formula from a PovScore, from `pov`'s perspective."""
    s = score.pov(pov)
    if s.is_mate():
        return 100.0 if s.mate() > 0 else 0.0
    cp = s.score()
    if cp is None:
        return 50.0
    return 50.0 + 50.0 * (2.0 / (1.0 + math.exp(-0.00368208 * cp)) - 1.0)


def classify(win_pct_loss: float, is_best_move: bool) -> str:
    if win_pct_loss < EXCELLENT_MAX:
        return "Best" if is_best_move else "Excellent"
    if win_pct_loss < GOOD_MAX:
        return "Good"
    if win_pct_loss < INACCURACY_MAX:
        return "Inaccuracy"
    if win_pct_loss < MISTAKE_MAX:
        return "Mistake"
    return "Blunder"


def accuracy(avg_win_pct_loss: float) -> float:
    return max(0.0, min(100.0, 103.1668 * math.exp(-0.04354 * avg_win_pct_loss) - 3.1669))


class MoveAnalysis:
    __slots__ = ("eval_cp", "eval_mate", "best_move_uci", "best_move_san",
                 "win_pct_before", "win_pct_after", "cp_loss", "classification", "is_book")

    def __init__(self, **kw):
        for k in self.__slots__:
            setattr(self, k, kw.get(k))


def analyze_moves(engine: chess.engine.SimpleEngine, moves: list[ParsedMove],
                  depth: int) -> tuple[list[MoveAnalysis], float | None, float | None]:
    """Analyze a game move-by-move. Returns (per-move analysis, white_accuracy, black_accuracy).

    One engine.analyse() per position: position i's eval both scores the move that
    led to it and provides the best move for the next one.
    """
    limit = chess.engine.Limit(depth=depth, time=settings.stockfish_move_time)
    results: list[MoveAnalysis] = []
    losses: dict[str, list[float]] = {"white": [], "black": []}

    board = chess.Board(moves[0].fen_before) if moves else chess.Board()
    info = engine.analyse(board, limit)
    prev_score: chess.engine.PovScore = info["score"]
    prev_best = info["pv"][0] if info.get("pv") else None

    for m in moves:
        mover = chess.WHITE if m.side == "white" else chess.BLACK
        wp_before = win_percent(prev_score, mover)
        best_uci = prev_best.uci() if prev_best else None
        best_san = board.san(prev_best) if prev_best else None
        is_best = best_uci == m.uci

        board.push_uci(m.uci)

        if board.is_game_over():
            outcome = board.outcome()
            if outcome and outcome.winner is not None:
                wp_after = 100.0 if outcome.winner == mover else 0.0
            else:
                wp_after = 50.0
            eval_cp, eval_mate = None, None
            prev_best = None
            # terminal position: encode as mate-0-style eval for storage clarity
            if outcome and outcome.winner is not None:
                eval_mate = 0
        else:
            info = engine.analyse(board, limit)
            score = info["score"]
            prev_best = info["pv"][0] if info.get("pv") else None
            prev_score = score
            wp_after = win_percent(score, mover)
            white_score = score.pov(chess.WHITE)
            eval_mate = white_score.mate() if white_score.is_mate() else None
            eval_cp = white_score.score() if not white_score.is_mate() else None

        # playing the engine's own top move never counts as a loss (evals at
        # consecutive depths can disagree, e.g. a mate found only one ply later)
        loss = 0.0 if is_best else max(0.0, wp_before - wp_after)
        is_book = m.ply <= BOOK_PLY_LIMIT and loss < GOOD_MAX
        cls = "Book" if is_book else classify(loss, is_best)
        if not is_book:
            losses[m.side].append(loss)

        results.append(MoveAnalysis(
            eval_cp=eval_cp, eval_mate=eval_mate,
            best_move_uci=best_uci, best_move_san=best_san,
            win_pct_before=round(wp_before, 2), win_pct_after=round(wp_after, 2),
            cp_loss=round(loss, 2), classification=cls, is_book=is_book,
        ))

    def side_accuracy(side: str) -> float | None:
        all_losses = losses[side]
        if not all_losses:
            return None
        return round(accuracy(sum(all_losses) / len(all_losses)), 1)

    return results, side_accuracy("white"), side_accuracy("black")


class AnalysisWorker:
    """Single background thread owning one persistent Stockfish process.

    Game IDs are queued via enqueue(); games.analysis_status is the progress signal.
    """

    def __init__(self):
        self._queue: queue.Queue[int] = queue.Queue()
        self._queued: set[int] = set()
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._engine: chess.engine.SimpleEngine | None = None
        self._engine_lock = threading.Lock()  # serializes ad-hoc vs background use

    # -- lifecycle --

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, name="analysis-worker", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        self._queue.put(-1)  # wake the worker
        if self._thread:
            self._thread.join(timeout=10)
        with self._engine_lock:
            if self._engine:
                try:
                    self._engine.quit()
                except chess.engine.EngineError:
                    pass
                self._engine = None

    def _get_engine(self) -> chess.engine.SimpleEngine:
        if self._engine is None:
            engine = chess.engine.SimpleEngine.popen_uci(settings.stockfish_path)
            engine.configure({
                "Threads": settings.stockfish_threads,
                "Hash": settings.stockfish_hash_mb,
            })
            self._engine = engine
        return self._engine

    # -- queueing --

    def enqueue(self, game_id: int) -> None:
        with self._lock:
            if game_id in self._queued:
                return
            self._queued.add(game_id)
        with get_conn() as db:
            db.execute(
                "UPDATE games SET analysis_status = 'pending', analysis_error = NULL WHERE id = ?",
                (game_id,),
            )
        self._queue.put(game_id)

    def queue_position(self, game_id: int) -> int | None:
        with self._lock:
            if game_id not in self._queued:
                return None
        return self._queue.qsize()

    # -- ad-hoc (synchronous, not persisted) --

    def analyze_adhoc(self, pgn_text: str, depth: int | None = None):
        parsed = parse_pgn(pgn_text)
        if not parsed.moves:
            raise ValueError("PGN contains no moves")
        with self._engine_lock:
            engine = self._get_engine()
            return parsed, analyze_moves(engine, parsed.moves, depth or settings.stockfish_depth)

    # -- worker loop --

    def _run(self) -> None:
        while not self._stop.is_set():
            game_id = self._queue.get()
            if game_id < 0 or self._stop.is_set():
                break
            try:
                self._analyze_game(game_id)
            except Exception as exc:  # noqa: BLE001 - worker must survive any game failure
                with get_conn() as db:
                    db.execute(
                        "UPDATE games SET analysis_status = 'failed', analysis_error = ? WHERE id = ?",
                        (str(exc)[:500], game_id),
                    )
                # engine may be dead (crash/timeout) — drop it so it respawns
                with self._engine_lock:
                    if self._engine:
                        try:
                            self._engine.quit()
                        except Exception:
                            pass
                        self._engine = None
            finally:
                with self._lock:
                    self._queued.discard(game_id)

    def _analyze_game(self, game_id: int) -> None:
        with get_conn() as db:
            game = db.execute("SELECT * FROM games WHERE id = ?", (game_id,)).fetchone()
            if game is None:
                return
            db.execute("UPDATE games SET analysis_status = 'running' WHERE id = ?", (game_id,))

        parsed = parse_pgn(game["pgn"], game["time_control"])
        depth = settings.stockfish_depth

        with self._engine_lock:
            engine = self._get_engine()
            engine_name = engine.id.get("name", "stockfish")
            results, white_acc, black_acc = analyze_moves(engine, parsed.moves, depth)

        with get_conn() as db:
            for m, r in zip(parsed.moves, results):
                db.execute(
                    """UPDATE moves SET eval_cp=?, eval_mate=?, best_move_uci=?, best_move_san=?,
                       win_pct_before=?, win_pct_after=?, cp_loss=?, classification=?, is_book=?
                       WHERE game_id=? AND ply=?""",
                    (r.eval_cp, r.eval_mate, r.best_move_uci, r.best_move_san,
                     r.win_pct_before, r.win_pct_after, r.cp_loss, r.classification,
                     int(bool(r.is_book)), game_id, m.ply),
                )
            db.execute(
                """UPDATE games SET analysis_status='done', analyzed_at=?, engine_name=?,
                   engine_depth=?, white_accuracy=?, black_accuracy=?, analysis_error=NULL
                   WHERE id=?""",
                (int(time.time()), engine_name, depth, white_acc, black_acc, game_id),
            )


worker = AnalysisWorker()
