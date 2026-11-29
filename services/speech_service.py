import asyncio
import hashlib
import re
from pathlib import Path
from typing import Optional

import edge_tts
import speech_recognition as sr

BASE_DIR = Path(__file__).resolve().parent.parent
AUDIO_CACHE_DIR = BASE_DIR / "audio_cache"
AUDIO_CACHE_DIR.mkdir(parents=True, exist_ok=True)

TTS_VOICES = {
    "indian_female": {"voice": "en-IN-NeerjaNeural", "label": "Neerja (Indian English - Warm)"},
    "indian_male": {"voice": "en-IN-PrabhatNeural", "label": "Prabhat (Indian English - Clear)"},
    "us_female": {"voice": "en-US-AriaNeural", "label": "Aria (US English - Natural)"},
    "uk_female": {"voice": "en-GB-SoniaNeural", "label": "Sonia (UK English - Clear)"},
}


def compute_text_hash(text: str, voice_id: str = "indian_female") -> str:
    normalized = f"{voice_id}:{text.strip().lower()}"
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:24]


async def synthesize_speech_async(
    text: str,
    voice_id: str = "indian_female",
    rate: str = "-10%",
) -> dict:
    """
    Generate or return cached MP3 audio for `text` using Microsoft Edge Neural TTS.
    Uses a slightly slower default speaking rate (-10%) for A1/A2 learner clarity.
    """
    if voice_id not in TTS_VOICES:
        raise ValueError(f"Unknown voice_id '{voice_id}'. Available: {list(TTS_VOICES)}")

    text_hash = compute_text_hash(text, voice_id)
    rel_path = f"audio_cache/{text_hash}.mp3"
    out_file = BASE_DIR / rel_path
    cached = out_file.exists() and out_file.stat().st_size > 0

    if not cached:
        voice_name = TTS_VOICES[voice_id]["voice"]
        communicate = edge_tts.Communicate(text=text.strip(), voice=voice_name, rate=rate)
        await communicate.save(str(out_file))

    word_count = max(1, len(text.split()))
    est_seconds = round(word_count / 2.2, 2)
    return {
        "text_hash": text_hash,
        "voice_id": voice_id,
        "language": "en",
        "storage_path": rel_path,
        "cached": cached,
        "estimated_seconds": est_seconds,
    }


def synthesize_speech(text: str, voice_id: str = "indian_female", rate: str = "-10%") -> dict:
    """Synchronous wrapper for synthesize_speech_async."""
    return asyncio.run(synthesize_speech_async(text=text, voice_id=voice_id, rate=rate))


def transcribe_audio_file(audio_path: str | Path, language: str = "en-IN") -> dict:
    """
    Convert a spoken WAV/AIFF/FLAC audio clip into text using SpeechRecognition.
    For browser clients, Web Speech API (`SpeechRecognition`) can stream text directly
    and pass the transcript to `evaluate_spoken_attempt`.
    """
    recognizer = sr.Recognizer()
    path = Path(audio_path)
    if not path.exists():
        raise FileNotFoundError(f"Audio file not found: {path}")

    with sr.AudioFile(str(path)) as source:
        audio_data = recognizer.record(source)

    try:
        transcript = recognizer.recognize_google(audio_data, language=language)
        return {"ok": True, "transcript": transcript, "language": language}
    except sr.UnknownValueError:
        return {"ok": False, "transcript": "", "message": "Could not hear clearly—please speak a bit closer and try again."}
    except sr.RequestError as exc:
        return {"ok": False, "transcript": "", "message": f"Speech recognition service unavailable: {exc}"}


def evaluate_spoken_attempt(expected_text: str, transcribed_text: str) -> dict:
    """
    Gentle, keyword-based speaking feedback (no harsh scoring per adult_gentle policy).
    """
    norm = lambda s: set(re.findall(r"[a-z0-9']+", s.lower()))
    exp_words = norm(expected_text)
    got_words = norm(transcribed_text)

    if not exp_words:
        return {"matched_ratio": 1.0, "matched_words": [], "missed_words": [], "feedback": "Great effort!"}

    matched = sorted(exp_words & got_words)
    missed = sorted(exp_words - got_words)
    ratio = round(len(matched) / len(exp_words), 2)

    if ratio >= 0.8:
        msg = "Well done! Your pronunciation and key words came through very clearly."
    elif ratio >= 0.5:
        msg = f"Good start! Try repeating once more, paying gentle attention to: {', '.join(missed[:3])}."
    else:
        msg = "Nice try—listen to the slow voice once and repeat the key words calmly."

    return {
        "matched_ratio": ratio,
        "matched_words": matched,
        "missed_words": missed,
        "feedback": msg,
    }


def compute_cefr_level(correct_count: int, total_count: int) -> str:
    """Determine starting CEFR level (A1, A2, B1) from proficiency placement check."""
    if total_count <= 0:
        return "A1"
    pct = (correct_count / total_count) * 100
    if pct >= 80:
        return "B1"
    if pct >= 50:
        return "A2"
    return "A1"
