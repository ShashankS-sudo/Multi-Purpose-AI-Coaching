"""Authentication, Salted Password Hashing, OTP, and User-ID SHA-256 Verification."""
from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import threading
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dotenv import load_dotenv
from psycopg.types.json import Jsonb

from services.cache_service import cache_delete, cache_get_json, cache_set_json
from services.db import get_db_connection
from services.locale_service import LEARNING_MODES, normalize_language_code

BACKEND_DIR = Path(__file__).resolve().parent.parent
_SCHEMA_INIT_LOCK = threading.Lock()
_AUTH_COLUMNS_INITIALIZED = False
ALLOWED_PACKS = ("placement_engineering", "school_revision", "adult_english")


def invalidate_user_auth_cache(user_id: str | None) -> None:
    if user_id:
        cache_delete(f"auth:verified:{user_id}")


def normalize_pack_id(pack_id: str | None) -> str:
    clean = (pack_id or "").strip()
    return clean if clean in ALLOWED_PACKS else "placement_engineering"


def _map_membership_role(raw_role: str | None) -> str:
    role = (raw_role or "learner").strip().lower()
    if role in ("platform_admin", "tenant_admin", "admin"):
        return "admin"
    if role in ("coach", "teacher"):
        return "teacher"
    return "student"


def _resolve_user_role(cur, user_id: str) -> tuple[str, str, str]:
    """Return `(tenant_id, ui_role, db_role)` from trusted `memberships` rows."""
    cur.execute(
        """
        SELECT tenant_id, role
        FROM memberships
        WHERE user_id = %s::uuid
        ORDER BY
            CASE role
                WHEN 'platform_admin' THEN 1
                WHEN 'tenant_admin' THEN 2
                WHEN 'coach' THEN 3
                ELSE 4
            END ASC,
            created_at ASC
        LIMIT 1;
        """,
        (user_id,),
    )
    row = cur.fetchone()
    if not row:
        return "00000000-0000-0000-0000-000000000001", "student", "learner"
    tenant_id, db_role = str(row[0]), str(row[1])
    return tenant_id, _map_membership_role(db_role), db_role


def _get_sha_secret() -> str:
    load_dotenv(BACKEND_DIR / ".env")
    secret = os.getenv("AUTH_SHA_SECRET")
    if not secret:
        raise RuntimeError("AUTH_SHA_SECRET is missing from backend/.env")
    return secret


def compute_user_sha_key(user_id: str, email: str) -> str:
    """Derive a deterministic keyed SHA-256 verification digest bound to user_id and email."""
    secret = _get_sha_secret().encode("utf-8")
    msg = f"{user_id.strip().lower()}:{email.strip().lower()}".encode("utf-8")
    return hmac.new(secret, msg, hashlib.sha256).hexdigest()


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000)
    return f"{salt.hex()}:{dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt_hex, dk_hex = stored_hash.split(":", 1)
        salt = bytes.fromhex(salt_hex)
        expected = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 200_000).hex()
        return hmac.compare_digest(expected, dk_hex)
    except Exception:
        return False


def _hash_otp(user_id: str, otp: str) -> str:
    secret = _get_sha_secret().encode("utf-8")
    return hmac.new(secret, f"{user_id}:{otp}".encode("utf-8"), hashlib.sha256).hexdigest()


def ensure_auth_columns() -> None:
    global _AUTH_COLUMNS_INITIALIZED
    if _AUTH_COLUMNS_INITIALIZED:
        return
    with _SCHEMA_INIT_LOCK:
        if _AUTH_COLUMNS_INITIALIZED:
            return
        with get_db_connection() as conn:
            cur = conn.cursor()
            cur.execute("SELECT to_regclass('public.users');")
            has_users = cur.fetchone()[0] is not None
        if not has_users:
            from seed import run_migration_and_seed

            run_migration_and_seed()
        with get_db_connection() as conn:
            cur = conn.cursor()
            cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS user_sha_key VARCHAR(128) NOT NULL DEFAULT '';")
            cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS is_verified BOOLEAN DEFAULT FALSE;")
            cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS otp_hash VARCHAR(128);")
            cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS otp_expires_at TIMESTAMPTZ;")
            cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS state VARCHAR(100);")
            cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS learning_mode VARCHAR(30) DEFAULT 'direct_english';")
            cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS active_pack VARCHAR(60) DEFAULT 'placement_engineering';")
            cur.execute("ALTER TABLE users ALTER COLUMN language TYPE VARCHAR(20);")
            conn.commit()
        _AUTH_COLUMNS_INITIALIZED = True


