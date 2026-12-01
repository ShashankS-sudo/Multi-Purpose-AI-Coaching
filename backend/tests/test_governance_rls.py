"""Automated PostgreSQL RLS cross-tenant isolation & E1/E2/E9/E11/S11/S14 governance tests."""
from __future__ import annotations

import os
import sys
import uuid
from pathlib import Path

from fastapi.testclient import TestClient
from psycopg.errors import InsufficientPrivilege

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
os.chdir(BACKEND_DIR)

from main import app  # noqa: E402
from services.auth_service import register_user, verify_otp  # noqa: E402
from services.db import get_db_connection  # noqa: E402

client = TestClient(app)


def _create_verified_user(prefix: str) -> dict:
    email = f"{prefix}_{uuid.uuid4().hex[:8]}@rls-test.local"
    pw = "StrongPass!2026"
    reg = register_user(email=email, password=pw, name=f"Test {prefix}", language="en")
    verify_otp(email=email, otp=reg["otp_code"])
    return {
        "user_id": reg["user_id"],
        "tenant_id": reg["tenant_id"],
        "email": reg["email"],
        "headers": {
            "X-User-Id": reg["user_id"],
            "X-User-Sha-Key": reg["user_sha_key"],
        },
    }


def _cleanup_rls_test_rows() -> None:
    with get_db_connection(tenant_id="__system__") as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM users WHERE email LIKE '%%@rls-test.local';")
        uids = [str(r[0]) for r in cur.fetchall()]
        if uids:
            cur.execute("SELECT DISTINCT tenant_id FROM memberships WHERE user_id = ANY(%s::uuid[]);", (uids,))
            tids = [str(r[0]) for r in cur.fetchall()]
            cur.execute("DELETE FROM audit_logs WHERE actor_id = ANY(%s::uuid[]);", (uids,))
            cur.execute("DELETE FROM tenants WHERE id = ANY(%s::uuid[]) AND type = 'personal';", (tids,))
            cur.execute("DELETE FROM users WHERE id = ANY(%s::uuid[]);", (uids,))
        conn.commit()


