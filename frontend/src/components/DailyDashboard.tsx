import MacroRing from "./MacroRing";
import type { DailySummary } from "../types";

const SECONDARY_MACROS: Array<{ key: "carbs_g" | "fat_g" | "fiber_g"; label: string; dot: string }> = [
  { key: "carbs_g", label: "Carbs", dot: "bg-amber" },
  { key: "fat_g", label: "Fat", dot: "bg-slate" },
  { key: "fiber_g", label: "Fiber", dot: "bg-moss" },
];

export default function DailyDashboard({ summary }: { summary: DailySummary }) {
  const { totals, goal } = summary;

  return (
    <div className="rounded-2xl border border-panelhi bg-panel/70 p-6 shadow-lift">
      <div className="mb-5 flex items-center justify-between">
        <h3 className="font-mono text-[11px] font-semibold uppercase tracking-[0.18em] text-paper/50">Today</h3>
        <span className="font-mono text-[11px] text-paper/40">{summary.meals_logged} meals logged</span>
      </div>

      <MacroRing totals={totals} goal={goal} />

      <div className="mt-6 grid grid-cols-3 gap-2.5">
        {SECONDARY_MACROS.map(({ key, label, dot }) => (
          <div key={key} className="rounded-xl border border-panelhi bg-ink/40 px-3 py-3 text-center">
            <div className="font-mono text-lg font-semibold tabular text-paper">{totals[key]}g</div>
            <div className="mt-1 flex items-center justify-center gap-1.5 text-[11px] text-paper/50">
              <span className={`h-1.5 w-1.5 rounded-full ${dot}`} />
              {label}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