def register_user(
    email: str,
    password: str,
    name: str,
    language: str = "en-IN",
    age_band: str = "adult",
    state: str | None = None,
    learning_mode: str = "direct_english",
    active_pack: str = "placement_engineering",
) -> dict:
    clean_email = email.strip().lower()
    if len(password) < 6:
        raise ValueError("Password must be at least 6 characters long.")
    _, norm_lang = normalize_language_code(language)
    clean_mode = learning_mode if learning_mode in LEARNING_MODES else "direct_english"
    clean_pack = normalize_pack_id(active_pack)
    if clean_mode == "direct_english" and norm_lang != "en-IN":
        # If user explicitly picked a regional language, honor regional_bridge unless en-IN
        pass
    clean_state = state.strip() if state and state.strip() else None

    ensure_auth_columns()
    otp_code = f"{secrets.randbelow(900000) + 100000}"
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=10)

    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, is_verified, user_sha_key FROM users WHERE email = %s;", (clean_email,))
        existing = cur.fetchone()

        if existing:
            user_id = str(existing[0])
            is_verified = bool(existing[1])
            sha_key = existing[2] or compute_user_sha_key(user_id, clean_email)
            if is_verified:
                raise ValueError("An account with this email already exists. Please log in.")
            # Refresh pending verification OTP and password
            cur.execute(
                """
                UPDATE users
                SET password_hash = %s, name = %s, language = %s, state = %s, learning_mode = %s,
                    active_pack = %s, user_sha_key = %s, otp_hash = %s, otp_expires_at = %s
                WHERE id = %s;
                """,
                (hash_password(password), name.strip(), norm_lang, clean_state, clean_mode, clean_pack, sha_key, _hash_otp(user_id, otp_code), expires_at, user_id),
            )
            cur.execute(
                "INSERT INTO audit_logs (actor_id, action, target, details) VALUES (%s, %s, %s, %s);",
                (user_id, "user.register_otp_refreshed", clean_email, Jsonb({"sha_key_prefix": sha_key[:12]})),
            )
            conn.commit()
            return {
                "user_id": user_id,
                "email": clean_email,
                "name": name.strip(),
                "language": norm_lang,
                "state": clean_state,
                "learning_mode": clean_mode,
                "active_pack": clean_pack,
                "role": "student",
                "user_sha_key": sha_key,
                "otp_code": otp_code,
            }

        user_id = str(uuid.uuid4())
        sha_key = compute_user_sha_key(user_id, clean_email)
        pw_hash = hash_password(password)
        otp_digest = _hash_otp(user_id, otp_code)

        cur.execute(
            """
            INSERT INTO users (id, email, password_hash, name, language, state, learning_mode, active_pack, age_band, user_sha_key, is_verified, otp_hash, otp_expires_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, FALSE, %s, %s);
            """,
            (user_id, clean_email, pw_hash, name.strip(), norm_lang, clean_state, clean_mode, clean_pack, age_band, sha_key, otp_digest, expires_at),
        )

        # Create personal tenant workspace & learner membership
        tenant_id = str(uuid.uuid4())
        cur.execute(
            "INSERT INTO tenants (id, name, type) VALUES (%s, %s, 'personal');",
            (tenant_id, f"{name.strip()} Workspace"),
        )
        cur.execute(
            "INSERT INTO memberships (user_id, tenant_id, role) VALUES (%s, %s, 'learner');",
            (user_id, tenant_id),
        )
        cur.execute(
            "INSERT INTO audit_logs (tenant_id, actor_id, action, target, details) VALUES (%s, %s, %s, %s, %s);",
            (tenant_id, user_id, "user.register", clean_email, Jsonb({"sha_key_prefix": sha_key[:12], "state": clean_state, "language": norm_lang, "learning_mode": clean_mode, "active_pack": clean_pack})),
        )
        conn.commit()

    return {
        "user_id": user_id,
        "tenant_id": tenant_id,
        "email": clean_email,
        "name": name.strip(),
        "language": norm_lang,
        "state": clean_state,
        "learning_mode": clean_mode,
        "active_pack": clean_pack,
        "role": "student",
        "user_sha_key": sha_key,
        "otp_code": otp_code,
    }


