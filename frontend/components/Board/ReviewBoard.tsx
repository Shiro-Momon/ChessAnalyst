"use client";

import { Chessboard } from "react-chessboard";
import type { Move } from "@/lib/types";

const START_FEN = "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";

interface Props {
  moves: Move[];
  currentPly: number; // 0 = starting position, N = after move N
  orientation: "white" | "black";
  showBestMove: boolean;
}

export function ReviewBoard({ moves, currentPly, orientation, showBestMove }: Props) {
  const position =
    currentPly === 0 ? (moves[0]?.fen_before ?? START_FEN) : moves[currentPly - 1].fen_after;

  const arrows: { startSquare: string; endSquare: string; color: string }[] = [];
  // suggest the engine's best move for the *next* move from this position
  const next = moves[currentPly];
  if (showBestMove && next?.best_move_uci && next.best_move_uci.length >= 4) {
    arrows.push({
      startSquare: next.best_move_uci.slice(0, 2),
      endSquare: next.best_move_uci.slice(2, 4),
      color: "#81b64c",
    });
  }

  // highlight the move just played
  const squareStyles: Record<string, React.CSSProperties> = {};
  if (currentPly > 0) {
    const played = moves[currentPly - 1].uci;
    const highlight = { backgroundColor: "rgba(240, 193, 92, 0.35)" };
    squareStyles[played.slice(0, 2)] = highlight;
    squareStyles[played.slice(2, 4)] = highlight;
  }

  return (
    <Chessboard
      options={{
        position,
        boardOrientation: orientation,
        allowDragging: false,
        arrows,
        squareStyles,
        animationDurationInMs: 150,
        darkSquareStyle: { backgroundColor: "#769656" },
        lightSquareStyle: { backgroundColor: "#eeeed2" },
        boardStyle: { borderRadius: 6, overflow: "hidden" },
      }}
    />
  );
}
