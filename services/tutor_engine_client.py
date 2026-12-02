"""HTTP client & proxy helpers for the standalone `tutor-engine` AI & Speech microservice."""
from __future__ import annotations

import os
import re
import threading
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import requests
from dotenv import load_dotenv

from config.loader import get_settings, resolve_secret

BACKEND_DIR = Path(__file__).resolve().parent.parent
_AUDIO_ID_RE = re.compile(r"^[A-Za-z0-9_.\-]+$")
_LOCAL_LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}
_LOOPBACK_CIRCUIT_LOCK = threading.Lock()
_LOOPBACK_OFFLINE_UNTIL: dict[str, float] = {}


class TutorEngineError(Exception):
    """Raised when `tutor-engine` returns an HTTP error or is unreachable."""

    def __init__(self, status_code: int, detail: str) -> None:
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


def _normalize_base_url(raw_url: str) -> str:
    url = raw_url.strip().rstrip("/")
    parsed = urlparse(url)
    if parsed.hostname == "localhost":
        netloc = parsed.netloc.replace("localhost", "127.0.0.1", 1)
        return parsed._replace(netloc=netloc).geturl().rstrip("/")
    return url


def _is_loopback_url(base_url: str) -> bool:
    host = (urlparse(base_url).hostname or "").lower()
    return host in _LOCAL_LOOPBACK_HOSTS


def _runtime_config() -> tuple[str | None, str | None, str, int]:
    """Return `(base_url, api_key, ai_provider, timeout_s)` honoring env overrides."""
    load_dotenv(BACKEND_DIR / ".env")
    cfg = get_settings().tutor_engine

    if "TUTOR_ENGINE_URL" in os.environ:
        env_url = os.environ["TUTOR_ENGINE_URL"].strip()
        if not env_url:
            return None, None, cfg.ai_provider, cfg.timeout_s
        base_url = _normalize_base_url(env_url)
    else:
        if not cfg.enabled:
            return None, None, cfg.ai_provider, cfg.timeout_s
        base_url = _normalize_base_url(cfg.base_url)

    api_key = resolve_secret(cfg.api_key_env)
    api_key = api_key.strip() if api_key and api_key.strip() else None

    provider_env = (os.getenv("TUTOR_ENGINE_AI_PROVIDER") or cfg.ai_provider or "auto").strip().lower()
    if provider_env not in ("auto", "ollama", "gemini"):
        provider_env = cfg.ai_provider

    timeout_s = cfg.timeout_s
    raw_timeout = os.getenv("TUTOR_ENGINE_TIMEOUT_S", "").strip()
    if raw_timeout:
        try:
            timeout_s = max(5, min(600, int(raw_timeout)))
        except ValueError:
            pass

    return base_url, api_key, provider_env, timeout_s


def is_tutor_engine_enabled() -> bool:
    base_url, _, _, _ = _runtime_config()
    return bool(base_url)


def _rewrite_tts_audio_urls(obj: Any) -> Any:
    """Recursively rewrite `tutor-engine` `/api/speech/audio/...` URLs to Vidhwan's proxy path."""
    if isinstance(obj, dict):
        out: dict[str, Any] = {}
        for k, v in obj.items():
            if k == "audio_url" and isinstance(v, str) and v.startswith("/api/speech/audio/"):
                out[k] = "/api/tutor/audio/" + v[len("/api/speech/audio/"):]
            else:
                out[k] = _rewrite_tts_audio_urls(v)
        return out
    if isinstance(obj, list):
        return [_rewrite_tts_audio_urls(item) for item in obj]
    return obj


def _extract_error_detail(resp: requests.Response) -> str:
    try:
        body = resp.json()
        if isinstance(body, dict) and body.get("detail"):
            return str(body["detail"])
    except ValueError:
        pass
    text = (resp.text or "").strip()
    return text[:300] if text else f"Tutor Engine HTTP {resp.status_code}"


