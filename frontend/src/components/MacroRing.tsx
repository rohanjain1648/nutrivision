import { motion } from "framer-motion";
import type { Totals, Goal } from "../types";

// Replaces the old free-floating 3D rings with something a person can
// actually read at a glance: one calorie progress ring (the headline
// number) plus a labeled protein bar underneath. Every color here maps
// to one specific quantity — nothing decorative.

const R = 82;
const CIRCUMFERENCE = 2 * Math.PI * R;

export default function MacroRing({ totals, goal }: { totals: Totals; goal: Goal }) {
  const calGoal = Math.max(1, goal.daily_calories);
  const pct = totals.calories / calGoal;
  const over = pct > 1;
  const clamped = Math.min(1, Math.max(0, pct));
  const offset = CIRCUMFERENCE * (1 - clamped);
  const ringColor = over ? "#c1666b" : "#e3a548";

  const proteinGoal = Math.max(1, goal.daily_protein);
  const proteinPct = Math.min(100, Math.round((totals.protein_g / proteinGoal) * 100));

  return (
    <div className="flex flex-col items-center">
      <div className="relative h-52 w-52">
        <svg viewBox="0 0 200 200" className="h-full w-full -rotate-90">
          <circle cx="100" cy="100" r={R} fill="none" stroke="#372f24" strokeWidth="14" />
          <motion.circle
            cx="100"
            cy="100"
            r={R}
            fill="none"
            stroke={ringColor}
            strokeWidth="14"
            strokeLinecap="round"
            strokeDasharray={CIRCUMFERENCE}
            initial={{ strokeDashoffset: CIRCUMFERENCE }}
            animate={{ strokeDashoffset: offset }}
            transition={{ duration: 0.9, ease: "easeOut" }}
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <div className="font-mono text-4xl font-semibold tabular text-paper">{totals.calories}</div>
          <div className="mt-0.5 font-mono text-[11px] uppercase tracking-widest text-paper/45">
            of {calGoal} kcal
          </div>
          <div className={`mt-1.5 text-xs font-medium ${over ? "text-rust" : "text-moss"}`}>
            {over ? `${Math.abs(goal.daily_calories - totals.calories)} over` : `${goal.daily_calories - totals.calories} left`}
          </div>
        </div>
      </div>

      <div className="mt-5 w-full">
        <div className="mb-1.5 flex items-baseline justify-between">
          <span className="flex items-center gap-1.5 text-xs font-medium text-paper/70">
            <span className="h-1.5 w-1.5 rounded-full bg-moss" />
            Protein
          </span>
          <span className="font-mono text-xs tabular text-paper/70">
            {totals.protein_g}g <span className="text-paper/40">/ {goal.daily_protein}g</span>
          </span>
        </div>
        <div className="h-1.5 w-full overflow-hidden rounded-full bg-panelhi">
          <motion.div
            className="h-full rounded-full bg-moss"
            initial={{ width: 0 }}
            animate={{ width: `${proteinPct}%` }}
            transition={{ duration: 0.7, ease: "easeOut", delay: 0.15 }}
          />
        </div>
      </div>
    </div>
  );
}
