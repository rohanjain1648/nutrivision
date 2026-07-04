import { motion } from "framer-motion";
import type { TraceStep } from "../types";

// Renders the agent's autonomous reasoning: every tool Gemma chose to call,
// its arguments, and the result it got back. This is the "function calling"
// showcase that sets the entry apart.

const TOOL_META: Record<string, { icon: string; label: string }> = {
  vision: { icon: "👁️", label: "Vision-to-text" },
  audio: { icon: "🎤", label: "Audio-to-text" },
  lookup_nutrition: { icon: "🔎", label: "Look up nutrition" },
  log_meal: { icon: "📓", label: "Log meal" },
  get_daily_summary: { icon: "📊", label: "Daily summary" },
  check_goal_progress: { icon: "🎯", label: "Check goal" },
  suggest_next_meal: { icon: "🍽️", label: "Suggest meal" },
  set_user_goal: { icon: "⚙️", label: "Set goal" },
};

function summariseResult(tool: string, result: unknown): string {
  if (tool === "vision" || tool === "audio") return String(result);
  if (result && typeof result === "object") {
    const r = result as Record<string, unknown>;
    if (tool === "lookup_nutrition" && r.found)
      return `${r.food}: ${r.calories} kcal · ${r.protein_g}g protein`;
    if (tool === "log_meal") return `Logged ${(r.entry as any)?.food ?? ""}`;
    if (tool === "get_daily_summary") {
      const t = r.totals as any;
      return `${t?.calories ?? 0} kcal today · ${r.remaining_calories} left`;
    }
    if (tool === "check_goal_progress")
      return `${r.status} · ${r.calorie_pct_of_goal}% of calories`;
    if (tool === "suggest_next_meal") {
      const s = (r.suggestions as any[]) ?? [];
      return s.map((x) => x.food).join(", ") || "no suggestions";
    }
  }
  return JSON.stringify(result).slice(0, 80);
}

export default function AgentTrace({ trace }: { trace: TraceStep[] }) {
  if (!trace.length) return null;
  return (
    <div className="rounded-2xl border border-emerald-500/20 bg-panel/60 p-5">
      <div className="mb-4 flex items-center gap-2">
        <span className="h-2 w-2 animate-pulse rounded-full bg-emerald-glow" />
        <h3 className="text-sm font-semibold uppercase tracking-widest text-emerald-300/80">
          Agent reasoning · {trace.length} autonomous tool calls
        </h3>
      </div>
      <ol className="relative space-y-3 border-l border-emerald-500/20 pl-5">
        {trace.map((step, i) => {
          const meta = TOOL_META[step.tool] ?? { icon: "🔧", label: step.tool };
          return (
            <motion.li
              key={step.step}
              initial={{ opacity: 0, x: -8 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: i * 0.08 }}
              className="relative"
            >
              <span className="absolute -left-[27px] flex h-4 w-4 items-center justify-center rounded-full bg-emerald-500/20 text-[10px]">
                {step.step}
              </span>
              <div className="flex items-baseline gap-2">
                <span>{meta.icon}</span>
                <span className="font-medium text-emerald-100">{meta.label}</span>
                <code className="text-xs text-emerald-300/50">{step.tool}()</code>
              </div>
              <p className="mt-0.5 text-sm text-emerald-100/60">
                {summariseResult(step.tool, step.result)}
              </p>
            </motion.li>
          );
        })}
      </ol>
    </div>
  );
}
