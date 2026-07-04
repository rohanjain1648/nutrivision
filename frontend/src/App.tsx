import { useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import UploadPanel from "./components/UploadPanel";
import AgentTrace from "./components/AgentTrace";
import DailyDashboard from "./components/DailyDashboard";
import { getHealth, getSummary, runAgent, resetDay } from "./api";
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

  return (
    <div className="mx-auto max-w-6xl px-4 py-8">
      {/* Header */}
      <header className="mb-8 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-3xl font-extrabold tracking-tight text-emerald-50">
            🥗 NutriVision <span className="text-emerald-glow">Agent</span>
          </h1>
          <p className="mt-1 max-w-xl text-sm text-emerald-100/60">
            An offline, on-device nutrition coach. Gemma&nbsp;4 sees your plate and{" "}
            <span className="text-emerald-200">autonomously calls tools</span> to log, track, and coach —
            no cloud, fully private.
          </p>
        </div>
        <OfflineBadge health={health} />
      </header>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[1.4fr_1fr]">
        {/* Left: interaction + agent output */}
        <div className="space-y-6">
          <UploadPanel onSubmit={handleSubmit} busy={busy} audioEnabled={!!health?.audio_ok} />

          {error && (
            <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-sm text-amber-200">
              {error}
            </div>
          )}

          <AnimatePresence>
            {result?.reply && (
              <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                className="rounded-2xl border border-emerald-500/30 bg-gradient-to-br from-emerald-500/10 to-transparent p-5"
              >
                <div className="mb-2 flex items-center gap-2 text-xs font-semibold uppercase tracking-widest text-emerald-300/80">
                  <span>🤖 Coach says</span>
                </div>
                <p className="whitespace-pre-wrap leading-relaxed text-emerald-50">{result.reply}</p>
                {result.vision && (
                  <p className="mt-3 border-t border-emerald-500/10 pt-3 text-xs text-emerald-100/50">
                    👁️ Seen on your plate: {result.vision}
                  </p>
                )}
                {result.audio && (
                  <p className="mt-2 text-xs text-emerald-100/50">
                    🎤 Heard in your voice log: {result.audio}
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
            className="w-full rounded-xl border border-white/10 py-2 text-xs text-emerald-100/50 transition hover:border-emerald-glow hover:text-emerald-100"
          >
            Reset today (for demo)
          </button>
        </div>
      </div>

      <footer className="mt-10 border-t border-white/5 pt-4 text-center text-xs text-emerald-100/40">
        Powered by Gemma 4 · Ollama (on-device) · React Three Fiber · Built for the Open Innovation / Multimodal Track
      </footer>
    </div>
  );
}

function OfflineBadge({ health }: { health: HealthStatus | null }) {
  const ok = health?.ollama_ok;
  return (
    <div
      title={health?.detail ?? "checking…"}
      className={`flex items-center gap-2 rounded-full border px-4 py-2 text-xs font-medium ${
        ok
          ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-200"
          : "border-amber-500/30 bg-amber-500/10 text-amber-200"
      }`}
    >
      <span className={`h-2 w-2 rounded-full ${ok ? "bg-emerald-glow" : "bg-amber-400"}`} />
      {ok ? `On-device · ${health?.model}` : "Ollama offline"}
    </div>
  );
}
