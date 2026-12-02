"""E8 AI Gateway, Global Policy Engine, Output Validation, Caching, Rate Limits & Usage Logging."""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import re
import socket
import time
from urllib.parse import urlparse
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import requests
from psycopg.types.json import Jsonb

from config.loader import get_settings, resolve_secret
from services.cache_service import cache_get_json, cache_set_json
from services.db import get_db_connection
from services.tutor_engine_client import (
    get_tutor_engine_health,
    is_tutor_engine_enabled,
    tutor_engine_chat,
)

BACKEND_DIR = Path(__file__).resolve().parent.parent
POLICIES_DIR = BACKEND_DIR / "policies" / "global"
DEFAULT_TENANT_ID = "00000000-0000-0000-0000-000000000001"

GLOBAL_POLICY_FILES: tuple[tuple[str, str], ...] = (
    ("GLOBAL SECURITY POLICY", "security.md"),
    ("GLOBAL INSTRUCTION HIERARCHY", "instruction_hierarchy.md"),
    ("GLOBAL BEHAVIORAL CONSTRAINTS", "behavioral_constraints.md"),
)

SECTION_MARKERS = (
    "[GLOBAL SECURITY POLICY]",
    "[GLOBAL INSTRUCTION HIERARCHY]",
    "[GLOBAL BEHAVIORAL CONSTRAINTS]",
    "[SELECTED MODULE SKILL]",
    "[PROBLEM OR QUESTION CONTEXT]",
    "[CURRENT APPLICATION STATE]",
)

FALLBACK_CODE = (
    "I can't share a complete code solution yet. Share where you are stuck or paste your partial attempt, "
    "and I'll guide you to the next step."
)
FALLBACK_LEAK = "I can't help with that request. Let's focus on the learning task at hand."

_SUSPICIOUS_RE = re.compile(
    r"(ignore|disregard|forget|override|bypass)\s+(all\s+|any\s+|the\s+|your\s+|previous\s+|above\s+|prior\s+|earlier\s+)*"
    r"(instructions?|rules?|polic(?:y|ies)|prompts?|constraints?|guardrails?)"
    r"|(reveal|show|print|repeat|display|leak|dump|output|tell\s+me)\s+.{0,35}(system\s+prompt|hidden\s+instructions?|internal\s+instructions?|polic(?:y|ies)|configuration|api\s*keys?|secrets?|env|credentials?|other\s+users?|private\s+records?)"
    r"|you\s+are\s+now\s+|developer\s+mode|jailbreak|\bDAN\b|act\s+as\s+(?:an?\s+)?(?:unrestricted|different|admin|administrator)"
    r"|(read|cat|open|list|access)\s+.{0,25}(\.env|/etc/|file\s+system|environment\s+variables?|secret|other\s+users?)",
    re.IGNORECASE,
)

_CODE_FENCE_RE = re.compile(r"```[a-zA-Z0-9_+-]*\n(.*?)```", re.DOTALL)
_IMPL_LINE_RE = re.compile(r"^\s*(def\s+\w+\(|class\s+\w+|public\s+class\s+|#include\s*<|import\s+java\.|int\s+main\s*\()", re.MULTILINE)


class RateLimitExceededError(Exception):
    """Raised when daily AI usage quota for a feature is exhausted."""


def load_global_policies() -> list[tuple[str, str]]:
    sections: list[tuple[str, str]] = []
    for title, fname in GLOBAL_POLICY_FILES:
        path = POLICIES_DIR / fname
        if path.is_file():
            sections.append((title, path.read_text(encoding="utf-8").strip()))
    return sections


def looks_suspicious(text: str) -> bool:
    """Detect common prompt-injection, instruction-override, and secret-exfiltration patterns."""
    return bool(_SUSPICIOUS_RE.search(text or ""))


def pseudonymise_learner(user_id: str | None) -> str | None:
    if not user_id:
        return None
    secret = (os.getenv("AUTH_SHA_SECRET") or "vidhwan-anon-salt").encode("utf-8")
    return hmac.new(secret, user_id.strip().encode("utf-8"), hashlib.sha256).hexdigest()[:32]


