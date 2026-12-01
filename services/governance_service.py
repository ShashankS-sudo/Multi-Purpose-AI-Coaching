"""Multi-tenant governance, onboarding, consent/privacy, cohort coach, admin console, and pilot feedback service."""
from __future__ import annotations

import csv
import io
import uuid
from typing import Optional

from psycopg.types.json import Jsonb

from services.db import get_db_connection

DEFAULT_PACK_ID = "placement_engineering"
DEFAULT_PACK_VERSION = "1.0.0"
VALID_PACKS = ("placement_engineering", "adult_english")
VALID_ROLES = ("learner", "coach", "tenant_admin", "platform_admin")
VALID_FEEDBACK_KINDS = ("confidence_before", "confidence_after", "satisfaction", "ai_answer_rating")


def get_user_roles(user_id: str, tenant_id: str) -> list[str]:
    """Return all roles assigned to `user_id` inside `tenant_id`."""
    with get_db_connection(tenant_id="__system__") as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT role FROM memberships WHERE user_id = %s::uuid AND tenant_id = %s::uuid ORDER BY role;",
            (user_id, tenant_id),
        )
        return [r[0] for r in cur.fetchall()]


def require_role(user_id: str, tenant_id: str, allowed_roles: tuple[str, ...]) -> list[str]:
    """Verify the authenticated user holds at least one role from `allowed_roles` in `tenant_id`."""
    roles = get_user_roles(user_id, tenant_id)
    if not any(r in allowed_roles for r in roles):
        raise PermissionError(
            f"Requires one of roles {list(allowed_roles)} in current tenant (user roles: {roles or ['none']})."
        )
    return roles


def set_workspace_role(user_id: str, tenant_id: str, role: str, enabled: bool = True) -> dict:
    """Toggle a workspace role (`coach` or `tenant_admin`).

    Permitted when the tenant is a `personal` workspace owned by `user_id` (pilot self-serve testing)
    or when the caller already holds `tenant_admin` / `platform_admin`.
    """
    if role not in VALID_ROLES:
        raise ValueError(f"Unsupported role '{role}'. Must be one of {VALID_ROLES}.")
    if role == "learner" and not enabled:
        raise ValueError("The base 'learner' role cannot be removed.")

    with get_db_connection(tenant_id="__system__") as conn:
        cur = conn.cursor()
        cur.execute("SELECT type, name FROM tenants WHERE id = %s::uuid;", (tenant_id,))
        t_row = cur.fetchone()
        if not t_row:
            raise ValueError("Tenant not found.")
        tenant_type, tenant_name = t_row[0], t_row[1]

        cur.execute(
            "SELECT role FROM memberships WHERE user_id = %s::uuid AND tenant_id = %s::uuid;",
            (user_id, tenant_id),
        )
        current_roles = [r[0] for r in cur.fetchall()]
        is_admin = any(r in ("tenant_admin", "platform_admin") for r in current_roles)
        if tenant_type != "personal" and not is_admin:
            raise PermissionError("Only tenant admins can change roles in an organizational tenant.")
        if role == "platform_admin" and not is_admin:
            raise PermissionError("Cannot self-assign platform_admin.")

        if enabled:
            cur.execute(
                "INSERT INTO memberships (user_id, tenant_id, role) VALUES (%s::uuid, %s::uuid, %s) ON CONFLICT DO NOTHING;",
                (user_id, tenant_id, role),
            )
        else:
            cur.execute(
                "DELETE FROM memberships WHERE user_id = %s::uuid AND tenant_id = %s::uuid AND role = %s;",
                (user_id, tenant_id, role),
            )

        cur.execute(
            "INSERT INTO audit_logs (tenant_id, actor_id, action, target, details) VALUES (%s::uuid, %s::uuid, %s, %s, %s);",
            (tenant_id, user_id, "governance.role_updated", role, Jsonb({"enabled": enabled})),
        )
        conn.commit()

    return {
        "tenant_id": tenant_id,
        "tenant_name": tenant_name,
        "tenant_type": tenant_type,
        "roles": get_user_roles(user_id, tenant_id),
    }


def _ensure_default_tenant_packs(cur, tenant_id: str) -> None:
    """Seed default pack entitlements for a tenant on first inspection."""
    for pid in VALID_PACKS:
        cur.execute(
            """
            INSERT INTO tenant_packs (tenant_id, pack_id, pinned_version, enabled)
            VALUES (%s::uuid, %s, %s, TRUE)
            ON CONFLICT (tenant_id, pack_id) DO NOTHING;
            """,
            (tenant_id, pid, DEFAULT_PACK_VERSION),
        )


