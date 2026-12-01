"""Sarvam AI Integration Service (Bulbul TTS, Saaras STT, Mayura Translate, Sarvam Chat).

All calls check for `SARVAM_API_KEY`, enforce per-learner limits & caching via DB,
log AI/speech usage, and fall back gracefully when offline or unconfigured.
"""
from __future__ import annotations

import base64
import hashlib
import time
from pathlib import Path
from typing import Any

import requests

from config.loader import get_settings, resolve_secret
from services.ai_gateway import (
    DEFAULT_TENANT_ID,
    _get_cached_value,
    _save_cached_value,
    call_active_llm,
    check_and_increment_limit,
    check_output_safety,
    log_ai_usage,
    looks_suspicious,
    make_cache_key,
)
from services.db import get_db_connection
from services.locale_service import get_language_info, normalize_language_code

BASE_DIR = Path(__file__).resolve().parent.parent
AUDIO_CACHE_DIR = BASE_DIR / "audio_cache"
AUDIO_CACHE_DIR.mkdir(parents=True, exist_ok=True)


def get_sarvam_api_key() -> str | None:
    settings = get_settings()
    key = resolve_secret(settings.sarvam.api_key_env)
    if not key or key.startswith("your_"):
        return None
    return key.strip()


def sarvam_status() -> dict[str, Any]:
    settings = get_settings()
    configured = bool(get_sarvam_api_key())
    return {
        "configured": configured,
        "base_url": settings.sarvam.base_url,
        "tts_model": settings.sarvam.tts_model,
        "stt_model": settings.sarvam.stt_model,
        "translate_model": settings.sarvam.translate_model,
        "chat_model": settings.sarvam.chat_model,
        "mode": "live_sarvam_api" if configured else "offline_fallback",
    }