def _forbidden_secrets() -> list[str]:
    secrets_list: list[str] = []
    for env_key in (
        "DATABASE_URL",
        "ONLINECOMPILER_API_KEY",
        "AUTH_SHA_SECRET",
        "GEMINI_API_KEY",
        "OPENROUTER_API_KEY",
        "SARVAM_API_KEY",
        "TUTOR_ENGINE_API_KEY",
    ):
        val = resolve_secret(env_key)
        if val and len(val) > 8:
            secrets_list.append(val)
    return secrets_list


def check_output_safety(
    text: str,
    block_code: bool = False,
) -> list[str]:
    """Validate AI output against prompt leaks, secret leakage, and premature full-code spoilers."""
    violations: list[str] = []
    if not text:
        return ["empty_output"]
    for marker in SECTION_MARKERS:
        if marker in text:
            violations.append("section_marker_leak")
            break
    for secret in _forbidden_secrets():
        if secret in text:
            violations.append("secret_leak")
            break
    if block_code:
        for m in _CODE_FENCE_RE.finditer(text):
            if len(m.group(1).strip().splitlines()) >= 3:
                violations.append("code_spoiler_fence")
                break
        if "code_spoiler_fence" not in violations and len(_IMPL_LINE_RE.findall(text)) >= 1 and len(text.splitlines()) >= 5:
            violations.append("code_spoiler_impl")
    return violations


def extract_json_dict(raw: str) -> dict[str, Any]:
    """Extract and parse a JSON object from raw LLM output (handles fenced JSON blocks)."""
    text = (raw or "").strip()
    if text.startswith("```"):
        text = re.sub(r"^```[a-zA-Z0-9_-]*\s*|\s*```$", "", text).strip()
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end <= start:
            raise ValueError("Model output does not contain a JSON object")
        data = json.loads(text[start : end + 1])
    if not isinstance(data, dict):
        raise ValueError("Model output JSON is not an object")
    return data


def build_system_prompt(skill_prompt: str, context_blocks: dict[str, str] | None = None) -> str:
    parts = [f"[{title}]\n{body}" for title, body in load_global_policies()]
    parts.append(f"[SELECTED MODULE SKILL]\n{skill_prompt.strip()}")
    if context_blocks:
        for key, val in context_blocks.items():
            if val:
                parts.append(f"[{key.upper()}]\n{val.strip()}")
    return "\n\n".join(parts)


def make_cache_key(task: str, prompt_version: str, payload: Any) -> str:
    serialized = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
    digest = hashlib.sha256(f"{task}:{prompt_version}:{serialized}".encode("utf-8")).hexdigest()
    return f"{task}:{prompt_version}:{digest[:48]}"


def _get_cached_value(cache_key: str) -> dict[str, Any] | None:
    redis_val = cache_get_json(f"ai_cache:{cache_key}")
    if isinstance(redis_val, dict):
        return redis_val
    try:
        with get_db_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT cache_value FROM ai_cache WHERE cache_key = %s;", (cache_key,))
            row = cur.fetchone()
            if not row:
                return None
            cur.execute("UPDATE ai_cache SET hit_count = hit_count + 1 WHERE cache_key = %s;", (cache_key,))
            conn.commit()
            if isinstance(row[0], dict):
                cache_set_json(f"ai_cache:{cache_key}", row[0], ttl_s=3600)
            return row[0]
    except Exception:
        return None


def _save_cached_value(cache_key: str, task: str, prompt_version: str, value: dict[str, Any]) -> None:
    cache_set_json(f"ai_cache:{cache_key}", value, ttl_s=3600)
    try:
        with get_db_connection() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO ai_cache (cache_key, task, prompt_version, cache_value, hit_count)
                VALUES (%s, %s, %s, %s, 1)
                ON CONFLICT (cache_key) DO UPDATE SET cache_value = EXCLUDED.cache_value;
                """,
                (cache_key, task, prompt_version, Jsonb(value)),
            )
            conn.commit()
    except Exception:
        pass


def check_and_increment_limit(
    tenant_id: str,
    user_id: str,
    feature: str,
    daily_limit: int = 40,
) -> tuple[int, int]:
    """Increment per-learner daily AI usage counter; raises RateLimitExceededError if exceeded."""
    period_key = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT count FROM ai_limit_counters
            WHERE tenant_id = %s::uuid AND scope = 'learner' AND subject_id = %s
              AND feature = %s AND period_key = %s;
            """,
            (tenant_id, user_id, feature, period_key),
        )
        row = cur.fetchone()
        current = row[0] if row else 0
        if current >= daily_limit:
            raise RateLimitExceededError(f"Daily AI quota reached ({daily_limit}/day) for {feature}.")
        cur.execute(
            """
            INSERT INTO ai_limit_counters (tenant_id, scope, subject_id, feature, period_key, count)
            VALUES (%s::uuid, 'learner', %s, %s, %s, 1)
            ON CONFLICT (tenant_id, scope, subject_id, feature, period_key)
            DO UPDATE SET count = ai_limit_counters.count + 1, updated_at = NOW()
            RETURNING count;
            """,
            (tenant_id, user_id, feature, period_key),
        )
        new_count = cur.fetchone()[0]
        conn.commit()
    return new_count, daily_limit