def get_profile_and_governance(user_id: str, tenant_id: str, pack_id: str = DEFAULT_PACK_ID) -> dict:
    """Return onboarding profile, active consents, deletion requests, roles, and recent feedback."""
    if pack_id not in VALID_PACKS:
        pack_id = DEFAULT_PACK_ID

    with get_db_connection(tenant_id="__system__") as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT email, name, language, age_band, created_at FROM users WHERE id = %s::uuid;",
            (user_id,),
        )
        u_row = cur.fetchone()
        if not u_row:
            raise ValueError("User not found.")

        cur.execute(
            "SELECT name, type, settings FROM tenants WHERE id = %s::uuid;",
            (tenant_id,),
        )
        t_row = cur.fetchone()
        tenant_name, tenant_type, tenant_settings = (t_row[0], t_row[1], t_row[2] or {}) if t_row else ("Workspace", "personal", {})

        cur.execute(
            "SELECT role FROM memberships WHERE user_id = %s::uuid AND tenant_id = %s::uuid ORDER BY role;",
            (user_id, tenant_id),
        )
        roles = [r[0] for r in cur.fetchall()]

    with get_db_connection(tenant_id=tenant_id) as conn:
        cur = conn.cursor()
        _ensure_default_tenant_packs(cur, tenant_id)
        conn.commit()

        cur.execute(
            """
            SELECT goal, daily_minutes, language, pack_specific_extras, starting_level, updated_at
            FROM learner_profiles
            WHERE user_id = %s::uuid AND pack_id = %s;
            """,
            (user_id, pack_id),
        )
        p_row = cur.fetchone()

        cur.execute(
            """
            SELECT DISTINCT ON (consent_type)
                id, consent_type, version, granted_at, granted_by_guardian, revoked_at
            FROM consents
            WHERE user_id = %s::uuid AND pack_id = %s
            ORDER BY consent_type, granted_at DESC;
            """,
            (user_id, pack_id),
        )
        consent_rows = cur.fetchall()

        cur.execute(
            """
            SELECT id, requested_at, completed_at
            FROM deletion_requests
            WHERE user_id = %s::uuid
            ORDER BY requested_at DESC
            LIMIT 5;
            """,
            (user_id,),
        )
        deletion_rows = cur.fetchall()

        cur.execute(
            """
            SELECT feedback_kind, score, comment, created_at
            FROM feedback_responses
            WHERE user_id = %s::uuid AND pack_id = %s
            ORDER BY created_at DESC
            LIMIT 12;
            """,
            (user_id, pack_id),
        )
        fb_rows = cur.fetchall()

    extras = (p_row[3] or {}) if p_row else {}
    return {
        "user": {
            "user_id": user_id,
            "email": u_row[0],
            "name": u_row[1],
            "language": u_row[2] or "en",
            "age_band": u_row[3] or "adult",
            "created_at": u_row[4].isoformat() if u_row[4] else None,
        },
        "tenant": {
            "tenant_id": tenant_id,
            "name": tenant_name,
            "type": tenant_type,
            "settings": tenant_settings,
        },
        "roles": roles,
        "pack_id": pack_id,
        "profile": {
            "goal": p_row[0] if p_row else "Software Development Engineer (SDE)",
            "daily_minutes": int(p_row[1]) if p_row and p_row[1] is not None else 45,
            "language": p_row[2] if p_row else (u_row[2] or "en"),
            "target_role": extras.get("target_role", "Full-Stack / Backend SDE"),
            "branch": extras.get("branch", "Computer Science & Engineering"),
            "graduation_year": extras.get("graduation_year", "2027"),
            "starting_level": p_row[4] if p_row else "intermediate",
            "updated_at": p_row[5].isoformat() if p_row and p_row[5] else None,
        },
        "consents": [
            {
                "id": str(r[0]),
                "consent_type": r[1],
                "version": r[2],
                "granted": r[5] is None,
                "granted_at": r[3].isoformat() if r[3] else None,
                "granted_by_guardian": bool(r[4]),
                "revoked_at": r[5].isoformat() if r[5] else None,
            }
            for r in consent_rows
        ],
        "deletion_requests": [
            {
                "id": str(r[0]),
                "requested_at": r[1].isoformat() if r[1] else None,
                "completed_at": r[2].isoformat() if r[2] else None,
                "status": "completed" if r[2] else "pending_review",
            }
            for r in deletion_rows
        ],
        "recent_feedback": [
            {
                "feedback_kind": r[0],
                "score": int(r[1]),
                "comment": r[2],
                "created_at": r[3].isoformat() if r[3] else None,
            }
            for r in fb_rows
        ],
    }


