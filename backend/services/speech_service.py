import asyncio
import hashlib
import re
from pathlib import Path
from typing import Optional

import edge_tts
import speech_recognition as sr

from services.locale_service import get_language_info, normalize_language_code
from services.sarvam_service import log_speech_usage, sarvam_tts_bytes
from services.tutor_engine_client import is_tutor_engine_enabled, tutor_engine_synthesize

BASE_DIR = Path(__file__).resolve().parent.parent
AUDIO_CACHE_DIR = BASE_DIR / "audio_cache"
AUDIO_CACHE_DIR.mkdir(parents=True, exist_ok=True)

TTS_VOICES = {
    "indian_female": {"voice": "en-IN-NeerjaNeural", "label": "Neerja (Indian English - Warm)"},
    "indian_male": {"voice": "en-IN-PrabhatNeural", "label": "Prabhat (Indian English - Clear)"},
    "us_female": {"voice": "en-US-AriaNeural", "label": "Aria (US English - Natural)"},
    "uk_female": {"voice": "en-GB-SoniaNeural", "label": "Sonia (UK English - Clear)"},
}


def compute_text_hash(text: str, voice_id: str = "indian_female", language_code: str = "en-IN") -> str:
    normalized = f"{language_code}:{voice_id}:{text.strip().lower()}"
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:24]


async def synthesize_speech_async(
    text: str,
    voice_id: str = "indian_female",
    rate: str = "-10%",
    language_code: str = "en-IN",
    provider: str = "auto",
) -> dict:
    """
    Generate or return cached audio for `text`.
    When `provider` is `'auto'` or `'sarvam'` and `SARVAM_API_KEY` is configured,
    uses Sarvam AI Bulbul TTS first (ideal for regional Indian languages & Indian English),
    then falls back cleanly to Microsoft Edge Neural TTS (`edge_tts`).
    """
    _, bcp_lang = normalize_language_code(language_code)
    lang_info = get_language_info(bcp_lang)

    if provider in ("auto", "sarvam"):
        try:
            sarvam_res = sarvam_tts_bytes(text=text, language_code=bcp_lang)
            if sarvam_res is not None:
                return sarvam_res
        except Exception:
            if provider == "sarvam":
                raise

    if provider == "tutor_engine" or (provider == "auto" and bcp_lang == "en-IN"):
        if is_tutor_engine_enabled():
            try:
                te_res = tutor_engine_synthesize(text=text)
                if te_res.get("mode") == "audio" and te_res.get("audio_url"):
                    word_count = max(1, len(text.split()))
                    est_seconds = round(word_count / 2.2, 2)
                    log_speech_usage(
                        tenant_id="00000000-0000-0000-0000-000000000001",
                        pack_id="adult_english",
                        speech_type="tts",
                        seconds=est_seconds,
                    )
                    audio_id = str(te_res["audio_url"]).rsplit("/", 1)[-1].split(".")[0]
                    return {
                        "text_hash": f"tutor_{audio_id}",
                        "voice_id": te_res.get("voice") or "kokoro",
                        "language": bcp_lang,
                        "storage_path": None,
                        "audio_url": te_res["audio_url"],
                        "cached": bool(te_res.get("cached")),
                        "provider": f"tutor_engine:{te_res.get('provider', 'kokoro')}",
                        "estimated_seconds": est_seconds,
                    }
            except Exception:
                if provider == "tutor_engine":
                    raise

    if bcp_lang != "en-IN":
        voice_name = lang_info.get("edge_tts_voice", "en-IN-NeerjaNeural")
        eff_voice_id = f"edge_{lang_info['short']}"
    else:
        if voice_id not in TTS_VOICES:
            raise ValueError(f"Unknown voice_id '{voice_id}'. Available: {list(TTS_VOICES)}")
        voice_name = TTS_VOICES[voice_id]["voice"]
        eff_voice_id = voice_id

    text_hash = compute_text_hash(text, eff_voice_id, bcp_lang)
    rel_path = f"audio_cache/{text_hash}.mp3"
    out_file = BASE_DIR / rel_path
    cached = out_file.exists() and out_file.stat().st_size > 0

    if not cached:
        communicate = edge_tts.Communicate(text=text.strip(), voice=voice_name, rate=rate)
        await communicate.save(str(out_file))

    word_count = max(1, len(text.split()))
    est_seconds = round(word_count / 2.2, 2)
    log_speech_usage(tenant_id="00000000-0000-0000-0000-000000000001", pack_id="adult_english", speech_type="tts", seconds=est_seconds)
    return {
        "text_hash": text_hash,
        "voice_id": eff_voice_id,
        "language": bcp_lang,
        "storage_path": rel_path,
        "cached": cached,
        "provider": "edge_tts",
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
