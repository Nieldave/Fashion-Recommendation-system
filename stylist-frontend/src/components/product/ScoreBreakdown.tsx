import type { ScoreBreakdownData } from "@/lib/types";

const LABELS: Record<keyof ScoreBreakdownData, string> = {
  body_shape: "Shape",
  skin_tone: "Tone",
  occasion: "Occasion",
  budget: "Budget",
  style: "Style",
};

interface Props {
  data: ScoreBreakdownData;
  size?: "sm" | "md";
  showLabels?: boolean;
}

// Signature: 5 short vertical bars — appears on every product card & chat rec.
export function ScoreBreakdown({ data, size = "sm", showLabels = false }: Props) {
  const keys = Object.keys(LABELS) as (keyof ScoreBreakdownData)[];
  const barH = size === "sm" ? 22 : 34;
  return (
    <div className="flex items-end gap-1.5" aria-label="Match breakdown">
      {keys.map(k => {
        const v = Math.max(0.05, Math.min(1, data[k]));
        return (
          <div key={k} className="flex flex-col items-center gap-1">
            <div
              className="w-1.5 rounded-full bg-line/60 overflow-hidden flex items-end"
              style={{ height: barH }}
            >
              <div
                className="w-full rounded-full"
                style={{ height: `${v * 100}%`, background: "var(--accent)" }}
              />
            </div>
            {showLabels && (
              <span className="eyebrow" style={{ fontSize: 9 }}>{LABELS[k]}</span>
            )}
          </div>
        );
      })}
    </div>
  );
}