def log_speech_usage(
    *,
    tenant_id: str,
    pack_id: str,
    speech_type: str,
    seconds: float,
    cost: float = 0.0,
) -> None:
    try:
        with get_db_connection() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO speech_usage_logs (tenant_id, pack_id, speech_type, seconds, cost)
                VALUES (%s::uuid, %s, %s, %s, %s);
                """,
                (tenant_id or DEFAULT_TENANT_ID, pack_id, speech_type, round(max(0.1, seconds), 2), cost),
            )
            conn.commit()
    except Exception:
        pass


def sarvam_translate(
    *,
    text: str,
    target_language: str,
    source_language: str = "en-IN",
    tenant_id: str = DEFAULT_TENANT_ID,
    user_id: str | None = None,
    pack_id: str = "adult_english",
    mode: str = "formal",
) -> dict[str, Any]:
    """Translate text via Sarvam AI `/translate` with DB caching and graceful fallback."""
    clean_text = (text or "").strip()
    if not clean_text:
        return {"translated_text": "", "source_language": source_language, "target_language": target_language, "provider": "none"}

    _, src_bcp = normalize_language_code(source_language)
    _, tgt_bcp = normalize_language_code(target_language)
    if src_bcp == tgt_bcp:
        return {
            "translated_text": clean_text,
            "source_language": src_bcp,
            "target_language": tgt_bcp,
            "provider": "passthrough",
            "cached": False,
        }

    if looks_suspicious(clean_text):
        return {
            "translated_text": clean_text,
            "source_language": src_bcp,
            "target_language": tgt_bcp,
            "provider": "safety_guard",
            "cached": False,
        }

    cache_key = make_cache_key("sarvam_translate", "v1", {"text": clean_text, "src": src_bcp, "tgt": tgt_bcp, "mode": mode})
    cached = _get_cached_value(cache_key)
    if cached and cached.get("translated_text"):
        log_ai_usage(tenant_id, "sarvam_translate", "mayura:v1", cached=True, status="cached", user_id=user_id, pack_id=pack_id)
        return {**cached, "cached": True}

    api_key = get_sarvam_api_key()
    settings = get_settings()
    tgt_info = get_language_info(tgt_bcp)
    t0 = time.perf_counter()

    if api_key:
        try:
            resp = requests.post(
                f"{settings.sarvam.base_url.rstrip('/')}/translate",
                headers={
                    "api-subscription-key": api_key,
                    "Content-Type": "application/json",
                },
                json={
                    "input": clean_text[:1000],
                    "source_language_code": src_bcp,
                    "target_language_code": tgt_bcp,
                    "speaker_gender": "Female",
                    "mode": mode,
                    "model": settings.sarvam.translate_model,
                    "enable_preprocessing": True,
                },
                timeout=settings.sarvam.timeout_s,
            )
            resp.raise_for_status()
            body = resp.json()
            translated = str(body.get("translated_text") or "").strip()
            if translated and not check_output_safety(translated):
                latency_ms = int((time.perf_counter() - t0) * 1000)
                result = {
                    "translated_text": translated,
                    "source_language": src_bcp,
                    "target_language": tgt_bcp,
                    "target_language_name": tgt_info["name"],
                    "target_native_name": tgt_info["native_name"],
                    "provider": "sarvam_translate",
                }
                _save_cached_value(cache_key, "sarvam_translate", "v1", result)
                log_ai_usage(
                    tenant_id,
                    "sarvam_translate",
                    settings.sarvam.translate_model,
                    latency_ms=latency_ms,
                    user_id=user_id,
                    pack_id=pack_id,
                )
                return {**result, "cached": False}
        except Exception:
            pass

    # Fallback 1: Active LLM (e.g., local Ollama / Gemini) if online
    try:
        prompt = (
            f"Translate the following text accurately from {src_bcp} to {tgt_info['name']} ({tgt_info['native_name']}, code {tgt_bcp}). "
            "Use natural, polite everyday language suitable for a learner. Return ONLY the translated text."
        )
        raw, tokens, used_model = call_active_llm(
            [{"role": "system", "content": prompt}, {"role": "user", "content": clean_text[:1000]}],
            temperature=0.1,
            max_tokens=512,
        )
        translated = raw.strip()
        if translated and not check_output_safety(translated):
            latency_ms = int((time.perf_counter() - t0) * 1000)
            result = {
                "translated_text": translated,
                "source_language": src_bcp,
                "target_language": tgt_bcp,
                "target_language_name": tgt_info["name"],
                "target_native_name": tgt_info["native_name"],
                "provider": f"llm_fallback:{used_model}",
            }
            _save_cached_value(cache_key, "sarvam_translate", "v1", result)
            log_ai_usage(
                tenant_id,
                "sarvam_translate",
                used_model,
                tokens["input_tokens"],
                tokens["output_tokens"],
                latency_ms=latency_ms,
                user_id=user_id,
                pack_id=pack_id,
            )
            return {**result, "cached": False}
    except Exception:
        pass

    # Fallback 2: Deterministic bilingual helper note when completely offline without SARVAM_API_KEY
    latency_ms = int((time.perf_counter() - t0) * 1000)
    log_ai_usage(tenant_id, "sarvam_translate", "offline_fallback", status="fallback", latency_ms=latency_ms, user_id=user_id, pack_id=pack_id)
    return {
        "translated_text": f"[{tgt_info['native_name']} ({tgt_info['name']}) guide] {clean_text}",
        "source_language": src_bcp,
        "target_language": tgt_bcp,
        "target_language_name": tgt_info["name"],
        "target_native_name": tgt_info["native_name"],
        "provider": "offline_fallback",
        "cached": False,
        "note": "Set SARVAM_API_KEY in backend/.env for live Sarvam Mayura translations.",
    }


def sarvam_tts_bytes(
    *,
    text: str,
    language_code: str = "en-IN",
    speaker: str | None = None,
    pace: float = 0.9,
    tenant_id: str = DEFAULT_TENANT_ID,
    pack_id: str = "adult_english",
) -> dict[str, Any] | None:
    """Synthesize speech via Sarvam AI Bulbul TTS (`/text-to-speech`) and cache WAV locally."""
    api_key = get_sarvam_api_key()
    if not api_key:
        return None

    clean_text = (text or "").strip()
    if not clean_text:
        raise ValueError("Text is required for TTS")

    _, bcp = normalize_language_code(language_code)
    info = get_language_info(bcp)
    settings = get_settings()
    chosen_speaker = speaker or info.get("sarvam_speaker") or settings.sarvam.default_speaker

    digest = hashlib.sha256(f"sarvam:{bcp}:{chosen_speaker}:{pace}:{clean_text.lower()}".encode("utf-8")).hexdigest()[:24]
    rel_path = f"audio_cache/sarvam_{digest}.wav"
    out_file = BASE_DIR / rel_path

    word_count = max(1, len(clean_text.split()))
    est_seconds = round(word_count / 2.2, 2)

    if out_file.exists() and out_file.stat().st_size > 0:
        log_speech_usage(tenant_id=tenant_id, pack_id=pack_id, speech_type="tts", seconds=est_seconds)
        return {
            "text_hash": f"sarvam_{digest}",
            "voice_id": chosen_speaker,
            "language": bcp,
            "storage_path": rel_path,
            "cached": True,
            "provider": "sarvam_bulbul",
            "estimated_seconds": est_seconds,
        }

    resp = requests.post(
        f"{settings.sarvam.base_url.rstrip('/')}/text-to-speech",
        headers={
            "api-subscription-key": api_key,
            "Content-Type": "application/json",
        },
        json={
            "inputs": [clean_text[:500]],
            "target_language_code": bcp,
            "speaker": chosen_speaker,
            "pace": pace,
            "enable_preprocessing": True,
            "model": settings.sarvam.tts_model,
        },
        timeout=settings.sarvam.timeout_s,
    )
    resp.raise_for_status()
    data = resp.json()
    audios = data.get("audios") or []
    if not audios:
        raise ValueError("Sarvam TTS returned no audio data")

    audio_bytes = base64.b64decode(audios[0])
    out_file.write_bytes(audio_bytes)
    log_speech_usage(tenant_id=tenant_id, pack_id=pack_id, speech_type="tts", seconds=est_seconds)
    return {
        "text_hash": f"sarvam_{digest}",
        "voice_id": chosen_speaker,
        "language": bcp,
        "storage_path": rel_path,
        "cached": False,
        "provider": "sarvam_bulbul",
        "estimated_seconds": est_seconds,
    }


def sarvam_stt_audio(
    *,
    audio_bytes: bytes,
    filename: str = "speech.wav",
    language_code: str = "unknown",
    translate_to_english: bool = False,
    tenant_id: str = DEFAULT_TENANT_ID,
    user_id: str | None = None,
    pack_id: str = "adult_english",
    daily_stt_limit: int = 30,
) -> dict[str, Any]:
    """Transcribe (or translate to English) learner audio via Sarvam Saaras STT."""
    if not audio_bytes:
        raise ValueError("Empty audio payload")

    if user_id:
        check_and_increment_limit(tenant_id, user_id, "english_stt", daily_limit=daily_stt_limit)

    api_key = get_sarvam_api_key()
    settings = get_settings()
    if language_code != "unknown":
        _, bcp = normalize_language_code(language_code)
    else:
        bcp = "unknown"

    if not api_key:
        return {
            "ok": False,
            "transcript": "",
            "detected_language": bcp,
            "provider": "offline_fallback",
            "message": "SARVAM_API_KEY not configured; use browser Web Speech mic or type your phrase to practice.",
        }

    endpoint = "/speech-to-text-translate" if translate_to_english else "/speech-to-text"
    t0 = time.perf_counter()
    try:
        files = {"file": (filename or "speech.wav", audio_bytes, "audio/wav")}
        data: dict[str, str] = {"model": settings.sarvam.stt_model}
        if not translate_to_english:
            data["language_code"] = bcp

        resp = requests.post(
            f"{settings.sarvam.base_url.rstrip('/')}{endpoint}",
            headers={"api-subscription-key": api_key},
            files=files,
            data=data,
            timeout=settings.sarvam.timeout_s,
        )
        resp.raise_for_status()
        body = resp.json()
        transcript = str(body.get("transcript") or "").strip()
        detected = str(body.get("language_code") or bcp)
        est_sec = max(1.0, round(len(audio_bytes) / 32000.0, 2))
        log_speech_usage(tenant_id=tenant_id, pack_id=pack_id, speech_type="stt", seconds=est_sec)
        return {
            "ok": True,
            "transcript": transcript,
            "detected_language": detected,
            "translated_to_english": translate_to_english,
            "latency_ms": int((time.perf_counter() - t0) * 1000),
            "provider": "sarvam_saaras",
        }
    except Exception as exc:
        return {
            "ok": False,
            "transcript": "",
            "detected_language": bcp,
            "provider": "sarvam_error",
            "message": f"Sarvam STT unavailable ({str(exc)[:120]}). Use browser mic or text input.",
        }


def call_sarvam_chat(
    *,
    messages: list[dict[str, str]],
    temperature: float = 0.25,
    max_tokens: int = 512,
) -> tuple[str, dict[str, int], str] | None:
    """Invoke Sarvam AI Chat Completions (`/v1/chat/completions`) when `SARVAM_API_KEY` is configured."""
    api_key = get_sarvam_api_key()
    if not api_key:
        return None
    settings = get_settings()
    url = f"{settings.sarvam.base_url.rstrip('/')}/v1/chat/completions"
    resp = requests.post(
        url,
        headers={
            "Authorization": f"Bearer {api_key}",
            "api-subscription-key": api_key,
            "Content-Type": "application/json",
        },
        json={
            "model": settings.sarvam.chat_model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        },
        timeout=settings.sarvam.timeout_s,
    )
    resp.raise_for_status()
    data = resp.json()
    content = data["choices"][0]["message"]["content"]
    usage = data.get("usage") or {}
    tokens = {
        "input_tokens": int(usage.get("prompt_tokens") or 0),
        "output_tokens": int(usage.get("completion_tokens") or 0),
    }
    return content, tokens, settings.sarvam.chat_model
