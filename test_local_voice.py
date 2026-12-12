
import torch
import torchaudio
import time
from pathlib import Path
from chatterbox.mtl_tts import ChatterboxMultilingualTTS

BASE_DIR = Path(__file__).resolve().parent

REFERENCE = BASE_DIR / "voice_assets" / "reference_voice.wav"
OUTPUT = BASE_DIR / "voice_assets" / "first_custom_voice.wav"

if not REFERENCE.exists():
    raise FileNotFoundError("Reference voice not found!")

device = "cuda" if torch.cuda.is_available() else "cpu"

print("[SYSTEM] Device:", device)
print("[MODEL] Loading Chatterbox Multilingual...")

model = ChatterboxMultilingualTTS.from_pretrained(
    device=device
)

print("[MODEL] Loaded successfully!")

text = (
    "अरे भाई, क्या हाल है? "
    "आज अपनी वीडियो तैयार है। "
    "चल, कुछ बड़ा करते हैं।"
)

print("[VOICE] Generating your custom voice...")

start = time.perf_counter()

wav = model.generate(
    text,
    language_id="hi",
    audio_prompt_path=str(REFERENCE),
    exaggeration=0.25,
    cfg_weight=0.65,
    temperature=0.4
)

torchaudio.save(
    str(OUTPUT),
    wav.cpu(),
    model.sr
)

elapsed = time.perf_counter() - start

print("[SUCCESS] Voice generated!")
print("[TIME]", round(elapsed, 2), "seconds")
print("[FILE]", OUTPUT)

if device == "cuda":
    print(
        "[GPU] Peak allocated VRAM:",
        round(torch.cuda.max_memory_allocated() / 1024**3, 2),
        "GB"
    )
