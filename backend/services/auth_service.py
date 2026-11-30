"""Authentication, Salted Password Hashing, OTP, and User-ID SHA-256 Verification."""
from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from dotenv import load_dotenv
from psycopg.types.json import Jsonb

from services.db import get_db_connection

BACKEND_DIR = Path(__file__).resolve().parent.parent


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
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS user_sha_key VARCHAR(128) NOT NULL DEFAULT '';")
        cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS is_verified BOOLEAN DEFAULT FALSE;")
        cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS otp_hash VARCHAR(128);")
        cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS otp_expires_at TIMESTAMPTZ;")
        conn.commit()


def register_user(
    email: str,
    password: str,
    name: str,
    language: str = "en",
    age_band: str = "adult",
) -> dict:
    clean_email = email.strip().lower()
    if len(password) < 6:
        raise ValueError("Password must be at least 6 characters long.")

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
                SET password_hash = %s, name = %s, user_sha_key = %s, otp_hash = %s, otp_expires_at = %s
                WHERE id = %s;
                """,
                (hash_password(password), name.strip(), sha_key, _hash_otp(user_id, otp_code), expires_at, user_id),
            )
            cur.execute(
                "INSERT INTO audit_logs (actor_id, action, target, details) VALUES (%s, %s, %s, %s);",
                (user_id, "user.register_otp_refreshed", clean_email, Jsonb({"sha_key_prefix": sha_key[:12]})),
            )
            conn.commit()
            return {"user_id": user_id, "email": clean_email, "name": name.strip(), "user_sha_key": sha_key, "otp_code": otp_code}

        user_id = str(uuid.uuid4())
        sha_key = compute_user_sha_key(user_id, clean_email)
        pw_hash = hash_password(password)
        otp_digest = _hash_otp(user_id, otp_code)

        cur.execute(
            """
            INSERT INTO users (id, email, password_hash, name, language, age_band, user_sha_key, is_verified, otp_hash, otp_expires_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, FALSE, %s, %s);
            """,
            (user_id, clean_email, pw_hash, name.strip(), language, age_band, sha_key, otp_digest, expires_at),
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
            (tenant_id, user_id, "user.register", clean_email, Jsonb({"sha_key_prefix": sha_key[:12]})),
        )
        conn.commit()

    return {
        "user_id": user_id,
        "tenant_id": tenant_id,
        "email": clean_email,
        "name": name.strip(),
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
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT id, name, user_sha_key, otp_hash, otp_expires_at FROM users WHERE email = %s;",
            (clean_email,),
        )
        row = cur.fetchone()
        if not row:
            raise ValueError("Account not found.")

        user_id, name, stored_sha, otp_hash, expires_at = str(row[0]), row[1], row[2], row[3], row[4]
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
        cur.execute(
            "INSERT INTO audit_logs (actor_id, action, target) VALUES (%s, %s, %s);",
            (user_id, "user.verified", clean_email),
        )
        conn.commit()

    return {
        "verified": True,
        "user_id": user_id,
        "email": clean_email,
        "name": name,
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
    """Strictly verify that `user_id` exists, is verified, and matches `provided_sha_key` in Neon."""
    if not user_id or not provided_sha_key:
        raise PermissionError("Both user_id and user_sha_key are required.")

    with get_db_connection() as conn:
        cur = conn.cursor()
        try:
            cur.execute(
                "SELECT email, name, user_sha_key, is_verified FROM users WHERE id = %s::uuid;",
                (user_id,),
            )
        except Exception as exc:
            raise PermissionError("Malformed user_id.") from exc

        row = cur.fetchone()
        if not row:
            raise PermissionError("User not found — access denied.")

        email, name, stored_sha, is_verified = row[0], row[1], row[2], bool(row[3])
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
            "SELECT tenant_id FROM memberships WHERE user_id = %s::uuid ORDER BY created_at ASC LIMIT 1;",
            (user_id,),
        )
        m_row = cur.fetchone()
        if m_row:
            tenant_id = str(m_row[0])
        else:
            tenant_id = "00000000-0000-0000-0000-000000000001"
            cur.execute(
                "INSERT INTO memberships (user_id, tenant_id, role) VALUES (%s::uuid, %s::uuid, 'learner') ON CONFLICT DO NOTHING;",
                (user_id, tenant_id),
            )
            conn.commit()

    return {
        "authorized": True,
        "user_id": user_id,
        "tenant_id": tenant_id,
        "email": email,
        "name": name,
        "user_sha_key": stored_sha,
    }