def _request(
    method: str,
    path: str,
    *,
    json_body: Any = None,
    params: dict[str, Any] | None = None,
    data: dict[str, Any] | None = None,
    files: dict[str, Any] | None = None,
    timeout_s: float | None = None,
    include_auth: bool = True,
    expect_bytes: bool = False,
) -> Any:
    base_url, api_key, _, default_timeout = _runtime_config()
    if not base_url:
        raise TutorEngineError(503, "Tutor Engine integration is disabled (TUTOR_ENGINE_URL is unset).")

    url = f"{base_url}{path}"
    is_loopback = _is_loopback_url(base_url)
    if is_loopback:
        with _LOOPBACK_CIRCUIT_LOCK:
            if time.monotonic() < _LOOPBACK_OFFLINE_UNTIL.get(base_url, 0.0):
                raise TutorEngineError(503, f"Tutor Engine at {base_url} recently unreachable (fast fallback).")
    headers: dict[str, str] = {}
    if include_auth and api_key:
        headers["X-Internal-API-Key"] = api_key
    if not is_loopback:
        headers["ngrok-skip-browser-warning"] = "true"
        headers["skip_zrok_interstitial"] = "true"

    req_kwargs: dict[str, Any] = {
        "headers": headers,
        "params": params,
        "timeout": (0.35 if is_loopback else 10.0, float(timeout_s if timeout_s is not None else default_timeout)),
    }
    if is_loopback:
        req_kwargs["proxies"] = {"http": None, "https": None}
    if json_body is not None:
        req_kwargs["json"] = json_body
    if data is not None:
        req_kwargs["data"] = data
    if files is not None:
        req_kwargs["files"] = files

    try:
        resp = requests.request(method, url, **req_kwargs)
        if is_loopback:
            with _LOOPBACK_CIRCUIT_LOCK:
                _LOOPBACK_OFFLINE_UNTIL.pop(base_url, None)
    except requests.ConnectTimeout as exc:
        if is_loopback:
            with _LOOPBACK_CIRCUIT_LOCK:
                _LOOPBACK_OFFLINE_UNTIL[base_url] = time.monotonic() + 30.0
        raise TutorEngineError(503, f"Cannot reach Tutor Engine at {base_url}: ConnectTimeout") from exc
    except requests.Timeout as exc:
        raise TutorEngineError(504, "Tutor Engine request timed out.") from exc
    except requests.RequestException as exc:
        if is_loopback:
            with _LOOPBACK_CIRCUIT_LOCK:
                _LOOPBACK_OFFLINE_UNTIL[base_url] = time.monotonic() + 30.0
        raise TutorEngineError(503, f"Cannot reach Tutor Engine at {base_url}: {exc.__class__.__name__}") from exc

    if resp.status_code >= 400:
        raise TutorEngineError(resp.status_code, _extract_error_detail(resp))

    if expect_bytes:
        return resp.content, resp.headers.get("content-type", "audio/wav")

    if resp.status_code == 204 or not resp.content:
        return {"ok": True}

    try:
        payload = resp.json()
    except ValueError as exc:
        raise TutorEngineError(502, "Tutor Engine returned invalid JSON.") from exc
    return _rewrite_tts_audio_urls(payload)


def get_tutor_engine_health() -> dict[str, Any]:
    """Return sanitized Tutor Engine health, AI provider availability, and speech status."""
    base_url, _, configured_provider, _ = _runtime_config()
    if not base_url:
        return {
            "enabled": False,
            "configured_url": None,
            "reachable": False,
            "status": "disabled",
            "ai_available": False,
            "message": "Tutor Engine integration is disabled.",
            "configured_provider": configured_provider,
            "providers": [],
            "speech": None,
        }

    is_loopback = _is_loopback_url(base_url)
    health_timeout = 2.5 if is_loopback else 8.0
    meta_timeout = 3.0 if is_loopback else 8.0

    try:
        health = _request("GET", "/api/health", timeout_s=health_timeout, include_auth=False)
    except TutorEngineError as exc:
        return {
            "enabled": True,
            "configured_url": base_url,
            "reachable": False,
            "status": "unreachable",
            "ai_available": False,
            "message": exc.detail,
            "configured_provider": configured_provider,
            "providers": [],
            "speech": None,
        }

    providers_info: dict[str, Any] = {}
    speech_info: dict[str, Any] | None = None
    try:
        providers_info = _request("GET", "/api/ai/providers", timeout_s=meta_timeout)
    except TutorEngineError as exc:
        if exc.status_code == 401:
            return {
                "enabled": True,
                "configured_url": base_url,
                "reachable": True,
                "auth_ok": False,
                "status": "auth_error",
                "ai_available": False,
                "message": "Tutor Engine rejected X-Internal-API-Key (401). Set matching TUTOR_ENGINE_API_KEY in backend/.env.",
                "configured_provider": configured_provider,
                "providers": [],
                "speech": None,
            }
        providers_info = {}
    try:
        speech_info = _request("GET", "/api/speech/health", timeout_s=meta_timeout)
    except TutorEngineError:
        speech_info = None

    return {
        "enabled": True,
        "configured_url": base_url,
        "reachable": True,
        "auth_ok": True,
        "status": health.get("status", "ok"),
        "ai_available": bool(health.get("ai_available")),
        "message": health.get("message", "Ready."),
        "configured_provider": configured_provider,
        "default_provider": providers_info.get("default_provider"),
        "providers": providers_info.get("providers", []),
        "speech": speech_info,
    }


