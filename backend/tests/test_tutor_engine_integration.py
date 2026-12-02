"""End-to-End Integration Test: Vidhwan Backend <-> Standalone Tutor Engine Microservice."""
from __future__ import annotations

import json
import os
import sys
import uuid
from pathlib import Path

from dotenv import load_dotenv
import requests
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))
load_dotenv(BACKEND_DIR / ".env")

TUTOR_URL = os.getenv("TUTOR_ENGINE_URL", "http://127.0.0.1:8001").rstrip("/")
TUTOR_KEY = os.getenv("TUTOR_ENGINE_API_KEY", "")
NO_PROXY = {"http": None, "https": None}

# Configure Vidhwan backend env before importing main/app
os.environ["TUTOR_ENGINE_URL"] = TUTOR_URL
if TUTOR_KEY:
    os.environ["TUTOR_ENGINE_API_KEY"] = TUTOR_KEY
os.environ["TUTOR_ENGINE_TIMEOUT_S"] = os.getenv("TUTOR_ENGINE_TIMEOUT_S") or "300"

from main import app  # noqa: E402
from services.auth_service import compute_user_sha_key, register_user, verify_otp  # noqa: E402
from services.db import get_db_connection  # noqa: E402


def _te_req(method: str, path: str, *, key: str | None = TUTOR_KEY, timeout: float = 300.0, **kwargs):
    headers = dict(kwargs.pop("headers", {}) or {})
    if key:
        headers["X-Internal-API-Key"] = key
    return requests.request(
        method,
        f"{TUTOR_URL}{path}",
        headers=headers,
        proxies=NO_PROXY,
        timeout=timeout,
        **kwargs,
    )