def login_user(email: str, password: str) -> dict:
    clean_email = email.strip().lower()
    ensure_auth_columns()

    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT id, name, password_hash, user_sha_key, is_verified FROM users WHERE email = %s;",
            (clean_email,),
        )
        row = cur.fetchone()
        if not row:
            raise ValueError("Invalid email or password.")

        user_id, name, pw_hash, stored_sha, is_verified = str(row[0]), row[1], row[2], row[3], bool(row[4])
        if not verify_password(password, pw_hash):
            cur.execute(
                "INSERT INTO audit_logs (actor_id, action, target) VALUES (%s, %s, %s);",
                (user_id, "user.login_failed_password", clean_email),
            )
            conn.commit()
            raise ValueError("Invalid email or password.")

        expected_sha = compute_user_sha_key(user_id, clean_email)
        if not stored_sha or not hmac.compare_digest(stored_sha, expected_sha):
            cur.execute(
                "INSERT INTO audit_logs (actor_id, action, target) VALUES (%s, %s, %s);",
                (user_id, "security.login_sha_integrity_failed", clean_email),
            )
            conn.commit()
            raise PermissionError("User SHA integrity check failed.")

        otp_code = f"{secrets.randbelow(900000) + 100000}"
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=10)
        cur.execute(
            "UPDATE users SET otp_hash = %s, otp_expires_at = %s WHERE id = %s;",
            (_hash_otp(user_id, otp_code), expires_at, user_id),
        )
        cur.execute(
            "INSERT INTO audit_logs (actor_id, action, target) VALUES (%s, %s, %s);",
            (user_id, "user.login_otp_issued", clean_email),
        )
        conn.commit()

    return {
        "user_id": user_id,
        "email": clean_email,
        "name": name,
        "user_sha_key": stored_sha,
        "is_verified": is_verified,
        "otp_code": otp_code,
    }


def verify_otp(email: str, otp: str, provided_sha_key: str | None = None) -> dict:
    clean_email = email.strip().lower()
    ensure_auth_columns()
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT id, name, user_sha_key, otp_hash, otp_expires_at, language, state, learning_mode, age_band, active_pack FROM users WHERE email = %s;",
            (clean_email,),
        )
        row = cur.fetchone()
        if not row:
            raise ValueError("Account not found.")

        user_id, name, stored_sha, otp_hash, expires_at = str(row[0]), row[1], row[2], row[3], row[4]
        pref_lang, pref_state, pref_mode, pref_age = row[5] or "en-IN", row[6], row[7] or "direct_english", row[8] or "adult"
        pref_pack = normalize_pack_id(row[9])
        expected_sha = compute_user_sha_key(user_id, clean_email)
        if not stored_sha or not hmac.compare_digest(stored_sha, expected_sha):
            raise PermissionError("User SHA key mismatch in database.")
        if provided_sha_key is not None and not hmac.compare_digest(provided_sha_key, stored_sha):
            raise PermissionError("Provided SHA key does not match user ID.")

        if not otp_hash or not expires_at or datetime.now(timezone.utc) > expires_at:
            raise ValueError("OTP has expired. Please request a new code.")

        if not hmac.compare_digest(_hash_otp(user_id, otp.strip()), otp_hash):
            cur.execute(
                "INSERT INTO audit_logs (actor_id, action, target) VALUES (%s, %s, %s);",
                (user_id, "user.otp_failed", clean_email),
            )
            conn.commit()
            raise ValueError("Incorrect OTP code.")

        cur.execute(
            "UPDATE users SET is_verified = TRUE, otp_hash = NULL, otp_expires_at = NULL WHERE id = %s;",
            (user_id,),
        )
        tenant_id, ui_role, db_role = _resolve_user_role(cur, user_id)
        cur.execute(
            "INSERT INTO audit_logs (actor_id, action, target) VALUES (%s, %s, %s);",
            (user_id, "user.verified", clean_email),
        )
        conn.commit()
    invalidate_user_auth_cache(user_id)

    return {
        "verified": True,
        "user_id": user_id,
        "tenant_id": tenant_id,
        "email": clean_email,
        "name": name,
        "language": pref_lang,
        "state": pref_state,
        "learning_mode": pref_mode,
        "age_band": pref_age,
        "active_pack": pref_pack,
        "role": ui_role,
        "db_role": db_role,
        "user_sha_key": stored_sha,
    }


