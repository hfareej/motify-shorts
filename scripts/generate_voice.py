"""
Generates the narration voice-over using Piper TTS — a free, open-source,
neural text-to-speech engine (https://github.com/OHF-voice/piper1-gpl).

Why Piper instead of a browser-specific API:
  - No API key, no account, no per-character cost.
  - Not tied to any one company's browser/service — it's just a Python
    package + a small voice model file, so it runs identically on GitHub
    Actions (Linux), your own Linux/Windows/Mac machine, anywhere.
  - Runs fully offline once the voice model is downloaded (cached locally).

The voice model (e.g. "en_US-amy-medium", a free natural-sounding English
voice) is downloaded once to ./models and reused on every run.

Usage: python generate_voice.py "Full caption text" output.wav [voice_name]
"""
import os
import subprocess
import sys

MODELS_DIR = os.path.join(os.path.dirname(__file__), "..", "models")
DEFAULT_VOICE = "en_US-amy-medium"


def ensure_model(voice_name: str) -> str:
    os.makedirs(MODELS_DIR, exist_ok=True)
    model_path = os.path.join(MODELS_DIR, f"{voice_name}.onnx")
    if not os.path.exists(model_path):
        subprocess.run(
            [sys.executable, "-m", "piper.download_voices", voice_name],
            cwd=MODELS_DIR,
            check=True,
        )
    return model_path


def generate(text: str, out_path: str, voice_name: str = DEFAULT_VOICE):
    model_path = ensure_model(voice_name)
    with open("/tmp/_tts_input.txt", "w", encoding="utf-8") as f:
        f.write(text)
    subprocess.run(
        [
            sys.executable, "-m", "piper",
            "-m", model_path,
            "-i", "/tmp/_tts_input.txt",
            "-f", out_path,
            "--length-scale", "1.05",  # slightly slower = clearer narration
        ],
        check=True,
    )


if __name__ == "__main__":
    text = sys.argv[1]
    out_path = sys.argv[2]
    voice_name = sys.argv[3] if len(sys.argv) > 3 else DEFAULT_VOICE
    generate(text, out_path, voice_name)
    print(f"Saved voice-over to {out_path} using voice={voice_name}")