def upsert_learner_profile(
    user_id: str,
    tenant_id: str,
    goal: str,
    daily_minutes: int,
    target_role: str = "SDE / Software Engineer",
    branch: str = "CSE",
    graduation_year: str = "2027",
    starting_level: str = "intermediate",
    language: str = "en",
    pack_id: str = DEFAULT_PACK_ID,
) -> dict:
    """Create or update learner onboarding profile inside strict RLS tenant context."""
    if pack_id not in VALID_PACKS:
        raise ValueError(f"Unsupported pack_id '{pack_id}'.")
    clamped_minutes = max(10, min(int(daily_minutes), 480))
    clean_goal = (goal or "Campus Placement Prep").strip()[:100]
    clean_level = starting_level if starting_level in ("beginner", "intermediate", "advanced") else "intermediate"
    clean_lang = language if language in ("en", "hi", "kn") else "en"

    extras = {
        "target_role": (target_role or "Software Engineer").strip()[:100],
        "branch": (branch or "CSE").strip()[:80],
        "graduation_year": (graduation_year or "2027").strip()[:20],
    }

    with get_db_connection(tenant_id=tenant_id) as conn:
        cur = conn.cursor()
        _ensure_default_tenant_packs(cur, tenant_id)
        cur.execute(
            """
            INSERT INTO learner_profiles (
                user_id, tenant_id, pack_id, pinned_version, goal,
                daily_minutes, language, pack_specific_extras, starting_level, updated_at
            )
            VALUES (%s::uuid, %s::uuid, %s, %s, %s, %s, %s, %s, %s, NOW())
            ON CONFLICT (user_id, pack_id) DO UPDATE SET
                tenant_id = EXCLUDED.tenant_id,
                goal = EXCLUDED.goal,
                daily_minutes = EXCLUDED.daily_minutes,
                language = EXCLUDED.language,
                pack_specific_extras = EXCLUDED.pack_specific_extras,
                starting_level = EXCLUDED.starting_level,
                updated_at = NOW();
            """,
            (
                user_id,
                tenant_id,
                pack_id,
                DEFAULT_PACK_VERSION,
                clean_goal,
                clamped_minutes,
                clean_lang,
                Jsonb(extras),
                clean_level,
            ),
        )
        conn.commit()

    with get_db_connection(tenant_id="__system__") as conn:
        cur = conn.cursor()
        cur.execute("UPDATE users SET language = %s WHERE id = %s::uuid;", (clean_lang, user_id))
        cur.execute(
            "INSERT INTO audit_logs (tenant_id, actor_id, action, target, details) VALUES (%s::uuid, %s::uuid, %s, %s, %s);",
            (
                tenant_id,
                user_id,
                "profile.updated",
                pack_id,
                Jsonb({"goal": clean_goal, "daily_minutes": clamped_minutes, "target_role": extras["target_role"]}),
            ),
        )
        conn.commit()

    return get_profile_and_governance(user_id=user_id, tenant_id=tenant_id, pack_id=pack_id)


def record_consent(
    user_id: str,
    tenant_id: str,
    consent_type: str,
    granted: bool = True,
    pack_id: str = DEFAULT_PACK_ID,
    version: str = "1.0",
    granted_by_guardian: bool = False,
) -> dict:
    """Grant or revoke explicit consent and record audit trail."""
    clean_type = (consent_type or "").strip()
    if not clean_type or len(clean_type) > 100:
        raise ValueError("consent_type must be a non-empty string up to 100 chars.")

    with get_db_connection(tenant_id=tenant_id) as conn:
        cur = conn.cursor()
        if granted:
            consent_id = str(uuid.uuid4())
            cur.execute(
                """
                INSERT INTO consents (id, tenant_id, user_id, pack_id, consent_type, version, granted_at, granted_by_guardian, revoked_at)
                VALUES (%s::uuid, %s::uuid, %s::uuid, %s, %s, %s, NOW(), %s, NULL);
                """,
                (consent_id, tenant_id, user_id, pack_id, clean_type, version, bool(granted_by_guardian)),
            )
        else:
            cur.execute(
                """
                UPDATE consents
                SET revoked_at = NOW()
                WHERE user_id = %s::uuid AND pack_id = %s AND consent_type = %s AND revoked_at IS NULL;
                """,
                (user_id, pack_id, clean_type),
            )
            consent_id = None
        conn.commit()

    with get_db_connection(tenant_id="__system__") as conn:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO audit_logs (tenant_id, actor_id, action, target, details) VALUES (%s::uuid, %s::uuid, %s, %s, %s);",
            (
                tenant_id,
                user_id,
                "consent.granted" if granted else "consent.revoked",
                clean_type,
                Jsonb({"version": version, "pack_id": pack_id, "granted_by_guardian": granted_by_guardian}),
            ),
        )
        conn.commit()

    return {"consent_id": consent_id, "consent_type": clean_type, "granted": granted, "version": version}


