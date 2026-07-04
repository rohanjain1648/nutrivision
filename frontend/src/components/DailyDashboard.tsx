import MacroOrb from "./MacroOrb";
import type { DailySummary } from "../types";

function Bar({ label, value, goal, color }: { label: string; value: number; goal: number; color: string }) {
  const pct = Math.min(100, Math.round((value / Math.max(1, goal)) * 100));
  return (
    <div>
      <div className="mb-1 flex justify-between text-xs text-emerald-100/70">
        <span>{label}</span>
        <span>
          {value} / {goal}
        </span>
      </div>
      <div className="h-2 w-full overflow-hidden rounded-full bg-white/5">
        <div className="h-full rounded-full transition-all duration-700" style={{ width: `${pct}%`, background: color }} />
      </div>
    </div>
  );
}

export default function DailyDashboard({ summary }: { summary: DailySummary }) {
  const { totals, goal } = summary;
  const over = summary.remaining_calories < 0;

  return (
    <div className="rounded-2xl border border-emerald-500/20 bg-panel/60 p-5">
      <div className="mb-3 flex items-center justify-between">
        <h3 className="text-sm font-semibold uppercase tracking-widest text-emerald-300/80">Today</h3>
        <span className="text-xs text-emerald-100/50">{summary.meals_logged} meals</span>
      </div>

      <div className="h-44">
        <MacroOrb totals={totals} />
      </div>

      <div className="my-3 text-center">
        <div className="text-3xl font-extrabold text-emerald-100">{totals.calories}</div>
        <div className="text-xs uppercase tracking-widest text-emerald-100/50">
          kcal ·{" "}
          <span className={over ? "text-amber-400" : "text-emerald-glow"}>
            {over ? `${Math.abs(summary.remaining_calories)} over` : `${summary.remaining_calories} left`}
          </span>
        </div>
      </div>

      <div className="space-y-3">
        <Bar label="Calories" value={totals.calories} goal={goal.daily_calories} color="#34d399" />
        <Bar label="Protein (g)" value={totals.protein_g} goal={goal.daily_protein} color="#38bdf8" />
        <div className="grid grid-cols-3 gap-2 pt-1 text-center text-xs text-emerald-100/70">
          <div className="rounded-lg bg-white/5 py-2">
            <div className="font-semibold text-emerald-100">{totals.carbs_g}g</div>
            carbs
          </div>
          <div className="rounded-lg bg-white/5 py-2">
            <div className="font-semibold text-emerald-100">{totals.fat_g}g</div>
            fat
          </div>
          <div className="rounded-lg bg-white/5 py-2">
            <div className="font-semibold text-emerald-100">{totals.fiber_g}g</div>
            fiber
          </div>
        </div>
      </div>
    </div>
  );
}