def tutor_engine_chat(
    messages: list[dict[str, str]],
    *,
    json_mode: bool = False,
    ai_provider: str | None = None,
) -> tuple[str, dict[str, int], str]:
    """Send stateless completion request to `tutor-engine` POST /api/ai/chat."""
    _, _, default_provider, timeout_s = _runtime_config()
    chosen_provider = (ai_provider or default_provider or "auto").strip().lower()
    payload: dict[str, Any] = {
        "messages": [
            {"role": m.get("role", "user"), "content": str(m.get("content", ""))}
            for m in messages
            if str(m.get("content", "")).strip()
        ],
        "json_mode": bool(json_mode),
        "apply_global_policies": False,
    }
    if chosen_provider != "auto":
        payload["ai_provider"] = chosen_provider

    try:
        body = _request("POST", "/api/ai/chat", json_body=payload, timeout_s=timeout_s)
    except TutorEngineError as exc:
        raise RuntimeError(f"Tutor Engine chat failed ({exc.status_code}): {exc.detail}") from exc

    reply = str(body.get("reply") or "")
    used_provider = body.get("ai_provider") or chosen_provider
    used_model = body.get("model") or used_provider
    return reply, {"input_tokens": 0, "output_tokens": 0}, f"tutor-engine:{used_provider}:{used_model}"


def list_tutor_providers() -> dict[str, Any]:
    return _request("GET", "/api/ai/providers", timeout_s=5.0)


def get_tutor_speech_health() -> dict[str, Any]:
    return _request("GET", "/api/speech/health", timeout_s=5.0)


def tutor_engine_transcribe(
    audio_bytes: bytes,
    filename: str = "speech.wav",
    content_type: str = "audio/wav",
) -> dict[str, Any]:
    return _request(
        "POST",
        "/api/speech/transcribe",
        files={"audio": (filename or "speech.wav", audio_bytes, content_type or "audio/wav")},
        timeout_s=90.0,
    )


def tutor_engine_synthesize(text: str, speed: float | None = None) -> dict[str, Any]:
    payload: dict[str, Any] = {"text": text}
    if speed is not None:
        payload["speed"] = speed
    return _request("POST", "/api/speech/synthesize", json_body=payload, timeout_s=60.0)


def tutor_engine_fetch_audio(audio_id: str) -> tuple[bytes, str]:
    clean_id = (audio_id or "").strip()
    if not _AUDIO_ID_RE.match(clean_id):
        raise TutorEngineError(400, "Invalid audio identifier")
    return _request("GET", f"/api/speech/audio/{clean_id}", timeout_s=30.0, expect_bytes=True)


def list_speaking_lessons(mode: str | None = None) -> dict[str, Any]:
    params = {"mode": mode} if mode else None
    return _request("GET", "/api/modules/english_speaking_tutor/lessons", params=params, timeout_s=10.0)


def get_speaking_lesson(lesson_id: str) -> dict[str, Any]:
    return _request("GET", f"/api/modules/english_speaking_tutor/lessons/{lesson_id}", timeout_s=10.0)


def create_speaking_session(lesson_id: str, ai_provider: str | None = None) -> dict[str, Any]:
    payload: dict[str, Any] = {"lesson_id": lesson_id}
    if ai_provider:
        payload["ai_provider"] = ai_provider
    return _request("POST", "/api/speaking/sessions", json_body=payload, timeout_s=15.0)


def get_speaking_session(session_id: str) -> dict[str, Any]:
    return _request("GET", f"/api/speaking/sessions/{session_id}", timeout_s=10.0)


def update_speaking_session(session_id: str, payload: dict[str, Any]) -> dict[str, Any]:
    return _request("PATCH", f"/api/speaking/sessions/{session_id}", json_body=payload, timeout_s=10.0)


