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
import base64
import os
import random
import re
import subprocess
import sys
import time
import wave

import requests

TTS_MODEL = os.environ.get("GEMINI_TTS_MODEL", "gemini-3.8-flash-tts")
TTS_VOICES = ["Charon", "Orus", "Fenrir", "Algenib"]  # deep, warm male voices
MOOD_VOICES = {"energetic": ["Fenrir", "Orus", "Algenib"], "sad": ["Charon"], "calm": ["Charon", "Orus"]}
STYLES = {
    "energetic": ("Speak like a fired-up, powerful motivational speaker: confident, intense, "
                  "driven, building energy and conviction, punchy emphasis on key words, "
                  "brisk pace with short dramatic pauses. Say: "),
    "sad": ("Speak softly and slowly, in a gentle, heavy-hearted, melancholic, intimate tone, "
            "like comforting someone after heartbreak; lower volume, longer pauses, "
            "a slight tremor of emotion. Say: "),
    "calm": ("Speak as a warm, calm, deeply inspiring storyteller with real emotion, natural "
             "pacing and meaningful pauses, emphasising the key words. Say: "),
}


def gemini_tts(text: str, out_path: str, mood: str = "energetic") -> bool:
    key = os.environ.get("GEMINI_API_KEY", "").split()
    if not key:
        return False
    key = key[-1]
    text = re.sub(r"\*+", "", text)
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{TTS_MODEL}:generateContent?key={key}"
    body = {
        "contents": [{"parts": [{"text": STYLES.get(mood, STYLES["energetic"]) + text}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": random.choice(MOOD_VOICES.get(mood, TTS_VOICES))}}},
        },
    }
    for attempt in range(3):
        try:
            r = requests.post(url, json=body, timeout=180)
            r.raise_for_status()
            part = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
            data = base64.b64decode(part["data"])
            if data[:4] == b"RIFF":
                open(out_path, "wb").write(data)
            else:  # raw 24kHz 16-bit mono PCM
                with wave.open(out_path, "wb") as wf:
                    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(24000)
                    wf.writeframes(data)
            return True
        except Exception as e:  # noqa
            print(f"Gemini TTS attempt {attempt+1} failed: {e}")
            time.sleep(5 * (attempt + 1))
    return False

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
    mood = sys.argv[4] if len(sys.argv) > 4 else "energetic"
    if gemini_tts(text, out_path, mood):
        print(f"Saved expressive Gemini voice-over to {out_path}")
        sys.exit(0)
    print("Falling back to Piper")
    generate(text, out_path, voice_name)
    print(f"Saved voice-over to {out_path} using voice={voice_name}")