def request_account_deletion(user_id: str, tenant_id: str, reason: str = "") -> dict:
    """Submit a formal data/account deletion request (Section 11)."""
    req_id = str(uuid.uuid4())
    with get_db_connection(tenant_id=tenant_id) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO deletion_requests (id, tenant_id, user_id, requested_at)
            VALUES (%s::uuid, %s::uuid, %s::uuid, NOW())
            RETURNING requested_at;
            """,
            (req_id, tenant_id, user_id),
        )
        requested_at = cur.fetchone()[0]
        conn.commit()

    with get_db_connection(tenant_id="__system__") as conn:
        cur = conn.cursor()
        cur.execute(
            "INSERT INTO audit_logs (tenant_id, actor_id, action, target, details) VALUES (%s::uuid, %s::uuid, %s, %s, %s);",
            (tenant_id, user_id, "privacy.deletion_requested", req_id, Jsonb({"reason": (reason or "")[:300]})),
        )
        conn.commit()

    return {
        "request_id": req_id,
        "status": "pending_review",
        "requested_at": requested_at.isoformat() if requested_at else None,
        "message": "Account & personal telemetry deletion request logged in audit trail.",
    }


def submit_feedback(
    user_id: str,
    tenant_id: str,
    feedback_kind: str,
    score: int,
    comment: str = "",
    pack_id: str = DEFAULT_PACK_ID,
) -> dict:
    """Persist one Section 14 pilot evaluation rating (1–5) into feedback_responses."""
    if feedback_kind not in VALID_FEEDBACK_KINDS:
        raise ValueError(f"feedback_kind must be one of {VALID_FEEDBACK_KINDS}.")
    if int(score) < 1 or int(score) > 5:
        raise ValueError("score must be between 1 and 5.")

    fb_id = str(uuid.uuid4())
    with get_db_connection(tenant_id=tenant_id) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO feedback_responses (id, tenant_id, user_id, pack_id, feedback_kind, score, comment, created_at)
            VALUES (%s::uuid, %s::uuid, %s::uuid, %s, %s, %s, %s, NOW())
            RETURNING created_at;
            """,
            (fb_id, tenant_id, user_id, pack_id, feedback_kind, int(score), (comment or "").strip()[:500] or None),
        )
        created_at = cur.fetchone()[0]
        conn.commit()

    return {
        "id": fb_id,
        "feedback_kind": feedback_kind,
        "score": int(score),
        "comment": (comment or "").strip()[:500] or None,
        "created_at": created_at.isoformat() if created_at else None,
    }


def submit_feedback_batch(
    user_id: str,
    tenant_id: str,
    ratings: dict[str, int],
    comment: str = "",
    pack_id: str = DEFAULT_PACK_ID,
) -> dict:
    """Persist multiple post-session pilot ratings (confidence_before, confidence_after, satisfaction, ai_answer_rating)."""
    saved = []
    for kind, raw_score in ratings.items():
        if raw_score is None:
            continue
        saved.append(
            submit_feedback(
                user_id=user_id,
                tenant_id=tenant_id,
                feedback_kind=kind,
                score=int(raw_score),
                comment=comment if not saved else "",
                pack_id=pack_id,
            )
        )
    if not saved:
        raise ValueError("Provide at least one rating between 1 and 5.")
    return {"saved_count": len(saved), "entries": saved}


def create_cohort(user_id: str, tenant_id: str, name: str) -> dict:
    """Create a cohort in `tenant_id` and assign the creator as a cohort coach."""
    require_role(user_id, tenant_id, ("coach", "tenant_admin", "platform_admin"))
    clean_name = (name or "").strip()
    if len(clean_name) < 2:
        raise ValueError("Cohort name must be at least 2 characters.")

    cohort_id = str(uuid.uuid4())
    with get_db_connection(tenant_id=tenant_id) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO cohorts (id, tenant_id, name, created_at)
            VALUES (%s::uuid, %s::uuid, %s, NOW())
            RETURNING created_at;
            """,
            (cohort_id, tenant_id, clean_name[:120]),
        )
        created_at = cur.fetchone()[0]
        cur.execute(
            """
            INSERT INTO cohort_coaches (cohort_id, coach_user_id, tenant_id)
            VALUES (%s::uuid, %s::uuid, %s::uuid)
            ON CONFLICT DO NOTHING;
            """,
            (cohort_id, user_id, tenant_id),
        )
        cur.execute(
            """
            INSERT INTO cohort_members (cohort_id, user_id, tenant_id)
            VALUES (%s::uuid, %s::uuid, %s::uuid)
            ON CONFLICT DO NOTHING;
            """,
            (cohort_id, user_id, tenant_id),
        )
        conn.commit()

    return {
        "id": cohort_id,
        "tenant_id": tenant_id,
        "name": clean_name[:120],
        "created_at": created_at.isoformat() if created_at else None,
    }


def list_cohorts(user_id: str, tenant_id: str) -> list[dict]:
    """List cohorts visible in `tenant_id` under strict PostgreSQL RLS."""
    require_role(user_id, tenant_id, ("coach", "tenant_admin", "platform_admin"))
    with get_db_connection(tenant_id=tenant_id) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT c.id, c.name, c.created_at, COUNT(DISTINCT cm.user_id) AS member_count
            FROM cohorts c
            LEFT JOIN cohort_members cm ON cm.cohort_id = c.id
            GROUP BY c.id, c.name, c.created_at
            ORDER BY c.created_at DESC;
            """
        )
        return [
            {
                "id": str(r[0]),
                "name": r[1],
                "created_at": r[2].isoformat() if r[2] else None,
                "member_count": int(r[3] or 0),
            }
            for r in cur.fetchall()
        ]


