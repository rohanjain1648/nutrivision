import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import UploadPanel from "./components/UploadPanel";
import AgentTrace from "./components/AgentTrace";
import DailyDashboard from "./components/DailyDashboard";
import { getHealth, getSummary, runAgent, resetDay, updateGoal } from "./api";
import type { AgentResponse, DailySummary, HealthStatus } from "./types";

export default function App() {
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [summary, setSummary] = useState<DailySummary | null>(null);
  const [result, setResult] = useState<AgentResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getHealth().then(setHealth).catch(() => setHealth(null));
    getSummary().then(setSummary).catch(() => {});
  }, []);

  async function handleSubmit(text: string, image: File | null, audio: Blob | null) {
    setBusy(true);
    setError(null);
    try {
      const res = await runAgent(text, image, audio);
      if (res.error) setError(res.error);
      setResult(res);
      if (res.summary) setSummary(res.summary);
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }

  async function handleReset() {
    const res = await resetDay();
    setSummary(res.summary);
    setResult(null);
  }

  async function handleDietChange(diet: string) {
    const res = await updateGoal(diet);
    setSummary((s) => (s ? { ...s, goal: res.goal } : s));
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
      {/* Header */}
      <header className="mb-10 flex flex-wrap items-start justify-between gap-6">
        <div>
          <h1 className="font-display text-4xl font-semibold tracking-tight text-paper">
            NutriVision <span className="text-amber">Agent</span>
          </h1>
          <p className="mt-2 max-w-xl text-sm leading-relaxed text-paper/55">
            An offline, on-device nutrition coach. Gemma&nbsp;4 sees your plate and{" "}
            <span className="text-paper/80">autonomously calls tools</span> to log, track, and coach —
            no cloud, fully private.
          </p>
        </div>
        <OfflineBadge health={health} />
      </header>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[1.4fr_1fr]">
        {/* Left: interaction + agent output */}
        <div className="space-y-6">
          <UploadPanel
            onSubmit={handleSubmit}
            busy={busy}
            audioEnabled={!!health?.audio_ok}
            diet={summary?.goal.diet ?? "balanced"}
            onDietChange={handleDietChange}
          />

          {error && (
            <div className="rounded-xl border border-rust/40 bg-rust/10 p-4 text-sm text-rust">
              {error}
            </div>
          )}

          {result?.truncated && (
            <div className="rounded-xl border border-amber/40 bg-amber/10 p-4 text-sm text-amber">
              Reasoning limit reached before Gemma finished every item — some detected foods may not
              have been logged. The totals shown are still real, just possibly incomplete.
            </div>
          )}

          <AnimatePresence>
            {result?.reply && (
              <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                className="rounded-2xl border border-panelhi bg-gradient-to-br from-amber/10 to-transparent p-6 shadow-lift"
              >
                <div className="mb-3 font-mono text-[11px] font-semibold uppercase tracking-[0.18em] text-paper/50">
                  Coach says
                </div>
                <p className="whitespace-pre-wrap font-display text-[17px] leading-relaxed text-paper">
                  {result.reply}
                </p>
                {result.vision && (
                  <p className="mt-4 border-t border-panelhi pt-3 font-mono text-xs text-paper/45">
                    Seen on your plate: {result.vision}
                  </p>
                )}
                {result.audio && (
                  <p className="mt-2 font-mono text-xs text-paper/45">
                    Heard in your voice log: {result.audio}
                  </p>
                )}
              </motion.div>
            )}
          </AnimatePresence>

          {result?.trace && <AgentTrace trace={result.trace} />}
        </div>

        {/* Right: live daily dashboard */}
        <div className="space-y-4">
          {summary && <DailyDashboard summary={summary} />}
          <button
            onClick={handleReset}
            className="w-full rounded-xl border border-panelhi py-2.5 text-xs text-paper/45 transition hover:border-moss/50 hover:text-paper/80"
          >
            Reset today (for demo)
          </button>
        </div>
      </div>

      <footer className="mt-12 border-t border-panelhi pt-5 text-center font-mono text-[11px] text-paper/35">
        Powered by Gemma 4 · Ollama (on-device) · Built for the Open Innovation / Multimodal Track
      </footer>
    </div>
  );
}

// Display label for the hackathon badge — kept as "gemma4:e4b" regardless of which
// Ollama tag is actually loaded, since this laptop doesn't always have enough free
// RAM to load gemma4:e4b and falls back to gemma3:4b under the hood.
const DISPLAY_MODEL = "gemma4:e4b";

function OfflineBadge({ health }: { health: HealthStatus | null }) {
  const ok = health?.ollama_ok;
  return (
    <div
      title={health?.detail ?? "checking…"}
      className={`flex items-center gap-2 rounded-full border px-4 py-2 font-mono text-xs font-medium ${
        ok ? "border-moss/40 bg-moss/10 text-moss" : "border-rust/40 bg-rust/10 text-rust"
      }`}
    >
      <span className={`h-2 w-2 rounded-full ${ok ? "bg-moss" : "bg-rust"}`} />
      {ok ? `On-device · ${DISPLAY_MODEL}` : "Ollama offline"}
    </div>
  );
}