def submit_speaking_repeat(
    session_id: str,
    audio_bytes: bytes,
    filename: str = "recording.wav",
    content_type: str | None = "audio/wav",
    sentence_id: str | None = None,
) -> dict[str, Any]:
    data = {"sentence_id": sentence_id} if sentence_id else None
    return _request(
        "POST",
        f"/api/speaking/sessions/{session_id}/repeat",
        data=data,
        files={"audio": (filename or "recording.wav", audio_bytes, content_type or "audio/wav")},
        timeout_s=90.0,
    )


def submit_speaking_conversation(
    session_id: str,
    *,
    message: str | None = None,
    audio_bytes: bytes | None = None,
    filename: str | None = None,
    content_type: str | None = None,
    hint: bool = False,
    synthesize_reply: bool = True,
) -> dict[str, Any]:
    data: dict[str, Any] = {
        "hint": "true" if hint else "false",
        "synthesize_reply": "true" if synthesize_reply else "false",
    }
    if message is not None and message.strip():
        data["message"] = message
    files = (
        {"audio": (filename or "recording.wav", audio_bytes, content_type or "audio/wav")}
        if audio_bytes is not None
        else None
    )
    return _request(
        "POST",
        f"/api/speaking/sessions/{session_id}/conversation",
        data=data,
        files=files,
    )


def assess_speaking_session(
    session_id: str,
    *,
    message: str | None = None,
    audio_bytes: bytes | None = None,
    filename: str | None = None,
    content_type: str | None = None,
) -> dict[str, Any]:
    data: dict[str, Any] | None = {"message": message} if message is not None and message.strip() else None
    files = (
        {"audio": (filename or "recording.wav", audio_bytes, content_type or "audio/wav")}
        if audio_bytes is not None
        else None
    )
    return _request(
        "POST",
        f"/api/speaking/sessions/{session_id}/assess",
        data=data,
        files=files,
    )


def delete_speaking_session(session_id: str) -> dict[str, Any]:
    return _request("DELETE", f"/api/speaking/sessions/{session_id}", timeout_s=10.0)


def create_tutor_session(
    module_id: str,
    item_id: str | None = None,
    *,
    solved: bool = False,
    ai_provider: str | None = None,
    item_context: dict[str, Any] | None = None,
    reference_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Create a skill-governed tutor/interview session on `tutor-engine` POST /api/sessions."""
    _, _, default_provider, _ = _runtime_config()
    chosen_provider = (ai_provider or default_provider or "auto").strip().lower()
    payload: dict[str, Any] = {
        "module_id": module_id,
        "solved": bool(solved),
        "ai_provider": chosen_provider,
    }
    if item_id is not None:
        payload["item_id"] = item_id
    if item_context is not None:
        payload["item_context"] = item_context
    if reference_context is not None:
        payload["reference_context"] = reference_context
    return _request("POST", "/api/sessions", json_body=payload, timeout_s=15.0)


def get_tutor_session(session_id: str) -> dict[str, Any]:
    return _request("GET", f"/api/sessions/{session_id}", timeout_s=10.0)


def chat_tutor_session(
    session_id: str,
    message: str,
    *,
    solved: bool | None = None,
) -> dict[str, Any]:
    """Send one turn to `tutor-engine` POST /api/sessions/{session_id}/chat."""
    _, _, _, timeout_s = _runtime_config()
    payload: dict[str, Any] = {"message": message}
    if solved is not None:
        payload["solved"] = bool(solved)
    return _request("POST", f"/api/sessions/{session_id}/chat", json_body=payload, timeout_s=timeout_s)


def update_tutor_session_state(
    session_id: str,
    *,
    solved: bool | None = None,
    item_id: str | None = None,
    item_context: dict[str, Any] | None = None,
    reference_context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {}
    if solved is not None:
        payload["solved"] = bool(solved)
    if item_id is not None:
        payload["item_id"] = item_id
    if item_context is not None:
        payload["item_context"] = item_context
    if reference_context is not None:
        payload["reference_context"] = reference_context
    return _request("PATCH", f"/api/sessions/{session_id}/state", json_body=payload, timeout_s=15.0)


def clear_tutor_session(session_id: str) -> dict[str, Any]:
    return _request("POST", f"/api/sessions/{session_id}/clear", timeout_s=10.0)


def delete_tutor_session(session_id: str) -> dict[str, Any]:
    return _request("DELETE", f"/api/sessions/{session_id}", timeout_s=10.0)
