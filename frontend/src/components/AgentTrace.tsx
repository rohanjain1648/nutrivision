import { motion } from "framer-motion";
import type { TraceStep } from "../types";

// Renders the agent's autonomous reasoning: every tool Gemma chose to call,
// its arguments, and the result it got back. This is the "function calling"
// showcase that sets the entry apart.

const TOOL_META: Record<string, { label: string; dot: string }> = {
  vision: { label: "Vision-to-text", dot: "bg-amber" },
  audio: { label: "Audio-to-text", dot: "bg-amber" },
  lookup_nutrition: { label: "Look up nutrition", dot: "bg-moss" },
  log_meal: { label: "Log meal", dot: "bg-moss" },
  get_daily_summary: { label: "Daily summary", dot: "bg-slate" },
  check_goal_progress: { label: "Check goal", dot: "bg-slate" },
  suggest_next_meal: { label: "Suggest meal", dot: "bg-slate" },
  set_user_goal: { label: "Set goal", dot: "bg-slate" },
};

function summariseResult(tool: string, result: unknown): string {
  if (tool === "vision" || tool === "audio") return String(result);
  if (result && typeof result === "object") {
    const r = result as Record<string, unknown>;
    const reused = r.note ? " (reused — repeat call)" : "";
    if (tool === "lookup_nutrition") {
      const tag = r.estimated ? " (estimated)" : "";
      return `${r.food}: ${r.calories} kcal · ${r.protein_g}g protein${tag}${reused}`;
    }
    if (tool === "log_meal") {
      const entry = r.entry as any;
      const tag = entry?.estimated ? " (estimated)" : "";
      return `Logged ${entry?.food ?? ""}${tag}`;
    }
    if (tool === "get_daily_summary") {
      const t = r.totals as any;
      return `${t?.calories ?? 0} kcal today · ${r.remaining_calories} left${reused}`;
    }
    if (tool === "check_goal_progress")
      return `${r.status} · ${r.calorie_pct_of_goal}% of calories${reused}`;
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
    <div className="rounded-2xl border border-panelhi bg-panel/70 p-6 shadow-lift">
      <div className="mb-4 flex items-center gap-2">
        <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-amber" />
        <h3 className="font-mono text-[11px] font-semibold uppercase tracking-[0.18em] text-paper/50">
          Agent reasoning · {trace.length} autonomous tool calls
        </h3>
      </div>
      <ol className="relative space-y-4 border-l border-panelhi pl-5">
        {trace.map((step, i) => {
          const meta = TOOL_META[step.tool] ?? { label: step.tool, dot: "bg-paper/40" };
          return (
            <motion.li
              key={step.step}
              initial={{ opacity: 0, x: -8 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: i * 0.06 }}
              className="relative"
            >
              <span className={`absolute -left-[23px] top-1 h-2 w-2 rounded-full ${meta.dot}`} />
              <div className="flex items-baseline gap-2">
                <span className="text-sm font-medium text-paper">{meta.label}</span>
                <code className="font-mono text-[11px] text-paper/35">{step.tool}()</code>
              </div>
              <p className="mt-0.5 font-mono text-xs text-paper/55">
                {summariseResult(step.tool, step.result)}
              </p>
            </motion.li>
          );
        })}
      </ol>
    </div>
  );
}
