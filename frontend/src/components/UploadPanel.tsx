import { useRef, useState } from "react";

interface Props {
  onSubmit: (text: string, image: File | null, audio: Blob | null) => void;
  busy: boolean;
  audioEnabled: boolean;
}

const QUICK_PROMPTS = [
  "Log this meal and tell me how I'm doing today.",
  "What should I eat next to hit my protein goal?",
  "I had two chapatis and a bowl of dal for lunch.",
  "How many calories do I have left today?",
];

export default function UploadPanel({ onSubmit, busy, audioEnabled }: Props) {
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
    <div className="rounded-2xl border border-emerald-500/20 bg-panel/60 p-5">
      <h3 className="mb-3 text-sm font-semibold uppercase tracking-widest text-emerald-300/80">
        Snap · Speak · Describe your meal
      </h3>

      <div className="flex gap-4">
        {/* Image drop / preview */}
        <button
          onClick={() => fileRef.current?.click()}
          className="group relative flex h-28 w-28 shrink-0 items-center justify-center overflow-hidden rounded-xl border border-dashed border-emerald-500/30 bg-black/20 transition hover:border-emerald-glow"
        >
          {preview ? (
            <img src={preview} alt="meal" className="h-full w-full object-cover" />
          ) : (
            <span className="text-center text-xs text-emerald-100/50">
              📸<br />add photo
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
            className="w-full resize-none rounded-xl border border-white/10 bg-black/20 p-3 text-sm text-emerald-50 outline-none placeholder:text-emerald-100/30 focus:border-emerald-glow"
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
              ? "border-red-500/40 bg-red-500/10 text-red-200"
              : "border-emerald-500/20 text-emerald-100/70 hover:border-emerald-glow"
          }`}
        >
          <span className={`h-2 w-2 rounded-full ${recording ? "animate-pulse bg-red-400" : "bg-emerald-glow"}`} />
          {recording ? "Stop recording" : "🎤 Voice log"}
        </button>
        {audio && !recording && <span className="text-xs text-emerald-glow">✓ voice log ready</span>}
        {!audioEnabled && <span className="text-xs text-amber-300/70">audio needs GPU backend</span>}
      </div>

      <div className="mt-3 flex flex-wrap gap-2">
        {QUICK_PROMPTS.map((p) => (
          <button
            key={p}
            onClick={() => setText(p)}
            className="rounded-full border border-emerald-500/20 px-3 py-1 text-xs text-emerald-100/70 transition hover:border-emerald-glow hover:text-emerald-100"
          >
            {p}
          </button>
        ))}
      </div>

      <button
        onClick={submit}
        disabled={busy || (!text.trim() && !image && !audio)}
        className="mt-4 w-full rounded-xl bg-emerald-500 py-3 font-semibold text-emerald-950 shadow-glow transition hover:bg-emerald-400 disabled:cursor-not-allowed disabled:opacity-40"
      >
        {busy ? "Agent is thinking…" : "Analyze with NutriVision Agent"}
      </button>
    </div>
  );
}