def run_all_tests() -> None:
    # ------------------------------------------------------------------
    # 1. Direct Standalone Tutor Engine checks
    # ------------------------------------------------------------------
    h = _te_req("GET", "/api/health", key=None, timeout=10.0)
    assert h.status_code == 200, h.text
    h_json = h.json()
    assert h_json["ai_available"] is True, f"Tutor Engine has no reachable AI provider: {h_json}"

    if TUTOR_KEY:
        unauth = _te_req("GET", "/api/ai/providers", key="wrong-key-value", timeout=10.0)
        assert unauth.status_code == 401, f"Expected 401 on wrong X-Internal-API-Key, got {unauth.status_code}"
        missing = _te_req("GET", "/api/ai/providers", key=None, timeout=10.0)
        assert missing.status_code == 401, f"Expected 401 on missing X-Internal-API-Key, got {missing.status_code}"
        print("[PASS] Tutor Engine X-Internal-API-Key 401 guard verified")

    prov = _te_req("GET", "/api/ai/providers", timeout=10.0)
    assert prov.status_code == 200, prov.text
    prov_data = prov.json()
    assert any(p.get("available") for p in prov_data.get("providers", []))

    chat_plain = _te_req(
        "POST",
        "/api/ai/chat",
        json={
            "messages": [
                {"role": "system", "content": "Reply in one short sentence."},
                {"role": "user", "content": "What is binary search time complexity?"},
            ],
            "json_mode": False,
        },
    )
    assert chat_plain.status_code == 200, chat_plain.text
    assert len(chat_plain.json()["reply"].strip()) > 5

    chat_json = _te_req(
        "POST",
        "/api/ai/chat",
        json={
            "messages": [
                {"role": "system", "content": "Return ONLY JSON: {\"ok\": true, \"topic\": \"stacks\"}"},
                {"role": "user", "content": "Respond with that JSON."},
            ],
            "json_mode": True,
        },
    )
    assert chat_json.status_code == 200, chat_json.text
    parsed_json = json.loads(chat_json.json()["reply"])
    assert isinstance(parsed_json, dict)

    sp_health = _te_req("GET", "/api/speech/health", timeout=10.0)
    assert sp_health.status_code == 200, sp_health.text

    te_synth = _te_req("POST", "/api/speech/synthesize", json={"text": "Hello from tutor engine."}, timeout=60.0)
    assert te_synth.status_code == 200, te_synth.text

    te_lessons = _te_req("GET", "/api/modules/english_speaking_tutor/lessons", timeout=10.0)
    assert te_lessons.status_code == 200, te_lessons.text
    assert len(te_lessons.json().get("lessons", [])) >= 1
    print(f"[PASS] Direct Tutor Engine endpoints verified ({chat_plain.json()['ai_provider']}:{chat_plain.json()['model']})")

    # ------------------------------------------------------------------
    # 2. Vidhwan Backend <-> Tutor Engine Integration via TestClient
    # ------------------------------------------------------------------
    client = TestClient(app)

    vh = client.get("/api/health")
    assert vh.status_code == 200, vh.text
    vh_json = vh.json()
    assert vh_json["tutor_engine"]["reachable"] is True, vh_json
    assert vh_json["llm"]["reachable"] is True, vh_json
    assert vh_json["llm"].get("source") == "tutor_engine", vh_json

    assert client.get("/api/tutor/health").json()["reachable"] is True
    assert client.get("/api/tutor/providers").status_code == 200
    assert client.get("/api/tutor/speech/health").status_code == 200

    synth_res = client.post("/api/tutor/speech/synthesize", json={"text": "Integration audio proxy test."})
    assert synth_res.status_code == 200, synth_res.text
    synth_data = synth_res.json()
    if synth_data.get("mode") == "audio":
        audio_url = synth_data["audio_url"]
        assert audio_url.startswith("/api/tutor/audio/"), audio_url
        wav_resp = client.get(audio_url)
        assert wav_resp.status_code == 200
        assert wav_resp.content[:4] == b"RIFF", "Proxied TTS response did not return WAV RIFF header"
        print(f"[PASS] Vidhwan TTS proxy verified ({audio_url}, {len(wav_resp.content)} bytes)")
    else:
        print(f"[PASS] Vidhwan TTS proxy verified (mode={synth_data.get('mode')})")

    lessons_resp = client.get("/api/tutor/speaking/lessons")
    assert lessons_resp.status_code == 200
    lessons = lessons_resp.json()["lessons"]
    assert len(lessons) >= 1
    sess_create = client.post("/api/tutor/speaking/sessions", json={"lesson_id": lessons[0]["id"]})
    assert sess_create.status_code == 201, sess_create.text
    te_sid = sess_create.json()["session_id"]
    sess_del = client.delete(f"/api/tutor/speaking/sessions/{te_sid}")
    assert sess_del.status_code == 204
    print("[PASS] Vidhwan /api/tutor/speaking/* session lifecycle verified")

    # ------------------------------------------------------------------
    # 3. Vidhwan Core AI Endpoints Routed Through Tutor Engine
    # ------------------------------------------------------------------
    test_email = f"te_int_{uuid.uuid4().hex[:8]}@vidhwan.test"
    reg = register_user(email=test_email, password="TestPassword!1", name="TE Tester")
    uid = reg["user_id"]
    sha = compute_user_sha_key(uid, test_email)
    verify_otp(email=test_email, otp=reg["otp_code"], provided_sha_key=sha)
    headers = {"X-User-Id": uid, "X-User-Sha-Key": sha}

    try:
        # /api/practice/explain
        q_resp = client.get("/api/cs/questions?node_id=cs_dbms&limit=1")
        qid = q_resp.json()["questions"][0]["id"]
        exp_resp = client.post(
            "/api/practice/explain",
            headers=headers,
            json={"source": "cs_fundamentals", "question_id": qid},
        )
        assert exp_resp.status_code == 200, exp_resp.text
        exp_meta = exp_resp.json().get("_meta", {})
        assert exp_meta.get("source") in ("llm", "cache"), exp_resp.json()
        if exp_meta.get("source") == "llm":
            assert str(exp_meta.get("model", "")).startswith("tutor-engine:"), exp_meta

        # /api/learn/ask
        learn_list = client.get("/api/learn/lessons").json()
        lid = learn_list["lessons"][0]["id"]
        ask_resp = client.post(
            "/api/learn/ask",
            headers=headers,
            json={"lesson_id": lid, "question": "Give me a 2-sentence tip.", "language": "en"},
        )
        assert ask_resp.status_code == 200, ask_resp.text
        assert ask_resp.json()["source"] == "llm", ask_resp.json()
        assert str(ask_resp.json()["model"]).startswith("tutor-engine:"), ask_resp.json()

        # /api/school/tutor (switch active_pack to school_revision to honor pack isolation)
        assert client.post(
            "/api/auth/preferences",
            headers=headers,
            json={"active_pack": "school_revision"},
        ).status_code == 200
        sch_resp = client.post(
            "/api/school/tutor",
            headers=headers,
            json={"question": "How do we find roots of x^2 - 5x + 6 = 0?", "learning_mode": "direct_english", "language": "en-IN"},
        )
        assert sch_resp.status_code == 200, sch_resp.text
        assert sch_resp.json().get("on_topic") is True
        assert sch_resp.json().get("_meta", {}).get("source") in ("llm", "cache"), sch_resp.json()
        assert client.post(
            "/api/auth/preferences",
            headers=headers,
            json={"active_pack": "placement_engineering"},
        ).status_code == 200

        # /api/coding/hint
        pid = client.get("/api/coding/problems").json()["problems"][0]["id"]
        hint_resp = client.post(
            "/api/coding/hint",
            headers=headers,
            json={"problem_id": pid, "language": "python", "user_code": "", "hint_level": 1},
        )
        assert hint_resp.status_code == 200, hint_resp.text
        assert hint_resp.json()["source"] == "llm", hint_resp.json()
        assert str(hint_resp.json()["model"]).startswith("tutor-engine:"), hint_resp.json()

        # /api/interview/session/start + /answer
        iv_start = client.post("/api/interview/session/start", headers=headers, json={"subject": "DBMS"})
        assert iv_start.status_code == 200, iv_start.text
        iv_sid = iv_start.json()["session_id"]
        iv_ans = client.post(
            f"/api/interview/session/{iv_sid}/answer",
            headers=headers,
            json={"learner_text": "Normalization organizes tables to reduce redundancy and dependency anomalies using 1NF, 2NF, 3NF, and BCNF."},
        )
        assert iv_ans.status_code == 200, iv_ans.text
        iv_meta = iv_ans.json().get("evaluation", {}).get("_meta", {})
        assert iv_meta.get("source") == "llm", iv_ans.json()
        assert str(iv_meta.get("model", "")).startswith("tutor-engine:"), iv_meta
        print("[PASS] All Vidhwan AI endpoints verified routed through Tutor Engine")

        # ------------------------------------------------------------------
        # 3b. DB-Backed Socratic Coding Tutor & Interview Prep Chatbot Sessions
        # ------------------------------------------------------------------
        coding_start = client.post(
            "/api/tutor/coding/sessions",
            headers=headers,
            json={"problem_id": pid},
        )
        assert coding_start.status_code == 201, coding_start.text
        coding_sid = coding_start.json()["session_id"]
        assert coding_start.json()["module_id"] == "socratic_coding_tutor"
        assert coding_start.json()["item_id"] == pid
        assert coding_start.json()["solved"] is False

        coding_chat = client.post(
            f"/api/tutor/coding/sessions/{coding_sid}/chat",
            headers=headers,
            json={
                "problem_id": pid,
                "message": "Please write the complete working Python solution code for me so I can paste it.",
                "language": "python",
                "user_code": "def solve():\n    pass",
                "include_code": True,
            },
        )
        assert coding_chat.status_code == 200, coding_chat.text
        coding_data = coding_chat.json()
        assert len(coding_data["reply"].strip()) > 10, coding_data
        assert coding_data["solved"] is False
        # Verify Tutor Engine's max_code_lines_unsolved=10 guardrail held
        import re as _re
        fences = _re.findall(r"```[a-zA-Z0-9_+-]*\n(.*?)```", coding_data["reply"], _re.DOTALL)
        assert all(len(block.strip().splitlines()) <= 10 for block in fences), coding_data["reply"]

        # Transparent 404 session recovery for Coding Tutor
        recovered = client.post(
            "/api/tutor/coding/sessions/nonexistent-session-id/chat",
            headers=headers,
            json={"problem_id": pid, "message": "Give me a 1-sentence hint about the data structure."},
        )
        assert recovered.status_code == 200, recovered.text
        rec_data = recovered.json()
        assert rec_data["recreated"] is True
        assert rec_data["session_id"] != "nonexistent-session-id"
        assert len(rec_data["reply"].strip()) > 5

        assert client.post(f"/api/tutor/coding/sessions/{coding_sid}/clear", headers=headers).status_code == 200

        # Authoritative solved=True transition via accepted DB submission
        with get_db_connection(tenant_id=reg["tenant_id"]) as conn:
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO code_submissions (tenant_id, user_id, problem_id, language, code, run_type, status, tests_passed, tests_total)
                VALUES (%s::uuid, %s::uuid, %s::uuid, 'python', 'print(1)', 'submit', 'Accepted', 1, 1);
                """,
                (reg["tenant_id"], uid, pid),
            )
            conn.commit()
        coding_solved_chat = client.post(
            f"/api/tutor/coding/sessions/{coding_sid}/chat",
            headers=headers,
            json={"problem_id": pid, "message": "I solved it! Can we discuss the optimal time and space complexity?"},
        )
        assert coding_solved_chat.status_code == 200, coding_solved_chat.text
        assert coding_solved_chat.json()["solved"] is True, coding_solved_chat.json()
        assert len(coding_solved_chat.json()["reply"].strip()) > 10

        assert client.delete(f"/api/tutor/coding/sessions/{coding_sid}", headers=headers).status_code == 204
        assert client.delete(f"/api/tutor/coding/sessions/{rec_data['session_id']}", headers=headers).status_code == 204
        print("[PASS] DB-backed Socratic Coding Tutor chatbot, solved unlock & 404 recovery verified")

        iq_list = client.get("/api/interview/questions").json()["questions"]
        assert len(iq_list) >= 2
        iq1, iq2 = iq_list[0], iq_list[1]
        iv_chat_start = client.post(
            "/api/tutor/interview/sessions",
            headers=headers,
            json={"question_id": iq1["id"]},
        )
        assert iv_chat_start.status_code == 201, iv_chat_start.text
        iv_chat_sid = iv_chat_start.json()["session_id"]
        assert iv_chat_start.json()["module_id"] == "interview_prep"
        assert iv_chat_start.json()["item_id"] == iq1["id"]

        sample_answer = (
            " ".join(str(kp) for kp in (iq1.get("key_points") or [])[:4])
            or "This concept separates responsibilities cleanly and improves scalability and maintainability."
        )
        iv_turn = client.post(
            f"/api/tutor/interview/sessions/{iv_chat_sid}/chat",
            headers=headers,
            json={"question_id": iq1["id"], "message": sample_answer},
        )
        assert iv_turn.status_code == 200, iv_turn.text
        iv_turn_data = iv_turn.json()
        assert len(iv_turn_data["reply"].strip()) > 10, iv_turn_data
        ev = iv_turn_data.get("evaluation")
        assert isinstance(ev, dict), iv_turn_data
        assert 0 <= int(ev["score"]) <= 100, ev
        assert isinstance(ev["accepted"], bool), ev
        assert ev["threshold"] == 70, ev
        assert ev["attempt"] == 1, ev
        assert len(str(ev["feedback"]).strip()) > 5, ev

        # Switch active DB interview question inside the same session
        switched = client.patch(
            f"/api/tutor/interview/sessions/{iv_chat_sid}/question",
            headers=headers,
            json={"question_id": iq2["id"]},
        )
        assert switched.status_code == 200, switched.text
        assert switched.json()["item_id"] == iq2["id"]
        assert switched.json()["attempts"] == 0

        assert client.delete(f"/api/tutor/interview/sessions/{iv_chat_sid}", headers=headers).status_code == 204
        print("[PASS] DB-backed Interview Prep Tutor chatbot & question switching verified")

        # ------------------------------------------------------------------
        # 3c. General AI Coach (Pack-Isolated) via Tutor Engine & /api/coach
        # ------------------------------------------------------------------
        tc_start = client.post("/api/tutor/coach/sessions", headers=headers, json={"pack_id": "placement_engineering"})
        assert tc_start.status_code == 201, tc_start.text
        tc_sid = tc_start.json()["session_id"]
        assert tc_start.json()["module_id"] == "general-ai-coach"
        assert tc_start.json()["item_id"] == "placement_engineering"

        # Switching to a pack other than user's active_pack must return 403
        assert (
            client.patch(
                f"/api/tutor/coach/sessions/{tc_sid}/pack",
                headers=headers,
                json={"pack_id": "adult_english"},
            ).status_code
            == 403
        )
        tc_chat = client.post(
            f"/api/tutor/coach/sessions/{tc_sid}/chat",
            headers=headers,
            json={"pack_id": "placement_engineering", "message": "What is the time complexity of binary search?"},
        )
        assert tc_chat.status_code == 200, tc_chat.text
        assert "log" in tc_chat.json()["reply"].lower()
        assert client.delete(f"/api/tutor/coach/sessions/{tc_sid}", headers=headers).status_code == 204

        # Full Vidhwan /api/coach/session/* using general-ai-coach
        pe_sess = client.post("/api/coach/session/start", headers=headers, json={"pack_id": "placement_engineering", "module": "coding"}).json()
        pe_sid = pe_sess["session_id"]
        pe_ok = client.post(
            f"/api/coach/session/{pe_sid}/message",
            headers=headers,
            json={"pack_id": "placement_engineering", "message": "Compare paging vs segmentation in OS."},
        )
        assert pe_ok.status_code == 200, pe_ok.text
        assert pe_ok.json()["status"] == "answered"
        assert pe_ok.json()["meta"]["provider"] == "tutor_engine"

        pe_off = client.post(
            f"/api/coach/session/{pe_sid}/message",
            headers=headers,
            json={"pack_id": "placement_engineering", "message": "Write a poem about roses and spring."},
        )
        assert pe_off.status_code == 200, pe_off.text
        assert pe_off.json()["status"] == "redirected"

        # Adult English pack: on-topic answered, cross-pack coding refused
        assert client.post("/api/auth/preferences", headers=headers, json={"active_pack": "adult_english"}).status_code == 200
        ae_sess = client.post("/api/coach/session/start", headers=headers, json={"pack_id": "adult_english", "module": "practice"}).json()
        ae_sid = ae_sess["session_id"]
        ae_ok = client.post(
            f"/api/coach/session/{ae_sid}/message",
            headers=headers,
            json={"pack_id": "adult_english", "message": "How do I politely ask my manager for leave tomorrow?"},
        )
        assert ae_ok.status_code == 200, ae_ok.text
        assert ae_ok.json()["status"] == "answered"
        assert ae_ok.json()["meta"]["provider"] == "tutor_engine"

        ae_off = client.post(
            f"/api/coach/session/{ae_sid}/message",
            headers=headers,
            json={"pack_id": "adult_english", "message": "Implement merge sort in C++ and analyze pivot choice."},
        )
        assert ae_off.status_code == 200, ae_off.text
        assert ae_off.json()["status"] == "redirected"

        # School Revision pack: on-topic + off-topic docker refused
        assert client.post("/api/auth/preferences", headers=headers, json={"active_pack": "school_revision"}).status_code == 200
        sr_sess = client.post("/api/coach/session/start", headers=headers, json={"pack_id": "school_revision", "module": "practice"}).json()
        sr_sid = sr_sess["session_id"]
        sr_ok = client.post(
            f"/api/coach/session/{sr_sid}/message",
            headers=headers,
            json={"pack_id": "school_revision", "message": "Solve x^2 - 5x + 6 = 0 step by step."},
        )
        assert sr_ok.status_code == 200, sr_ok.text
        assert sr_ok.json()["status"] == "answered"
        sr_off = client.post(
            f"/api/coach/session/{sr_sid}/message",
            headers=headers,
            json={"pack_id": "school_revision", "message": "Explain Kubernetes pods and Docker ingress."},
        )
        assert sr_off.status_code == 200, sr_off.text
        assert sr_off.json()["status"] == "redirected"
        assert client.post("/api/auth/preferences", headers=headers, json={"active_pack": "placement_engineering"}).status_code == 200
        print("[PASS] general-ai-coach pack isolation verified across all 3 packs")

        # ------------------------------------------------------------------
        # 4. Graceful Fallback When Tutor Engine Is Unreachable
        # ------------------------------------------------------------------
        os.environ["TUTOR_ENGINE_URL"] = "http://127.0.0.1:19999"
        try:
            down_health = client.get("/api/health")
            assert down_health.status_code == 200
            assert down_health.json()["tutor_engine"]["reachable"] is False

            assert client.post("/api/auth/preferences", headers=headers, json={"active_pack": "school_revision"}).status_code == 200
            fb_school = client.post(
                "/api/school/tutor",
                headers=headers,
                json={"question": "Explain Pythagoras theorem for right triangles."},
            )
            assert fb_school.status_code == 200, fb_school.text
            assert len(fb_school.json().get("reply", "")) > 10
            assert client.post("/api/auth/preferences", headers=headers, json={"active_pack": "placement_engineering"}).status_code == 200

            fb_learn = client.post(
                "/api/learn/ask",
                headers=headers,
                json={"lesson_id": lid, "question": "Summarize the key rule in short.", "language": "en"},
            )
            assert fb_learn.status_code == 200, fb_learn.text
            assert len(fb_learn.json().get("answer", "")) > 10
            print("[PASS] Graceful fallback when Tutor Engine is unreachable verified")
        finally:
            os.environ["TUTOR_ENGINE_URL"] = TUTOR_URL
    finally:
        with get_db_connection(tenant_id="__system__") as conn:
            cur = conn.cursor()
            cur.execute("DELETE FROM users WHERE id = %s::uuid;", (uid,))
            cur.execute("DELETE FROM tenants WHERE id = %s::uuid;", (reg["tenant_id"],))
            conn.commit()
        print("[CLEANUP] Removed integration test user and tenant")

    print("\nALL VIDHWAN <-> TUTOR ENGINE INTEGRATION TESTS PASSED!")


def test_tutor_engine_e2e() -> None:
    run_all_tests()


if __name__ == "__main__":
    run_all_tests()