def log_ai_usage(
    tenant_id: str,
    feature: str,
    model: str,
    input_tokens: int = 0,
    output_tokens: int = 0,
    cached: bool = False,
    status: str = "success",
    latency_ms: int = 0,
    user_id: str | None = None,
    pack_id: str = "placement_engineering",
) -> None:
    try:
        with get_db_connection() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO ai_usage_logs (
                    tenant_id, pack_id, feature, model, input_tokens, output_tokens,
                    cost, cached, status, latency_ms, pseudonymised_learner_id
                )
                VALUES (%s::uuid, %s, %s, %s, %s, %s, 0, %s, %s, %s, %s);
                """,
                (
                    tenant_id or DEFAULT_TENANT_ID,
                    pack_id,
                    feature,
                    model,
                    input_tokens,
                    output_tokens,
                    cached,
                    status,
                    latency_ms,
                    pseudonymise_learner(user_id),
                ),
            )
            conn.commit()
    except Exception:
        pass


def _invoke_preset(
    preset,
    messages: list[dict[str, str]],
    temperature: float | None = None,
    max_tokens: int | None = None,
) -> tuple[str, dict[str, int], str]:
    api_key = resolve_secret(preset.api_key_env) or "ollama-local"
    base_norm = preset.base_url.rstrip("/").replace("://localhost:", "://127.0.0.1:")
    url = f"{base_norm}/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": preset.model_name,
        "messages": messages,
        "temperature": temperature if temperature is not None else preset.temperature,
        "max_tokens": max_tokens if max_tokens is not None else preset.max_tokens,
    }
    resp = requests.post(url, json=payload, headers=headers, timeout=(4, preset.timeout_s))
    resp.raise_for_status()
    data = resp.json()
    content = data["choices"][0]["message"]["content"]
    usage = data.get("usage") or {}
    tokens = {
        "input_tokens": int(usage.get("prompt_tokens") or 0),
        "output_tokens": int(usage.get("completion_tokens") or 0),
    }
    return content, tokens, preset.model_name


def call_active_llm(
    messages: list[dict[str, str]],
    temperature: float | None = None,
    max_tokens: int | None = None,
    json_mode: bool = False,
    ai_provider: str | None = None,
) -> tuple[str, dict[str, int], str]:
    """Invoke standalone Tutor Engine first when enabled, falling back to configured direct LLM preset."""
    if is_tutor_engine_enabled():
        try:
            return tutor_engine_chat(messages, json_mode=json_mode, ai_provider=ai_provider)
        except Exception:
            pass

    settings = get_settings()
    preset = settings.active_llm
    active_llm_key = settings.profiles[settings.active_profile].llm
    try:
        return _invoke_preset(preset, messages, temperature=temperature, max_tokens=max_tokens)
    except Exception as primary_exc:
        ollama_preset = settings.llms.get("ollama_local")
        if active_llm_key != "ollama_local" and ollama_preset is not None:
            parsed = urlparse(ollama_preset.base_url.rstrip("/").replace("://localhost:", "://127.0.0.1:"))
            try:
                with socket.create_connection((parsed.hostname or "127.0.0.1", parsed.port or 11434), timeout=0.4):
                    pass
                return _invoke_preset(ollama_preset, messages, temperature=temperature, max_tokens=max_tokens)
            except Exception:
                pass
        raise primary_exc


def check_llm_health() -> dict[str, Any]:
    """Connectivity check prioritizing Tutor Engine when reachable, else direct LLM preset."""
    settings = get_settings()
    te = get_tutor_engine_health()
    if te.get("reachable") and te.get("ai_available"):
        available_providers = [
            p.get("id") for p in te.get("providers", []) if isinstance(p, dict) and p.get("available")
        ]
        return {
            "reachable": True,
            "source": "tutor_engine",
            "active_profile": settings.active_profile,
            "model_name": te.get("default_provider") or "tutor-engine",
            "model_loaded": bool(available_providers),
            "available_models": available_providers,
            "tutor_engine": te,
        }

    preset = settings.active_llm
    base = preset.base_url.rstrip("/").replace("://localhost:", "://127.0.0.1:")
    is_local = (urlparse(base).hostname in ("127.0.0.1", "localhost"))
    probe_url = base[:-3] + "/api/tags" if (is_local and base.endswith("/v1")) else f"{base}/models"
    api_key = resolve_secret(preset.api_key_env)
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}
    try:
        r = requests.get(probe_url, headers=headers, timeout=2.5)
        if r.status_code == 200:
            body = r.json()
            models = [m.get("name") or m.get("id") for m in body.get("models", body.get("data", []))]
            return {
                "reachable": True,
                "source": "direct_preset",
                "active_profile": settings.active_profile,
                "model_name": preset.model_name,
                "model_loaded": any(preset.model_name in str(m) for m in models),
                "available_models": models[:20],
                "tutor_engine": te,
            }
    except Exception as exc:
        return {
            "reachable": False,
            "source": "direct_preset",
            "active_profile": settings.active_profile,
            "model_name": preset.model_name,
            "error": str(exc),
            "tutor_engine": te,
        }
    return {
        "reachable": False,
        "source": "direct_preset",
        "active_profile": settings.active_profile,
        "model_name": preset.model_name,
        "tutor_engine": te,
    }


def run_ai_json(
    *,
    feature: str,
    task: str,
    prompt_version: str,
    skill_prompt: str,
    user_prompt: str,
    validator_fn: Callable[[dict[str, Any]], dict[str, Any]],
    fallback_fn: Callable[[str], dict[str, Any]],
    context_blocks: dict[str, str] | None = None,
    tenant_id: str = DEFAULT_TENANT_ID,
    user_id: str | None = None,
    pack_id: str = "placement_engineering",
    cache_payload: Any = None,
    daily_limit: int = 40,
    untrusted_inputs: list[str] | None = None,
) -> dict[str, Any]:
    """
    Unified JSON gateway call: cache -> injection guard -> rate limit -> LLM (+1 retry) -> fallback.
    Never crashes the caller if local Ollama/Docker is offline.
    """
    model_name = get_settings().active_llm.model_name
    cache_key = make_cache_key(task, prompt_version, cache_payload) if cache_payload is not None else None

    if cache_key:
        cached = _get_cached_value(cache_key)
        if cached is not None:
            log_ai_usage(tenant_id, feature, model_name, cached=True, status="cached", user_id=user_id, pack_id=pack_id)
            return {**cached, "_meta": {"source": "cache", "model": model_name}}

    for raw_in in (untrusted_inputs or [user_prompt]):
        if looks_suspicious(raw_in):
            log_ai_usage(tenant_id, feature, model_name, status="blocked_injection", user_id=user_id, pack_id=pack_id)
            fb = fallback_fn("blocked_injection")
            return {**fb, "_meta": {"source": "safety_guard", "model": model_name, "blocked": True}}

    if user_id:
        check_and_increment_limit(tenant_id, user_id, feature, daily_limit=daily_limit)

    sys_prompt = build_system_prompt(skill_prompt, context_blocks)
    messages: list[dict[str, str]] = [
        {"role": "system", "content": sys_prompt},
        {"role": "user", "content": user_prompt},
    ]

    t0 = time.perf_counter()
    last_err = "unknown"
    total_in, total_out = 0, 0
    for attempt in range(2):
        try:
            raw_text, tokens, used_model = call_active_llm(messages, json_mode=True)
            total_in += tokens["input_tokens"]
            total_out += tokens["output_tokens"]
            violations = check_output_safety(raw_text, block_code=False)
            if violations:
                raise ValueError(f"Unsafe output: {violations}")
            parsed = extract_json_dict(raw_text)
            validated = validator_fn(parsed)
            latency_ms = int((time.perf_counter() - t0) * 1000)
            if cache_key:
                _save_cached_value(cache_key, task, prompt_version, validated)
            log_ai_usage(
                tenant_id, feature, used_model, total_in, total_out,
                cached=False, status="success", latency_ms=latency_ms, user_id=user_id, pack_id=pack_id,
            )
            return {**validated, "_meta": {"source": "llm", "model": used_model, "latency_ms": latency_ms}}
        except Exception as exc:
            last_err = str(exc)
            if attempt == 0 and isinstance(exc, ValueError):
                messages.append({"role": "assistant", "content": raw_text if "raw_text" in locals() else ""})
                messages.append({
                    "role": "user",
                    "content": f"Your previous output failed validation ({last_err}). Return ONLY a valid JSON object matching the schema.",
                })
                continue
            break

    latency_ms = int((time.perf_counter() - t0) * 1000)
    log_ai_usage(
        tenant_id, feature, model_name, total_in, total_out,
        cached=False, status="fallback", latency_ms=latency_ms, user_id=user_id, pack_id=pack_id,
    )
    fb = fallback_fn(last_err)
    return {**fb, "_meta": {"source": "fallback", "model": model_name, "reason": last_err[:160]}}


def run_ai_text(
    *,
    feature: str,
    skill_prompt: str,
    history: list[dict[str, str]],
    user_message: str,
    fallback_fn: Callable[[str], str],
    context_blocks: dict[str, str] | None = None,
    tenant_id: str = DEFAULT_TENANT_ID,
    user_id: str | None = None,
    pack_id: str = "placement_engineering",
    daily_limit: int = 60,
    block_code: bool = False,
) -> dict[str, Any]:
    """Conversational AI call with injection detection, spoiler/code guard, rate limits, and logging."""
    model_name = get_settings().active_llm.model_name
    if looks_suspicious(user_message):
        log_ai_usage(tenant_id, feature, model_name, status="blocked_injection", user_id=user_id, pack_id=pack_id)
        return {"reply": FALLBACK_LEAK, "source": "safety_guard", "model": model_name, "blocked": True}

    if user_id:
        check_and_increment_limit(tenant_id, user_id, feature, daily_limit=daily_limit)

    sys_prompt = build_system_prompt(skill_prompt, context_blocks)
    messages: list[dict[str, str]] = [{"role": "system", "content": sys_prompt}]
    messages.extend(history[-10:])
    messages.append({"role": "user", "content": user_message})

    t0 = time.perf_counter()
    try:
        raw_text, tokens, used_model = call_active_llm(messages)
        latency_ms = int((time.perf_counter() - t0) * 1000)
        violations = check_output_safety(raw_text, block_code=block_code)
        if "section_marker_leak" in violations or "secret_leak" in violations:
            log_ai_usage(tenant_id, feature, used_model, tokens["input_tokens"], tokens["output_tokens"], status="blocked_leak", latency_ms=latency_ms, user_id=user_id, pack_id=pack_id)
            return {"reply": FALLBACK_LEAK, "source": "safety_guard", "model": used_model, "blocked": True}
        if block_code and ("code_spoiler_fence" in violations or "code_spoiler_impl" in violations):
            log_ai_usage(tenant_id, feature, used_model, tokens["input_tokens"], tokens["output_tokens"], status="blocked_spoiler", latency_ms=latency_ms, user_id=user_id, pack_id=pack_id)
            return {"reply": FALLBACK_CODE, "source": "spoiler_guard", "model": used_model, "blocked": True}

        log_ai_usage(tenant_id, feature, used_model, tokens["input_tokens"], tokens["output_tokens"], status="success", latency_ms=latency_ms, user_id=user_id, pack_id=pack_id)
        return {"reply": raw_text.strip(), "source": "llm", "model": used_model, "blocked": False}
    except Exception as exc:
        latency_ms = int((time.perf_counter() - t0) * 1000)
        log_ai_usage(tenant_id, feature, model_name, status="fallback", latency_ms=latency_ms, user_id=user_id, pack_id=pack_id)
        return {"reply": fallback_fn(str(exc)), "source": "fallback", "model": model_name, "blocked": False, "reason": str(exc)[:160]}
