"use client";

import { useCallback, useEffect, useState } from "react";
import { ReviewBoard } from "./Board/ReviewBoard";
import { EvalBar } from "./EvalBar";
import { EvalGraph } from "./EvalGraph";
import { MoveList } from "./MoveList";
import { CLASSIFICATION_META, evalLabel } from "@/lib/classification";
import type { Move } from "@/lib/types";

interface Props {
  moves: Move[];
  orientation?: "white" | "black";
  analyzed: boolean;
}

export function GameReview({ moves, orientation = "white", analyzed }: Props) {
  const [ply, setPly] = useState(0);
  const [flipped, setFlipped] = useState(orientation === "black");
  const maxPly = moves.length;

  const goTo = useCallback(
    (p: number) => setPly(Math.max(0, Math.min(maxPly, p))),
    [maxPly]
  );

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.target instanceof HTMLInputElement || e.target instanceof HTMLTextAreaElement) return;
      if (e.key === "ArrowLeft") { e.preventDefault(); goTo(ply - 1); }
      else if (e.key === "ArrowRight") { e.preventDefault(); goTo(ply + 1); }
      else if (e.key === "Home") { e.preventDefault(); goTo(0); }
      else if (e.key === "End") { e.preventDefault(); goTo(maxPly); }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [ply, maxPly, goTo]);

  const current = ply > 0 ? moves[ply - 1] : null;
  const meta = current?.classification ? CLASSIFICATION_META[current.classification] : null;

  return (
    <div className="review-layout">
      <div>
        <div className="board-wrap">
          {analyzed && <EvalBar moves={moves} currentPly={ply} orientation={flipped ? "black" : "white"} />}
          <div className="board-area">
            <ReviewBoard
              moves={moves}
              currentPly={ply}
              orientation={flipped ? "black" : "white"}
              showBestMove={analyzed}
            />
          </div>
        </div>
        {analyzed && (
          <div style={{ marginTop: 10 }}>
            <EvalGraph moves={moves} currentPly={ply} onSelectPly={goTo} />
          </div>
        )}
      </div>

      <div className="panel" style={{ display: "flex", flexDirection: "column", gap: 10 }}>
        <div style={{ display: "flex", gap: 6 }}>
          <button className="btn btn-secondary" onClick={() => goTo(0)} title="Start (Home)">⏮</button>
          <button className="btn btn-secondary" onClick={() => goTo(ply - 1)} title="Previous (←)">◀</button>
          <button className="btn btn-secondary" onClick={() => goTo(ply + 1)} title="Next (→)">▶</button>
          <button className="btn btn-secondary" onClick={() => goTo(maxPly)} title="End (End)">⏭</button>
          <span className="nav-spacer" />
          <button className="btn btn-secondary" onClick={() => setFlipped(!flipped)} title="Flip board">
            ⇅
          </button>
        </div>

        <div style={{ minHeight: 48 }}>
          {current ? (
            <>
              <strong>
                {current.move_number}.{current.side === "black" ? ".." : ""} {current.san}
              </strong>{" "}
              {meta && <span style={{ color: meta.color, fontWeight: 600 }}>{meta.label}</span>}
              {analyzed && (
                <div className="dim" style={{ fontSize: 13 }}>
                  eval {evalLabel(current.eval_cp, current.eval_mate)}
                  {current.best_move_san &&
                    current.classification &&
                    !["Best", "Book"].includes(current.classification) && (
                      <> · best was <strong>{current.best_move_san}</strong></>
                    )}
                  {current.clock_seconds != null && (
                    <> · clock {Math.floor(current.clock_seconds / 60)}:{String(Math.floor(current.clock_seconds % 60)).padStart(2, "0")}</>
                  )}
                </div>
              )}
            </>
          ) : (
            <span className="dim">Starting position — use ← → to step through the game.</span>
          )}
        </div>

        <MoveList moves={moves} currentPly={ply} onSelectPly={goTo} />
      </div>
    </div>
  );
}