def resend_otp(email: str) -> dict:
    """Refresh and issue a fresh 6-digit OTP for an existing account after SHA integrity verification."""
    clean_email = email.strip().lower()
    ensure_auth_columns()

    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT id, name, user_sha_key, is_verified FROM users WHERE email = %s;",
            (clean_email,),
        )
        row = cur.fetchone()
        if not row:
            raise ValueError("Account not found.")

        user_id, name, stored_sha, is_verified = str(row[0]), row[1], row[2], bool(row[3])
        expected_sha = compute_user_sha_key(user_id, clean_email)
        if not stored_sha or not hmac.compare_digest(stored_sha, expected_sha):
            raise PermissionError("User SHA key mismatch in database.")

        otp_code = f"{secrets.randbelow(900000) + 100000}"
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=10)
        cur.execute(
            "UPDATE users SET otp_hash = %s, otp_expires_at = %s WHERE id = %s;",
            (_hash_otp(user_id, otp_code), expires_at, user_id),
        )
        cur.execute(
            "INSERT INTO audit_logs (actor_id, action, target) VALUES (%s, %s, %s);",
            (user_id, "user.otp_resent", clean_email),
        )
        conn.commit()

    return {
        "user_id": user_id,
        "email": clean_email,
        "name": name,
        "user_sha_key": stored_sha,
        "is_verified": is_verified,
        "otp_code": otp_code,
    }


def verify_user_sha_access(user_id: str, provided_sha_key: str) -> dict:
    """Strictly verify that `user_id` exists, is verified, and matches `provided_sha_key` in DB."""
    if not user_id or not provided_sha_key:
        raise PermissionError("Both user_id and user_sha_key are required.")

    cache_key = f"auth:verified:{user_id}"
    cached = cache_get_json(cache_key)
    if (
        isinstance(cached, dict)
        and cached.get("user_sha_key")
        and hmac.compare_digest(provided_sha_key, cached["user_sha_key"])
        and hmac.compare_digest(cached["user_sha_key"], compute_user_sha_key(user_id, cached["email"]))
    ):
        return {
            "authorized": True,
            "user_id": user_id,
            "tenant_id": cached["tenant_id"],
            "email": cached["email"],
            "name": cached["name"],
            "language": cached.get("language", "en-IN"),
            "state": cached.get("state"),
            "learning_mode": cached.get("learning_mode", "direct_english"),
            "age_band": cached.get("age_band", "adult"),
            "active_pack": cached.get("active_pack", "placement_engineering"),
            "role": cached.get("role", "student"),
            "db_role": cached.get("db_role", "learner"),
            "user_sha_key": cached["user_sha_key"],
        }

    ensure_auth_columns()
    with get_db_connection() as conn:
        cur = conn.cursor()
        try:
            cur.execute(
                "SELECT email, name, user_sha_key, is_verified, language, state, learning_mode, age_band, active_pack FROM users WHERE id = %s::uuid;",
                (user_id,),
            )
        except Exception as exc:
            raise PermissionError("Malformed user_id.") from exc

        row = cur.fetchone()
        if not row:
            raise PermissionError("User not found — access denied.")

        email, name, stored_sha, is_verified = row[0], row[1], row[2], bool(row[3])
        pref_lang, pref_state, pref_mode, pref_age = row[4] or "en-IN", row[5], row[6] or "direct_english", row[7] or "adult"
        pref_pack = normalize_pack_id(row[8])
        expected_sha = compute_user_sha_key(user_id, email)

        sha_ok = (
            bool(stored_sha)
            and hmac.compare_digest(provided_sha_key, stored_sha)
            and hmac.compare_digest(stored_sha, expected_sha)
        )
        if not sha_ok or not is_verified:
            cur.execute(
                "INSERT INTO audit_logs (actor_id, action, target, details) VALUES (%s, %s, %s, %s);",
                (user_id, "security.sha_access_denied", email, Jsonb({"is_verified": is_verified, "sha_ok": sha_ok})),
            )
            conn.commit()
            raise PermissionError("SHA key mismatch or unverified account — access denied.")

        cur.execute(
            "SELECT tenant_id, role FROM memberships WHERE user_id = %s::uuid ORDER BY CASE role WHEN 'platform_admin' THEN 1 WHEN 'tenant_admin' THEN 2 WHEN 'coach' THEN 3 ELSE 4 END ASC, created_at ASC LIMIT 1;",
            (user_id,),
        )
        m_row = cur.fetchone()
        if m_row:
            tenant_id = str(m_row[0])
            db_role = str(m_row[1])
            ui_role = _map_membership_role(db_role)
        else:
            tenant_id = "00000000-0000-0000-0000-000000000001"
            db_role = "learner"
            ui_role = "student"
            cur.execute(
                "INSERT INTO memberships (user_id, tenant_id, role) VALUES (%s::uuid, %s::uuid, 'learner') ON CONFLICT DO NOTHING;",
                (user_id, tenant_id),
            )
            conn.commit()

    result = {
        "authorized": True,
        "user_id": user_id,
        "tenant_id": tenant_id,
        "email": email,
        "name": name,
        "language": pref_lang,
        "state": pref_state,
        "learning_mode": pref_mode,
        "age_band": pref_age,
        "active_pack": pref_pack,
        "role": ui_role,
        "db_role": db_role,
        "user_sha_key": stored_sha,
    }
    cache_set_json(cache_key, result, ttl_s=60)
    return result


