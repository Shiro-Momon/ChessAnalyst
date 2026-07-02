"use client";

import { useEffect, useRef } from "react";
import { ClassificationBadge } from "./ClassificationBadge";
import type { Move } from "@/lib/types";

interface Props {
  moves: Move[];
  currentPly: number;
  onSelectPly: (ply: number) => void;
}

export function MoveList({ moves, currentPly, onSelectPly }: Props) {
  const activeRef = useRef<HTMLButtonElement | null>(null);

  useEffect(() => {
    activeRef.current?.scrollIntoView({ block: "nearest" });
  }, [currentPly]);

  const rows: { num: number; white?: Move; black?: Move }[] = [];
  for (const m of moves) {
    if (m.side === "white") {
      rows.push({ num: m.move_number, white: m });
    } else {
      const last = rows[rows.length - 1];
      if (last && last.num === m.move_number && !last.black) last.black = m;
      else rows.push({ num: m.move_number, black: m });
    }
  }

  const cell = (m?: Move) =>
    m ? (
      <button
        ref={m.ply === currentPly ? activeRef : undefined}
        className={`move-cell${m.ply === currentPly ? " active" : ""}`}
        onClick={() => onSelectPly(m.ply)}
      >
        {m.san} <ClassificationBadge classification={m.classification} />
      </button>
    ) : (
      <span />
    );

  return (
    <div className="movelist">
      {rows.map((r, i) => (
        <div className="movelist-row" key={i}>
          <span className="movelist-num">{r.num}.</span>
          {cell(r.white)}
          {cell(r.black)}
        </div>
      ))}
    </div>
  );
}
