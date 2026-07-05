# ─────────────────────────────────────────────────────────────
#  NutriVision Agent — Audio Backend (Unsloth / fine-tuned Gemma 4)
#
#  Ollama serves the vision + tool-calling path. Audio (voice meal
#  logs) is routed HERE, to the fine-tuned Gemma 4 model via Unsloth,
#  because Gemma's audio encoder isn't exposed through Ollama.
#
#  The model is loaded LAZILY (only when the first audio request
#  arrives) and cached. On a CPU-only machine it degrades gracefully
#  with a clear message instead of crashing — audio inference needs
#  a CUDA GPU (Colab T4, or a local NVIDIA card).
#
#  Output: a plain-text food list ("<food> — <servings> serving(s)")
#  that flows into the SAME autonomous tool-calling loop as vision.
# ─────────────────────────────────────────────────────────────

from __future__ import annotations
import os
import tempfile

ADAPTER_DIR = os.environ.get("NUTRIVISION_ADAPTER", "nutrivision_adapter")
BASE_MODEL = os.environ.get("NUTRIVISION_BASE", "unsloth/gemma-4-E4B-it")
MAX_SEQ_LEN = 2048
MAX_AUDIO_SECONDS = 30  # Gemma 4 E4B audio limit

AUDIO_PROMPT = (
    "This is a voice log of a meal. List each distinct food item mentioned and its quantity. "
    "Respond with ONLY one line per item in the form `<food name> — <servings> serving(s)`. "
    "No extra commentary."
)

_model = None
_processor = None
_load_error: str | None = None


def is_available() -> tuple[bool, str]:
    """Report whether the Unsloth audio path can run (needs CUDA + unsloth)."""
    import importlib.util
    if importlib.util.find_spec("unsloth") is None:
        return False, "unsloth not installed (pip install unsloth)"
    try:
        import torch
    except ImportError:
        return False, "torch not installed"
    except OSError as e:
        return False, f"torch installed but failed to load ({e})"
    if not torch.cuda.is_available():
        return False, "no CUDA GPU — audio inference needs a GPU (Colab T4 or local NVIDIA)"
    return True, "ready"


def _get_model():
    """Lazy-load the fine-tuned Gemma 4 vision/audio model via Unsloth."""
    global _model, _processor, _load_error
    if _model is not None:
        return _model, _processor
    if _load_error is not None:
        raise RuntimeError(_load_error)

    from pathlib import Path
    from unsloth import FastVisionModel

    model_path = ADAPTER_DIR if Path(ADAPTER_DIR).exists() else BASE_MODEL
    print(f"[audio] loading Gemma 4 (audio) from: {model_path}")
    _model, _processor = FastVisionModel.from_pretrained(
        model_name=model_path,
        max_seq_length=MAX_SEQ_LEN,
        load_in_4bit=True,
        device_map="cuda:0",
    )
    FastVisionModel.for_inference(_model)
    print("[audio] model loaded.")
    return _model, _processor


def _load_audio_array(path: str):
    """Resample any audio file to 16kHz mono float32 (Gemma 4 audio format)."""
    import numpy as np
    try:
        import librosa
        audio, _ = librosa.load(path, sr=16000, mono=True)
        return audio.astype(np.float32)
    except ImportError:
        import soundfile as sf
        audio, sr = sf.read(path)
        if audio.ndim > 1:
            audio = audio.mean(axis=1)
        if sr != 16000:
            ratio = 16000 / sr
            audio = np.interp(
                np.linspace(0, len(audio) - 1, int(len(audio) * ratio)),
                np.arange(len(audio)),
                audio,
            )
        return audio.astype(np.float32)


def transcribe_meal(audio_bytes: bytes, suffix: str = ".wav") -> str:
    """
    Run the fine-tuned Gemma 4 audio model on a voice meal log and return a
    food-list string. Raises RuntimeError with a clear message on CPU-only hosts.
    """
    ok, detail = is_available()
    if not ok:
        raise RuntimeError(f"Audio backend unavailable: {detail}")

    import numpy as np  # noqa: F401

    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(audio_bytes)
        tmp_path = tmp.name

    try:
        audio = _load_audio_array(tmp_path)
        max_samples = MAX_AUDIO_SECONDS * 16000
        if len(audio) > max_samples:
            audio = audio[:max_samples]

        model, processor = _get_model()
        content = [
            {"type": "audio", "audio": audio},  # audio FIRST (Gemma 4 requirement)
            {"type": "text", "text": AUDIO_PROMPT},
        ]
        messages = [{"role": "user", "content": content}]
        inputs = processor.apply_chat_template(
            messages,
            add_generation_prompt=True,
            tokenize=True,
            return_dict=True,
            return_tensors="pt",
        ).to("cuda")

        output_ids = model.generate(
            **inputs, max_new_tokens=256, use_cache=True,
            temperature=1.0, top_p=0.95, top_k=64, do_sample=True,
        )
        prompt_len = inputs["input_ids"].shape[1]
        new_tokens = output_ids[:, prompt_len:]
        text = processor.batch_decode(new_tokens, skip_special_tokens=True)[0]
        return text.strip()
    finally:
        try:
            os.remove(tmp_path)
        except OSError:
            pass
