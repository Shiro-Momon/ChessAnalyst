import { CLASSIFICATION_META } from "@/lib/classification";

export function ClassificationBadge({ classification }: { classification: string | null }) {
  if (!classification) return null;
  const meta = CLASSIFICATION_META[classification];
  if (!meta) return null;
  return (
    <span
      title={meta.label}
      style={{ color: meta.color, fontWeight: 700, fontSize: "0.85em" }}
    >
      {meta.glyph}
    </span>
  );
}
