import { useRef, useState } from "react";

interface Props {
  onSubmit: (text: string, image: File | null, audio: Blob | null) => void;
  busy: boolean;
  audioEnabled: boolean;
  diet: string;
  onDietChange: (diet: string) => void;
}

const QUICK_PROMPTS = [
  "Log this meal and tell me how I'm doing today.",
  "What should I eat next to hit my protein goal?",
  "I had two chapatis and a bowl of dal for lunch.",
  "How many calories do I have left today?",
];

export default function UploadPanel({ onSubmit, busy, audioEnabled, diet, onDietChange }: Props) {
  const [text, setText] = useState("");
  const [image, setImage] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [audio, setAudio] = useState<Blob | null>(null);
  const [recording, setRecording] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);
  const recRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<BlobPart[]>([]);

  function pickImage(f: File | null) {
    setImage(f);
    setPreview(f ? URL.createObjectURL(f) : null);
  }

  async function toggleRecord() {
    if (recording) {
      recRef.current?.stop();
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const rec = new MediaRecorder(stream);
      chunksRef.current = [];
      rec.ondataavailable = (e) => chunksRef.current.push(e.data);
      rec.onstop = () => {
        setAudio(new Blob(chunksRef.current, { type: "audio/webm" }));
        stream.getTracks().forEach((t) => t.stop());
        setRecording(false);
      };
      recRef.current = rec;
      rec.start();
      setRecording(true);
    } catch {
      alert("Microphone access denied or unavailable.");
    }
  }

  function submit() {
    if (busy || (!text.trim() && !image && !audio)) return;
    onSubmit(text.trim(), image, audio);
    setText("");
    setAudio(null);
  }

  return (
    <div className="rounded-2xl border border-panelhi bg-panel/70 p-6 shadow-lift">
      <h3 className="mb-4 font-mono text-[11px] font-semibold uppercase tracking-[0.18em] text-paper/50">
        Snap · Speak · Describe your meal
      </h3>

      <div className="flex gap-4">
        {/* Image drop / preview */}
        <button
          onClick={() => fileRef.current?.click()}
          className="group relative flex h-28 w-28 shrink-0 items-center justify-center overflow-hidden rounded-xl border border-dashed border-panelhi bg-ink/50 transition hover:border-amber/60"
        >
          {preview ? (
            <img src={preview} alt="meal" className="h-full w-full object-cover" />
          ) : (
            <span className="text-center text-xs leading-relaxed text-paper/40">
              add
              <br />
              photo
            </span>
          )}
          <input
            ref={fileRef}
            type="file"
            accept="image/*"
            className="hidden"
            onChange={(e) => pickImage(e.target.files?.[0] ?? null)}
          />
        </button>

        {/* Text input */}
        <div className="flex-1">
          <textarea
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) submit();
            }}
            placeholder="e.g. I had a slice of pizza and a salad…"
            rows={3}
            className="w-full resize-none rounded-xl border border-panelhi bg-ink/50 p-3 text-sm text-paper outline-none placeholder:text-paper/30 focus:border-amber/60"
          />
        </div>
      </div>

      {/* Voice log */}
      <div className="mt-3 flex items-center gap-3">
        <button
          onClick={toggleRecord}
          disabled={!audioEnabled}
          title={audioEnabled ? "Record a voice meal log" : "Audio backend offline (needs a GPU)"}
          className={`flex items-center gap-2 rounded-full border px-4 py-1.5 text-xs font-medium transition disabled:cursor-not-allowed disabled:opacity-40 ${
            recording
              ? "border-rust/50 bg-rust/10 text-rust"
              : "border-panelhi text-paper/60 hover:border-moss/60 hover:text-paper"
          }`}
        >
          <span className={`h-2 w-2 rounded-full ${recording ? "animate-pulse bg-rust" : "bg-moss"}`} />
          {recording ? "Stop recording" : "Voice log"}
        </button>
        {audio && !recording && <span className="text-xs text-moss">✓ voice log ready</span>}
      </div>

      {/* Diet preference — filters what suggest_next_meal recommends */}
      <div className="mt-4 flex items-center gap-2">
        <span className="font-mono text-[11px] uppercase tracking-[0.14em] text-paper/40">Diet</span>
        {[
          { label: "Non-Veg", value: "non_vegetarian" },
          { label: "Veg", value: "vegetarian" },
        ].map((opt) => (
          <button
            key={opt.value}
            onClick={() => onDietChange(opt.value)}
            className={`rounded-full border px-3 py-1 text-xs font-medium transition ${
              diet === opt.value
                ? "border-amber/60 bg-amber/10 text-amber"
                : "border-panelhi text-paper/60 hover:border-moss/50 hover:text-paper"
            }`}
          >
            {opt.label}
          </button>
        ))}
      </div>

      <div className="mt-4 flex flex-wrap gap-2">
        {QUICK_PROMPTS.map((p) => (
          <button
            key={p}
            onClick={() => setText(p)}
            className="rounded-full border border-panelhi px-3 py-1 text-xs text-paper/60 transition hover:border-moss/50 hover:text-paper"
          >
            {p}
          </button>
        ))}
      </div>

      <button
        onClick={submit}
        disabled={busy || (!text.trim() && !image && !audio)}
        className="mt-5 w-full rounded-xl bg-amber py-3 font-display text-base font-semibold text-ink shadow-glow transition hover:bg-amber-dim disabled:cursor-not-allowed disabled:opacity-40"
      >
        {busy ? "Agent is thinking…" : "Analyze with NutriVision Agent"}
      </button>
    </div>
  );
}