def enroll_cohort_member(user_id: str, tenant_id: str, cohort_id: str, member_email: str) -> dict:
    """Enroll a tenant user into `cohort_id` (enforces same-tenant boundary for safety)."""
    require_role(user_id, tenant_id, ("coach", "tenant_admin", "platform_admin"))
    clean_email = (member_email or "").strip().lower()
    if not clean_email:
        raise ValueError("Member email is required.")

    # Verify cohort exists in current tenant under RLS
    with get_db_connection(tenant_id=tenant_id) as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, name FROM cohorts WHERE id = %s::uuid;", (cohort_id,))
        c_row = cur.fetchone()
        if not c_row:
            raise PermissionError("Cohort not found in your current tenant.")
        cohort_name = c_row[1]

    # Look up target user & confirm membership inside same tenant
    with get_db_connection(tenant_id="__system__") as conn:
        cur = conn.cursor()
        cur.execute("SELECT id, name, email FROM users WHERE email = %s;", (clean_email,))
        u_row = cur.fetchone()
        if not u_row:
            raise ValueError(f"No user registered with email '{clean_email}'.")
        target_uid, target_name, target_email = str(u_row[0]), u_row[1], u_row[2]

        cur.execute(
            "SELECT 1 FROM memberships WHERE user_id = %s::uuid AND tenant_id = %s::uuid LIMIT 1;",
            (target_uid, tenant_id),
        )
        in_tenant = cur.fetchone() is not None

        if not in_tenant:
            # Allow tenant_admin/platform_admin of an organizational tenant to onboard a user into the tenant;
            # never allow silently pulling a user from another tenant without admin role.
            caller_roles = get_user_roles(user_id, tenant_id)
            cur.execute("SELECT type FROM tenants WHERE id = %s::uuid;", (tenant_id,))
            t_type = cur.fetchone()[0]
            if t_type == "personal" or not any(r in ("tenant_admin", "platform_admin") for r in caller_roles):
                raise PermissionError(
                    "Cross-tenant enrollment blocked: user belongs to a different tenant workspace."
                )
            cur.execute(
                "INSERT INTO memberships (user_id, tenant_id, role) VALUES (%s::uuid, %s::uuid, 'learner') ON CONFLICT DO NOTHING;",
                (target_uid, tenant_id),
            )
            conn.commit()

    with get_db_connection(tenant_id=tenant_id) as conn:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO cohort_members (cohort_id, user_id, tenant_id)
            VALUES (%s::uuid, %s::uuid, %s::uuid)
            ON CONFLICT (cohort_id, user_id) DO NOTHING;
            """,
            (cohort_id, target_uid, tenant_id),
        )
        conn.commit()

    return {
        "cohort_id": cohort_id,
        "cohort_name": cohort_name,
        "user_id": target_uid,
        "name": target_name,
        "email": target_email,
    }


def _evaluate_support_flag(readiness: float, avg_mastery: float, total_attempts: int) -> tuple[bool, str]:
    """Documented Cohort Support Rule: flag learner if zero practice or score < 50%."""
    if total_attempts == 0:
        return True, "No diagnostic or practice attempts recorded yet"
    if readiness < 50.0 or avg_mastery < 50.0:
        return True, f"Mastery ({avg_mastery:.1f}%) or Readiness ({readiness:.1f}%) below 50% threshold"
    return False, "On track"


def get_coach_dashboard(user_id: str, tenant_id: str, cohort_id: Optional[str] = None) -> dict:
    """Build Coach Cohort Analytics (E9 P1): readiness distribution, weak topics, support flags."""
    require_role(user_id, tenant_id, ("coach", "tenant_admin", "platform_admin"))
    cohorts = list_cohorts(user_id, tenant_id)

    selected_cohort = None
    if cohort_id:
        selected_cohort = next((c for c in cohorts if c["id"] == cohort_id), None)
        if not selected_cohort:
            raise PermissionError("Requested cohort does not belong to current tenant.")
    elif cohorts:
        selected_cohort = cohorts[0]

    with get_db_connection(tenant_id=tenant_id) as conn:
        cur = conn.cursor()
        if selected_cohort:
            cur.execute(
                "SELECT user_id FROM cohort_members WHERE cohort_id = %s::uuid ORDER BY joined_at ASC;",
                (selected_cohort["id"],),
            )
            member_ids = [str(r[0]) for r in cur.fetchall()]
        else:
            member_ids = []

    if not member_ids:
        with get_db_connection(tenant_id="__system__") as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT DISTINCT user_id FROM memberships WHERE tenant_id = %s::uuid ORDER BY user_id;",
                (tenant_id,),
            )
            member_ids = [str(r[0]) for r in cur.fetchall()]

    user_meta: dict[str, dict] = {}
    if member_ids:
        with get_db_connection(tenant_id="__system__") as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT id, name, email FROM users WHERE id = ANY(%s::uuid[]);",
                (member_ids,),
            )
            for uid, uname, uemail in cur.fetchall():
                user_meta[str(uid)] = {"name": uname, "email": uemail}

    learners = []
    weak_topics = []
    buckets = {
        "needs_support_0_29": 0,
        "at_risk_30_49": 0,
        "developing_50_69": 0,
        "ready_70_100": 0,
    }

    with get_db_connection(tenant_id=tenant_id) as conn:
        cur = conn.cursor()
        for uid in member_ids:
            meta = user_meta.get(uid, {"name": "Learner", "email": ""})

            cur.execute(
                """
                SELECT readiness_score FROM score_snapshots
                WHERE user_id = %s::uuid
                ORDER BY snapshot_date DESC, created_at DESC LIMIT 1;
                """,
                (uid,),
            )
            snap_row = cur.fetchone()

            cur.execute(
                "SELECT COALESCE(AVG(mastery), 0), COALESCE(SUM(attempts), 0) FROM mastery WHERE user_id = %s::uuid;",
                (uid,),
            )
            m_row = cur.fetchone()
            avg_mastery = float(m_row[0] or 0.0)
            mastery_attempts = int(m_row[1] or 0)

            cur.execute("SELECT COUNT(*) FROM attempts WHERE user_id = %s::uuid;", (uid,))
            apt_cnt = int(cur.fetchone()[0] or 0)
            cur.execute("SELECT COUNT(*) FROM cs_attempts WHERE user_id = %s::uuid;", (uid,))
            cs_cnt = int(cur.fetchone()[0] or 0)
            cur.execute("SELECT COUNT(*) FROM code_submissions WHERE user_id = %s::uuid;", (uid,))
            code_cnt = int(cur.fetchone()[0] or 0)
            total_attempts = max(mastery_attempts, apt_cnt + cs_cnt + code_cnt)

            readiness = float(snap_row[0]) if snap_row and snap_row[0] is not None else avg_mastery

            cur.execute(
                """
                SELECT COUNT(*), COUNT(*) FILTER (WHERE pi.status = 'completed')
                FROM plan_items pi
                JOIN plans p ON p.id = pi.plan_id
                WHERE p.user_id = %s::uuid;
                """,
                (uid,),
            )
            p_row = cur.fetchone()
            plan_total = int(p_row[0] or 0)
            plan_done = int(p_row[1] or 0)
            plan_pct = round((plan_done / plan_total) * 100.0, 1) if plan_total else 0.0

            if readiness < 30:
                buckets["needs_support_0_29"] += 1
            elif readiness < 50:
                buckets["at_risk_30_49"] += 1
            elif readiness < 70:
                buckets["developing_50_69"] += 1
            else:
                buckets["ready_70_100"] += 1

            needs_support, reason = _evaluate_support_flag(readiness, avg_mastery, total_attempts)
            learners.append(
                {
                    "user_id": uid,
                    "name": meta["name"],
                    "email": meta["email"],
                    "readiness_score": round(readiness, 1),
                    "avg_mastery": round(avg_mastery, 1),
                    "total_attempts": total_attempts,
                    "plan_completion_pct": plan_pct,
                    "needs_support": needs_support,
                    "support_reason": reason,
                }
            )

        if member_ids:
            cur.execute(
                """
                SELECT m.node_id, COALESCE(tn.name, m.node_id), ROUND(AVG(m.mastery)::numeric, 1), COUNT(DISTINCT m.user_id)
                FROM mastery m
                LEFT JOIN taxonomy_nodes tn ON tn.id = m.node_id
                WHERE m.user_id = ANY(%s::uuid[])
                GROUP BY m.node_id, tn.name
                ORDER BY AVG(m.mastery) ASC
                LIMIT 6;
                """,
                (member_ids,),
            )
            weak_topics = [
                {
                    "node_id": r[0],
                    "topic_name": r[1],
                    "avg_mastery": float(r[2] or 0.0),
                    "learner_count": int(r[3] or 0),
                }
                for r in cur.fetchall()
            ]

    avg_cohort_readiness = round(
        sum(l["readiness_score"] for l in learners) / len(learners), 1
    ) if learners else 0.0

    return {
        "tenant_id": tenant_id,
        "cohorts": cohorts,
        "selected_cohort": selected_cohort or {"id": None, "name": "All Tenant Learners", "member_count": len(learners)},
        "summary": {
            "total_learners": len(learners),
            "avg_readiness": avg_cohort_readiness,
            "learners_needing_support": sum(1 for l in learners if l["needs_support"]),
            "support_rule": "Flagged when total_attempts == 0 or readiness/avg_mastery < 50%",
        },
        "readiness_distribution": buckets,
        "weak_topics": weak_topics,
        "learners": sorted(learners, key=lambda x: (not x["needs_support"], x["readiness_score"])),
    }


def export_coach_csv(user_id: str, tenant_id: str, cohort_id: Optional[str] = None) -> str:
    """Serialize Coach Cohort Analytics into RFC-4180 CSV for download."""
    data = get_coach_dashboard(user_id=user_id, tenant_id=tenant_id, cohort_id=cohort_id)
    cohort_name = data["selected_cohort"]["name"]

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "cohort_name",
            "learner_name",
            "email",
            "readiness_score",
            "avg_mastery_pct",
            "total_attempts",
            "plan_completion_pct",
            "needs_support",
            "support_reason",
        ]
    )
    for row in data["learners"]:
        writer.writerow(
            [
                cohort_name,
                row["name"],
                row["email"],
                row["readiness_score"],
                row["avg_mastery"],
                row["total_attempts"],
                row["plan_completion_pct"],
                "YES" if row["needs_support"] else "NO",
                row["support_reason"],
            ]
        )
    return buf.getvalue()


def get_admin_usage_console(user_id: str, tenant_id: str) -> dict:
    """Build E11 P0 Admin Usage Console: AI tokens, cache hit rate, budget alerts, quotas & pilot metrics."""
    require_role(user_id, tenant_id, ("tenant_admin", "platform_admin"))

    with get_db_connection(tenant_id="__system__") as conn:
        cur = conn.cursor()
        cur.execute("SELECT name, type, settings FROM tenants WHERE id = %s::uuid;", (tenant_id,))
        t_row = cur.fetchone()
        tenant_name, tenant_type, settings = (t_row[0], t_row[1], t_row[2] or {}) if t_row else ("Tenant", "personal", {})
        monthly_budget = float(settings.get("monthly_ai_budget", 50.0))

    with get_db_connection(tenant_id=tenant_id) as conn:
        cur = conn.cursor()
        _ensure_default_tenant_packs(cur, tenant_id)
        conn.commit()

        cur.execute(
            """
            SELECT
                COUNT(*) AS total_calls,
                COUNT(*) FILTER (WHERE cached = TRUE) AS cached_calls,
                COALESCE(SUM(input_tokens), 0) AS input_tokens,
                COALESCE(SUM(output_tokens), 0) AS output_tokens,
                COALESCE(SUM(cost), 0) AS total_cost,
                COALESCE(AVG(latency_ms), 0) AS avg_latency_ms,
                COUNT(*) FILTER (WHERE status <> 'success') AS fallback_or_error_calls
            FROM ai_usage_logs;
            """
        )
        u_row = cur.fetchone()
        total_calls = int(u_row[0] or 0)
        cached_calls = int(u_row[1] or 0)
        total_cost = float(u_row[4] or 0.0)
        cache_hit_rate = round((cached_calls / total_calls) * 100.0, 1) if total_calls else 0.0

        cur.execute(
            """
            SELECT
                feature,
                COUNT(*) AS calls,
                COUNT(*) FILTER (WHERE cached = TRUE) AS cached_calls,
                COALESCE(SUM(input_tokens + output_tokens), 0) AS tokens,
                COALESCE(SUM(cost), 0) AS cost,
                COALESCE(AVG(latency_ms), 0) AS avg_ms
            FROM ai_usage_logs
            GROUP BY feature
            ORDER BY calls DESC;
            """
        )
        by_feature = [
            {
                "feature": r[0],
                "calls": int(r[1]),
                "cached_calls": int(r[2]),
                "tokens": int(r[3]),
                "cost": round(float(r[4]), 6),
                "avg_latency_ms": round(float(r[5]), 1),
            }
            for r in cur.fetchall()
        ]

        cur.execute(
            """
            SELECT feature, model, input_tokens, output_tokens, cost, cached, status, latency_ms, created_at
            FROM ai_usage_logs
            ORDER BY created_at DESC
            LIMIT 15;
            """
        )
        recent_logs = [
            {
                "feature": r[0],
                "model": r[1],
                "input_tokens": int(r[2] or 0),
                "output_tokens": int(r[3] or 0),
                "cost": round(float(r[4] or 0.0), 6),
                "cached": bool(r[5]),
                "status": r[6],
                "latency_ms": int(r[7] or 0),
                "created_at": r[8].isoformat() if r[8] else None,
            }
            for r in cur.fetchall()
        ]

        cur.execute(
            """
            SELECT scope, subject_id, feature, period_key, count, updated_at
            FROM ai_limit_counters
            ORDER BY updated_at DESC
            LIMIT 20;
            """
        )
        limit_counters = [
            {
                "scope": r[0],
                "subject_id": r[1],
                "feature": r[2],
                "period_key": r[3],
                "count": int(r[4] or 0),
                "updated_at": r[5].isoformat() if r[5] else None,
            }
            for r in cur.fetchall()
        ]

        cur.execute(
            """
            SELECT tp.pack_id, COALESCE(p.display_name, tp.pack_id), tp.pinned_version, tp.enabled, tp.updated_at
            FROM tenant_packs tp
            LEFT JOIN packs p ON p.pack_id = tp.pack_id
            ORDER BY tp.pack_id;
            """
        )
        packs = [
            {
                "pack_id": r[0],
                "display_name": r[1],
                "pinned_version": r[2],
                "enabled": bool(r[3]),
                "updated_at": r[4].isoformat() if r[4] else None,
            }
            for r in cur.fetchall()
        ]

        cur.execute(
            """
            SELECT feedback_kind, ROUND(AVG(score)::numeric, 2), COUNT(*)
            FROM feedback_responses
            GROUP BY feedback_kind;
            """
        )
        fb_summary = {
            r[0]: {"avg_score": float(r[1] or 0.0), "responses": int(r[2] or 0)}
            for r in cur.fetchall()
        }

        cur.execute(
            "SELECT COUNT(*) FILTER (WHERE completed_at IS NULL), COUNT(*) FROM deletion_requests;"
        )
        d_row = cur.fetchone()

    budget_pct = round((total_cost / monthly_budget) * 100.0, 2) if monthly_budget > 0 else 0.0
    if monthly_budget <= 0 or total_cost >= monthly_budget:
        budget_status = "exceeded"
    elif budget_pct >= 80.0:
        budget_status = "warning"
    else:
        budget_status = "healthy"

    return {
        "tenant": {"tenant_id": tenant_id, "name": tenant_name, "type": tenant_type},
        "budget": {
            "monthly_ai_budget_usd": round(monthly_budget, 2),
            "spent_usd": round(total_cost, 6),
            "used_pct": budget_pct,
            "alert_status": budget_status,
        },
        "ai_summary": {
            "total_calls": total_calls,
            "cached_calls": cached_calls,
            "cache_hit_rate_pct": cache_hit_rate,
            "input_tokens": int(u_row[2] or 0),
            "output_tokens": int(u_row[3] or 0),
            "avg_latency_ms": round(float(u_row[5] or 0.0), 1),
            "fallback_or_error_calls": int(u_row[6] or 0),
        },
        "by_feature": by_feature,
        "recent_logs": recent_logs,
        "limit_counters": limit_counters,
        "tenant_packs": packs,
        "pilot_feedback_summary": fb_summary,
        "privacy": {
            "pending_deletion_requests": int(d_row[0] or 0) if d_row else 0,
            "total_deletion_requests": int(d_row[1] or 0) if d_row else 0,
        },
    }


def update_tenant_config(
    user_id: str,
    tenant_id: str,
    monthly_ai_budget: Optional[float] = None,
    pack_id: Optional[str] = None,
    enabled: Optional[bool] = None,
) -> dict:
    """Update tenant monthly AI budget or pack entitlement (`tenant_admin` / `platform_admin`)."""
    require_role(user_id, tenant_id, ("tenant_admin", "platform_admin"))

    if monthly_ai_budget is not None:
        clean_budget = max(0.0, min(float(monthly_ai_budget), 100000.0))
        with get_db_connection(tenant_id="__system__") as conn:
            cur = conn.cursor()
            cur.execute(
                """
                UPDATE tenants
                SET settings = COALESCE(settings, '{}'::jsonb) || jsonb_build_object('monthly_ai_budget', %s)
                WHERE id = %s::uuid;
                """,
                (round(clean_budget, 2), tenant_id),
            )
            cur.execute(
                "INSERT INTO audit_logs (tenant_id, actor_id, action, target, details) VALUES (%s::uuid, %s::uuid, %s, %s, %s);",
                (tenant_id, user_id, "admin.budget_updated", tenant_id, Jsonb({"monthly_ai_budget": round(clean_budget, 2)})),
            )
            conn.commit()

    if pack_id is not None and enabled is not None:
        if pack_id not in VALID_PACKS:
            raise ValueError(f"Invalid pack_id '{pack_id}'.")
        with get_db_connection(tenant_id=tenant_id) as conn:
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO tenant_packs (tenant_id, pack_id, pinned_version, enabled, updated_at)
                VALUES (%s::uuid, %s, %s, %s, NOW())
                ON CONFLICT (tenant_id, pack_id) DO UPDATE SET
                    enabled = EXCLUDED.enabled,
                    updated_at = NOW();
                """,
                (tenant_id, pack_id, DEFAULT_PACK_VERSION, bool(enabled)),
            )
            conn.commit()

    return get_admin_usage_console(user_id=user_id, tenant_id=tenant_id)
