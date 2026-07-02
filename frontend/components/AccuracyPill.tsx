export function AccuracyPill({ value }: { value: number | null }) {
  if (value == null) return <span className="dim">—</span>;
  const color =
    value >= 85 ? "var(--cls-best)" : value >= 70 ? "var(--cls-inaccuracy)" : "var(--cls-blunder)";
  return <span style={{ color, fontWeight: 600 }}>{value.toFixed(1)}%</span>;
}