def update_user_preferences(
    *,
    user_id: str,
    state: str | None = None,
    language: str = "en-IN",
    learning_mode: str = "direct_english",
    active_pack: str | None = None,
) -> dict:
    """Persist learner's Indian state, preferred language, learning mode, and active pack."""
    ensure_auth_columns()
    _, norm_lang = normalize_language_code(language)
    clean_mode = learning_mode if learning_mode in LEARNING_MODES else "direct_english"
    clean_state = state.strip() if state and state.strip() else None
    clean_pack = normalize_pack_id(active_pack) if active_pack is not None else None

    with get_db_connection() as conn:
        cur = conn.cursor()
        if clean_pack is not None:
            cur.execute(
                """
                UPDATE users
                SET state = COALESCE(%s, state), language = %s, learning_mode = %s, active_pack = %s
                WHERE id = %s::uuid
                RETURNING id, email, name, language, state, learning_mode, age_band, active_pack;
                """,
                (clean_state, norm_lang, clean_mode, clean_pack, user_id),
            )
        else:
            cur.execute(
                """
                UPDATE users
                SET state = %s, language = %s, learning_mode = %s
                WHERE id = %s::uuid
                RETURNING id, email, name, language, state, learning_mode, age_band, active_pack;
                """,
                (clean_state, norm_lang, clean_mode, user_id),
            )
        row = cur.fetchone()
        if not row:
            raise ValueError("User not found.")
        _, ui_role, _ = _resolve_user_role(cur, user_id)
        cur.execute(
            "INSERT INTO audit_logs (actor_id, action, target, details) VALUES (%s::uuid, %s, %s, %s);",
            (user_id, "user.preferences_updated", row[1], Jsonb({"state": row[4], "language": row[3], "learning_mode": row[5], "active_pack": row[7]})),
        )
        conn.commit()
    invalidate_user_auth_cache(user_id)

    return {
        "user_id": str(row[0]),
        "email": row[1],
        "name": row[2],
        "language": row[3],
        "state": row[4],
        "learning_mode": row[5],
        "age_band": row[6] or "adult",
        "active_pack": normalize_pack_id(row[7]),
        "role": ui_role,
    }