def test_rls_and_governance_end_to_end() -> None:
    user_a = _create_verified_user("tenant_a")
    user_b = _create_verified_user("tenant_b")
    try:
        # 1. Verify PostgreSQL FORCE ROW LEVEL SECURITY is enabled on key tables
        with get_db_connection(tenant_id="__system__") as conn:
            cur = conn.cursor()
            cur.execute(
                """
                SELECT relname, relrowsecurity, relforcerowsecurity
                FROM pg_class
                WHERE relname IN ('cohorts', 'learner_profiles', 'consents', 'deletion_requests', 'feedback_responses', 'ai_usage_logs')
                ORDER BY relname;
                """
            )
            rls_rows = cur.fetchall()
            assert len(rls_rows) == 6
            for tbl, rls_on, rls_force in rls_rows:
                assert rls_on and rls_force, f"RLS or FORCE RLS not active on {tbl}: {(rls_on, rls_force)}"
        print("[PASS] PostgreSQL ENABLE + FORCE ROW LEVEL SECURITY active on audited tenant tables")

        # 2. Onboarding Profile (E2), Consents & Deletion Request (S11), Pilot Feedback (S14) for Tenant A
        resp = client.put(
            "/api/profile/onboarding",
            headers=user_a["headers"],
            json={
                "pack_id": "placement_engineering",
                "goal": "Backend SDE Placement",
                "daily_minutes": 60,
                "target_role": "Backend Engineer",
                "branch": "CSE",
                "graduation_year": "2027",
                "starting_level": "intermediate",
                "language": "en",
            },
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["profile"]["daily_minutes"] == 60
        print("[PASS] PUT /api/profile/onboarding saved learner profile")

        resp = client.post(
            "/api/profile/consent",
            headers=user_a["headers"],
            json={"consent_type": "ai_coaching_telemetry", "granted": True, "version": "1.0"},
        )
        assert resp.status_code == 200 and resp.json()["granted"] is True
        resp = client.post(
            "/api/profile/consent",
            headers=user_a["headers"],
            json={"consent_type": "ai_coaching_telemetry", "granted": False, "version": "1.0"},
        )
        assert resp.status_code == 200 and resp.json()["granted"] is False
        print("[PASS] POST /api/profile/consent grant & revoke verified")

        resp = client.post(
            "/api/profile/delete-request",
            headers=user_a["headers"],
            json={"reason": "Automated GDPR/privacy verification"},
        )
        assert resp.status_code == 200 and resp.json()["status"] == "pending_review"
        print("[PASS] POST /api/profile/delete-request recorded deletion request")

        resp = client.post(
            "/api/feedback",
            headers=user_a["headers"],
            json={
                "pack_id": "placement_engineering",
                "ratings": {
                    "confidence_before": 3,
                    "confidence_after": 5,
                    "satisfaction": 5,
                    "ai_answer_rating": 4,
                },
                "comment": "Fast coding sandbox & multilingual UI!",
            },
        )
        assert resp.status_code == 200 and resp.json()["saved_count"] == 4
        print("[PASS] POST /api/feedback persisted all 4 Section 14 ratings (1-5)")

        # 3. RBAC enforcement: learner-only user_a gets 403 on Coach & Admin endpoints
        assert client.get("/api/coach/dashboard", headers=user_a["headers"]).status_code == 403
        assert client.get("/api/admin/usage", headers=user_a["headers"]).status_code == 403
        print("[PASS] RBAC blocks learner-only access to Coach & Admin endpoints (HTTP 403)")

        # Enable coach & tenant_admin in personal workspace for Tenant A
        assert client.post("/api/governance/role", headers=user_a["headers"], json={"role": "coach", "enabled": True}).status_code == 200
        assert client.post("/api/governance/role", headers=user_a["headers"], json={"role": "tenant_admin", "enabled": True}).status_code == 200

        # 4. Cohort management, cross-tenant enrollment block, Coach dashboard & CSV export (E9 P1)
        c_resp = client.post("/api/cohorts", headers=user_a["headers"], json={"name": "Tenant A Batch 2027"})
        assert c_resp.status_code == 200, c_resp.text
        cohort_id = c_resp.json()["id"]

        cross_enroll = client.post(
            f"/api/cohorts/{cohort_id}/members",
            headers=user_a["headers"],
            json={"email": user_b["email"]},
        )
        assert cross_enroll.status_code == 403, f"Expected 403 cross-tenant block, got {cross_enroll.status_code}"
        print("[PASS] Cross-tenant cohort enrollment blocked (HTTP 403)")

        coach_resp = client.get(f"/api/coach/dashboard?cohort_id={cohort_id}", headers=user_a["headers"])
        assert coach_resp.status_code == 200, coach_resp.text
        coach_json = coach_resp.json()
        assert coach_json["summary"]["total_learners"] == 1
        assert coach_json["learners"][0]["email"] == user_a["email"]

        csv_resp = client.get(f"/api/coach/export.csv?cohort_id={cohort_id}", headers=user_a["headers"])
        assert csv_resp.status_code == 200
        assert "text/csv" in csv_resp.headers["content-type"]
        assert user_a["email"] in csv_resp.text
        print("[PASS] Coach Cohort Dashboard & CSV export verified")

        # 5. Admin Usage Console (E11 P0)
        admin_resp = client.get("/api/admin/usage", headers=user_a["headers"])
        assert admin_resp.status_code == 200, admin_resp.text
        admin_json = admin_resp.json()
        assert "budget" in admin_json and "ai_summary" in admin_json
        assert "confidence_after" in admin_json["pilot_feedback_summary"]

        upd_resp = client.post(
            "/api/admin/usage",
            headers=user_a["headers"],
            json={"monthly_ai_budget": 120.0, "pack_id": "adult_english", "enabled": False},
        )
        assert upd_resp.status_code == 200
        assert upd_resp.json()["budget"]["monthly_ai_budget_usd"] == 120.0
        print("[PASS] Admin Usage Console metrics, budget alert & pack toggle verified")

        # 6. Direct PostgreSQL RLS Cross-Tenant Isolation Attack Simulation!
        # Connect strictly scoped to Tenant B and verify ZERO Tenant A rows are visible
        with get_db_connection(tenant_id=user_b["tenant_id"]) as conn_b:
            cur_b = conn_b.cursor()
            cur_b.execute("SELECT COUNT(*) FROM cohorts WHERE id = %s::uuid;", (cohort_id,))
            assert cur_b.fetchone()[0] == 0, "RLS LEAK: Tenant B saw Tenant A cohort!"

            cur_b.execute("SELECT COUNT(*) FROM learner_profiles WHERE tenant_id = %s::uuid;", (user_a["tenant_id"],))
            assert cur_b.fetchone()[0] == 0, "RLS LEAK: Tenant B saw Tenant A learner_profile!"

            cur_b.execute("SELECT COUNT(*) FROM feedback_responses WHERE tenant_id = %s::uuid;", (user_a["tenant_id"],))
            assert cur_b.fetchone()[0] == 0, "RLS LEAK: Tenant B saw Tenant A feedback_responses!"

            cur_b.execute("SELECT COUNT(*) FROM deletion_requests WHERE tenant_id = %s::uuid;", (user_a["tenant_id"],))
            assert cur_b.fetchone()[0] == 0, "RLS LEAK: Tenant B saw Tenant A deletion_requests!"

            # Attempt unauthorized INSERT stamped with Tenant A's tenant_id while in Tenant B's RLS context
            rls_blocked = False
            try:
                cur_b.execute(
                    "INSERT INTO cohorts (id, tenant_id, name) VALUES (%s::uuid, %s::uuid, 'Injected');",
                    (str(uuid.uuid4()), user_a["tenant_id"]),
                )
            except InsufficientPrivilege:
                rls_blocked = True
                conn_b.rollback()
            assert rls_blocked, "RLS LEAK: Tenant B inserted row into Tenant A!"

        # Empty app.current_tenant must return zero tenant rows
        with get_db_connection(tenant_id="") as conn_empty:
            cur_e = conn_empty.cursor()
            cur_e.execute("SELECT COUNT(*) FROM cohorts;")
            assert cur_e.fetchone()[0] == 0, "RLS LEAK: Empty tenant context returned cohorts!"
        print("[PASS] Direct PostgreSQL RLS isolation passed (SELECT=0, cross-tenant INSERT raised InsufficientPrivilege, empty context=0)")

    finally:
        _cleanup_rls_test_rows()
        print("[CLEANUP] Removed test users and tenants")


if __name__ == "__main__":
    test_rls_and_governance_end_to_end()
