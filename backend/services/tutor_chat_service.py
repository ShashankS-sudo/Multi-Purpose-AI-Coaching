"""Database-backed Coding Tutor, Interview Prep, and Pack-Locked General AI Coach orchestration.

Uses standalone `tutor-engine` (:8001) when running, and falls back transparently to
`ai_gateway` / `tutor_service` (active Gemini/Ollama preset with full E8 guardrails) when offline.
"""
from __future__ import annotations

import threading
import time
import uuid
from typing import Any, Callable

from services.ai_gateway import (
    DEFAULT_TENANT_ID,
    check_and_increment_limit,
    log_ai_usage,
    run_ai_json,
    run_ai_text,
)
from services.coaching_service import (
    CODING_SOCRATIC_SKILL,
    INTERVIEW_EVAL_SKILL,
    _deterministic_interview_fallback,
    _is_problem_solved,
)
from services.db import get_db_connection
from services.tutor_engine_client import (
    TutorEngineError,
    chat_tutor_session,
    clear_tutor_session,
    create_tutor_session,
    delete_tutor_session,
    is_tutor_engine_enabled,
    update_tutor_session_state,
)

_LOCAL_LOCK = threading.Lock()
_LOCAL_SESSIONS: dict[str, dict[str, Any]] = {}

GENERAL_COACH_MODULE = "general-ai-coach"
ALLOWED_COACH_PACKS = ("placement_engineering", "school_revision", "adult_english")
_COACH_SESSION_META: dict[str, dict[str, Any]] = {}


class TutorItemNotFoundError(ValueError):
    """Raised when a coding problem or interview question UUID does not exist in PostgreSQL."""


def _validate_uuid(raw_id: str, label: str) -> str:
    clean = str(raw_id or "").strip()
    try:
        return str(uuid.UUID(clean))
    except ValueError as exc:
        raise ValueError(f"Invalid {label}: '{raw_id}'") from exc


def _create_local_session(mode: str, item_id: str, solved: bool = False) -> dict[str, Any]:
    sid = f"local-{uuid.uuid4()}"
    with _LOCAL_LOCK:
        _LOCAL_SESSIONS[sid] = {
            "mode": mode,
            "item_id": item_id,
            "solved": solved,
            "history": [],
            "attempts": 0,
        }
    return {
        "session_id": sid,
        "ai_provider": "direct_gateway",
        "ai_provider_label": "Direct Gemini / AI Gateway",
        "solved": solved,
    }


def _load_coding_problem_context(
    problem_id: str,
    user_id: str | None = None,
) -> tuple[dict[str, Any], dict[str, Any] | None, bool]:
    pid = _validate_uuid(problem_id, "problem_id")
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, node_id, difficulty, statement, constraints, starter_code, solution_code
            FROM coding_problems
            WHERE id = %s::uuid;
            """,
            (pid,),
        )
        row = cur.fetchone()
        if not row:
            raise TutorItemNotFoundError(f"Coding problem '{pid}' not found")
        db_id, node_id, difficulty, statement, constraints, starter_code, solution_code = row

        cur.execute(
            """
            SELECT input, expected_output
            FROM coding_tests
            WHERE problem_id = %s::uuid AND kind = 'sample'
            ORDER BY test_order;
            """,
            (pid,),
        )
        sample_rows = cur.fetchall()
        solved = _is_problem_solved(cur, user_id, pid) if user_id else False

    lines = (statement or "").splitlines()
    title = lines[0].replace("###", "").strip() if lines else "Coding Problem"
    item_context: dict[str, Any] = {
        "id": str(db_id),
        "title": title,
        "topic": node_id,
        "difficulty": difficulty,
        "statement": statement,
        "constraints": constraints or "",
        "examples": [{"input": inp, "output": exp} for inp, exp in sample_rows[:3]],
    }
    reference_context = {"solution_code": solution_code} if solution_code else None
    return item_context, reference_context, solved


def _load_interview_question_context(question_id: str) -> dict[str, Any]:
    qid = _validate_uuid(question_id, "question_id")
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, subject, difficulty, question_text, key_points, common_mistakes, rubric
            FROM interview_questions
            WHERE id = %s::uuid;
            """,
            (qid,),
        )
        row = cur.fetchone()
        if not row:
            raise TutorItemNotFoundError(f"Interview question '{qid}' not found")
        db_id, subject, difficulty, question_text, key_points, common_mistakes, rubric = row

    return {
        "id": str(db_id),
        "topic": subject,
        "difficulty": difficulty,
        "question": question_text,
        "reference_concepts": key_points or [],
        "common_mistakes": common_mistakes or [],
        "rubric": rubric or {},
    }


def _send_with_session_recovery(
    *,
    session_id: str,
    outbound_message: str,
    solved: bool | None,
    recreate_fn: Callable[[], dict[str, Any]],
    feature: str,
    tenant_id: str,
    user_id: str | None,
) -> dict[str, Any]:
    """Forward a turn to `tutor-engine`, transparently recreating expired/404 sessions from DB context."""
    active_session_id = session_id
    recreated = False
    t0 = time.perf_counter()

    try:
        try:
            res = chat_tutor_session(active_session_id, outbound_message, solved=solved)
        except TutorEngineError as exc:
            if exc.status_code != 404:
                raise
            fresh = recreate_fn()
            active_session_id = fresh["session_id"]
            recreated = True
            res = chat_tutor_session(active_session_id, outbound_message, solved=solved)
    except TutorEngineError:
        latency_ms = int((time.perf_counter() - t0) * 1000)
        log_ai_usage(
            tenant_id=tenant_id,
            feature=feature,
            model="tutor-engine:error",
            status="error",
            latency_ms=latency_ms,
            user_id=user_id,
        )
        raise

    latency_ms = int((time.perf_counter() - t0) * 1000)
    used_provider = res.get("ai_provider") or "unknown"
    log_ai_usage(
        tenant_id=tenant_id,
        feature=feature,
        model=f"tutor-engine:{used_provider}",
        status="success",
        latency_ms=latency_ms,
        user_id=user_id,
    )
    return {
        **res,
        "session_id": active_session_id,
        "recreated": recreated,
    }


def start_coding_tutor_session(
    *,
    problem_id: str,
    user_id: str | None = None,
    ai_provider: str | None = None,
) -> dict[str, Any]:
    item_context, reference_context, solved = _load_coding_problem_context(problem_id, user_id=user_id)
    pid = item_context["id"]
    if is_tutor_engine_enabled():
        try:
            te = create_tutor_session(
                "socratic_coding_tutor",
                item_id=pid,
                solved=solved,
                ai_provider=ai_provider,
                item_context=item_context,
                reference_context=reference_context,
            )
            return {
                **te,
                "problem_id": pid,
                "problem_title": item_context["title"],
                "difficulty": item_context["difficulty"],
                "topic": item_context["topic"],
            }
        except TutorEngineError as exc:
            if exc.status_code != 503:
                raise

    local = _create_local_session("coding", pid, solved=solved)
    return {
        **local,
        "problem_id": pid,
        "problem_title": item_context["title"],
        "difficulty": item_context["difficulty"],
        "topic": item_context["topic"],
    }


def _send_local_coding_turn(
    *,
    session_id: str,
    pid: str,
    item_context: dict[str, Any],
    solved: bool,
    language: str,
    outbound_message: str,
    raw_message: str,
    tenant_id: str,
    user_id: str | None,
) -> dict[str, Any]:
    with _LOCAL_LOCK:
        sess = _LOCAL_SESSIONS.get(session_id)
        if not sess:
            sess = {"mode": "coding", "item_id": pid, "solved": solved, "history": [], "attempts": 0}
            _LOCAL_SESSIONS[session_id] = sess
        history = list(sess["history"])

    def _fallback(_reason: str) -> str:
        return (
            f"Let's break down {item_context['title']} ({item_context['topic']}): "
            "Check your constraints and think about what data structure avoids nested loops, "
            "and test edge cases like empty or single-element input."
        )

    res = run_ai_text(
        feature="coding_tutor_chat",
        skill_prompt=CODING_SOCRATIC_SKILL,
        history=history,
        user_message=outbound_message,
        fallback_fn=_fallback,
        context_blocks={
            "PROBLEM OR QUESTION CONTEXT": (
                f"Title: {item_context['title']}\nTopic: {item_context['topic']} ({item_context['difficulty']})\n"
                f"{item_context['statement']}\nConstraints: {item_context['constraints']}"
            ),
            "CURRENT APPLICATION STATE": f"solved={solved}, language={language}",
        },
        tenant_id=tenant_id,
        user_id=user_id,
        block_code=not solved,
    )

    with _LOCAL_LOCK:
        sess = _LOCAL_SESSIONS.get(session_id)
        if sess is not None:
            sess["history"] = (sess["history"] + [
                {"role": "user", "content": raw_message},
                {"role": "assistant", "content": res["reply"]},
            ])[-12:]

    return {
        "session_id": session_id,
        "problem_id": pid,
        "reply": res["reply"],
        "ai_provider": res["source"],
        "ai_provider_label": f"Direct Gateway ({res['model']})",
        "solved": solved,
        "blocked": res.get("blocked", False),
        "recreated": False,
    }


def send_coding_tutor_message(
    *,
    session_id: str,
    problem_id: str,
    message: str,
    language: str = "python",
    user_code: str = "",
    include_code: bool = False,
    user_id: str | None = None,
    tenant_id: str = DEFAULT_TENANT_ID,
    ai_provider: str | None = None,
) -> dict[str, Any]:
    clean_msg = (message or "").strip()
    if not clean_msg:
        raise ValueError("message must not be blank")

    item_context, reference_context, solved = _load_coding_problem_context(problem_id, user_id=user_id)
    pid = item_context["id"]

    outbound_message = clean_msg
    if include_code and (user_code or "").strip():
        safe_lang = (language or "python").strip()[:20]
        outbound_message = (
            f"{clean_msg}\n\n"
            f"[Learner's current {safe_lang} code]:\n"
            f"```{safe_lang}\n{user_code.strip()[:3500]}\n```"
        )

    if is_tutor_engine_enabled() and not str(session_id).startswith("local-"):
        if user_id:
            check_and_increment_limit(tenant_id, user_id, "coding_tutor_chat", daily_limit=60)
        try:
            res = _send_with_session_recovery(
                session_id=session_id,
                outbound_message=outbound_message,
                solved=solved,
                recreate_fn=lambda: create_tutor_session(
                    "socratic_coding_tutor",
                    item_id=pid,
                    solved=solved,
                    ai_provider=ai_provider,
                    item_context=item_context,
                    reference_context=reference_context,
                ),
                feature="coding_tutor_chat",
                tenant_id=tenant_id,
                user_id=user_id,
            )
            return {**res, "problem_id": pid}
        except TutorEngineError as exc:
            if exc.status_code != 503:
                raise

    return _send_local_coding_turn(
        session_id=session_id,
        pid=pid,
        item_context=item_context,
        solved=solved,
        language=language,
        outbound_message=outbound_message,
        raw_message=clean_msg,
        tenant_id=tenant_id,
        user_id=user_id,
    )


def start_interview_tutor_session(
    *,
    question_id: str,
    ai_provider: str | None = None,
) -> dict[str, Any]:
    item_context = _load_interview_question_context(question_id)
    qid = item_context["id"]
    if is_tutor_engine_enabled():
        try:
            te = create_tutor_session(
                "interview_prep",
                item_id=qid,
                solved=False,
                ai_provider=ai_provider,
                item_context=item_context,
            )
            return {
                **te,
                "question_id": qid,
                "subject": item_context["topic"],
                "difficulty": item_context["difficulty"],
                "question_text": item_context["question"],
            }
        except TutorEngineError as exc:
            if exc.status_code != 503:
                raise

    local = _create_local_session("interview", qid, solved=False)
    return {
        **local,
        "question_id": qid,
        "subject": item_context["topic"],
        "difficulty": item_context["difficulty"],
        "question_text": item_context["question"],
    }


def switch_interview_tutor_question(*, session_id: str, question_id: str) -> dict[str, Any]:
    item_context = _load_interview_question_context(question_id)
    qid = item_context["id"]
    if is_tutor_engine_enabled() and not str(session_id).startswith("local-"):
        try:
            te = update_tutor_session_state(session_id, item_id=qid, item_context=item_context)
            return {
                **te,
                "question_id": qid,
                "subject": item_context["topic"],
                "difficulty": item_context["difficulty"],
                "question_text": item_context["question"],
            }
        except TutorEngineError as exc:
            if exc.status_code != 503:
                raise

    with _LOCAL_LOCK:
        sess = _LOCAL_SESSIONS.setdefault(
            session_id,
            {"mode": "interview", "item_id": qid, "solved": False, "history": [], "attempts": 0},
        )
        sess["item_id"] = qid
        sess["history"] = []
    return {
        "session_id": session_id,
        "ai_provider": "direct_gateway",
        "ai_provider_label": "Direct Gemini / AI Gateway",
        "question_id": qid,
        "subject": item_context["topic"],
        "difficulty": item_context["difficulty"],
        "question_text": item_context["question"],
    }


def _send_local_interview_turn(
    *,
    session_id: str,
    qid: str,
    item_context: dict[str, Any],
    clean_msg: str,
    tenant_id: str,
    user_id: str | None,
) -> dict[str, Any]:
    def _validate(data: dict[str, Any]) -> dict[str, Any]:
        score_0_5 = int(round(max(0, min(5, float(data.get("score_0_5", 0))))))
        bd = data.get("breakdown") or {}
        return {
            "score_0_5": score_0_5,
            "breakdown": {
                "correctness": int(max(0, min(100, float(bd.get("correctness", score_0_5 * 20))))),
                "completeness": int(max(0, min(100, float(bd.get("completeness", score_0_5 * 20))))),
                "clarity": int(max(0, min(100, float(bd.get("clarity", score_0_5 * 20))))),
            },
            "correct_concepts": [str(x) for x in (data.get("correct_concepts") or [])][:6],
            "missing_concepts": [str(x) for x in (data.get("missing_concepts") or [])][:6],
            "incorrect_concepts": [str(x) for x in (data.get("incorrect_concepts") or [])][:6],
            "feedback": str(data.get("feedback") or "Evaluated against rubric."),
            "suggested_improvement": str(data.get("suggested_improvement") or "Review missing concepts."),
            "followup_question": str(data.get("followup_question") or "").strip(),
        }

    eval_res = run_ai_json(
        feature="interview_tutor_chat",
        task="interview_rubric_score",
        prompt_version="v1",
        skill_prompt=INTERVIEW_EVAL_SKILL,
        user_prompt=f"Learner answer:\n{clean_msg[:3000]}",
        validator_fn=_validate,
        fallback_fn=lambda _err: _deterministic_interview_fallback(
            clean_msg,
            item_context.get("reference_concepts") or [],
            item_context.get("common_mistakes") or [],
        ),
        context_blocks={
            "PROBLEM OR QUESTION CONTEXT": (
                f"Subject: {item_context['topic']}\nQuestion: {item_context['question']}\n"
                f"Expected key points: {item_context.get('reference_concepts')}\n"
                f"Common mistakes: {item_context.get('common_mistakes')}\n"
                f"Rubric (0-5): {item_context.get('rubric')}"
            )
        },
        tenant_id=tenant_id,
        user_id=user_id,
        untrusted_inputs=[clean_msg],
    )

    with _LOCAL_LOCK:
        sess = _LOCAL_SESSIONS.setdefault(
            session_id,
            {"mode": "interview", "item_id": qid, "solved": False, "history": [], "attempts": 0},
        )
        sess["attempts"] = int(sess.get("attempts", 0)) + 1
        attempt_no = sess["attempts"]

    score_100 = int(round((int(eval_res["score_0_5"]) / 5.0) * 100))
    threshold = 60
    reply_parts = [eval_res["feedback"], f"Suggested improvement: {eval_res['suggested_improvement']}"]
    if eval_res.get("followup_question"):
        reply_parts.append(f"Follow-up: {eval_res['followup_question']}")
    meta = eval_res.get("_meta") or {}

    return {
        "session_id": session_id,
        "question_id": qid,
        "reply": "\n\n".join(reply_parts),
        "ai_provider": meta.get("source") or "direct_gateway",
        "ai_provider_label": f"Direct Gateway ({meta.get('model', 'gemini')})",
        "recreated": False,
        "evaluation": {
            "score": score_100,
            "score_0_5": eval_res["score_0_5"],
            "accepted": score_100 >= threshold,
            "threshold": threshold,
            "attempt": attempt_no,
            "breakdown": eval_res["breakdown"],
            "correct_concepts": eval_res["correct_concepts"],
            "missing_concepts": eval_res["missing_concepts"],
            "incorrect_concepts": eval_res["incorrect_concepts"],
        },
    }


def send_interview_tutor_message(
    *,
    session_id: str,
    question_id: str,
    message: str,
    user_id: str | None = None,
    tenant_id: str = DEFAULT_TENANT_ID,
    ai_provider: str | None = None,
) -> dict[str, Any]:
    clean_msg = (message or "").strip()
    if not clean_msg:
        raise ValueError("message must not be blank")

    qid = _validate_uuid(question_id, "question_id")
    item_context = _load_interview_question_context(qid)

    if is_tutor_engine_enabled() and not str(session_id).startswith("local-"):
        if user_id:
            check_and_increment_limit(tenant_id, user_id, "interview_tutor_chat", daily_limit=60)
        try:
            res = _send_with_session_recovery(
                session_id=session_id,
                outbound_message=clean_msg,
                solved=None,
                recreate_fn=lambda: create_tutor_session(
                    "interview_prep",
                    item_id=qid,
                    solved=False,
                    ai_provider=ai_provider,
                    item_context=item_context,
                ),
                feature="interview_tutor_chat",
                tenant_id=tenant_id,
                user_id=user_id,
            )
            return {**res, "question_id": qid}
        except TutorEngineError as exc:
            if exc.status_code != 503:
                raise

    return _send_local_interview_turn(
        session_id=session_id,
        qid=qid,
        item_context=item_context,
        clean_msg=clean_msg,
        tenant_id=tenant_id,
        user_id=user_id,
    )


def clear_tutor_chat_session(session_id: str) -> dict[str, Any]:
    if is_tutor_engine_enabled() and not str(session_id).startswith("local-"):
        try:
            return clear_tutor_session(session_id)
        except TutorEngineError as exc:
            if exc.status_code != 503:
                raise
    with _LOCAL_LOCK:
        sess = _LOCAL_SESSIONS.get(session_id)
        if sess is not None:
            sess["history"] = []
            sess["attempts"] = 0
    return {"session_id": session_id, "cleared": True}


def delete_tutor_chat_session(session_id: str) -> dict[str, Any]:
    if is_tutor_engine_enabled() and not str(session_id).startswith("local-"):
        try:
            return delete_tutor_session(session_id)
        except TutorEngineError as exc:
            if exc.status_code != 503:
                raise
    with _LOCAL_LOCK:
        _LOCAL_SESSIONS.pop(session_id, None)
        _COACH_SESSION_META.pop(session_id, None)
    return {"session_id": session_id, "deleted": True}


def _normalize_coach_pack(pack_id: str | None) -> str:
    clean = (pack_id or "").strip()
    if clean not in ALLOWED_COACH_PACKS:
        raise ValueError(
            f"Unsupported pack_id '{pack_id}'. Expected one of: {', '.join(ALLOWED_COACH_PACKS)}"
        )
    return clean


def start_general_coach_session(
    *,
    pack_id: str,
    user_id: str | None = None,
    ai_provider: str | None = None,
) -> dict[str, Any]:
    """Start a pack-locked `general-ai-coach` session on `tutor-engine`, falling back to local Gemini gateway."""
    clean_pack = _normalize_coach_pack(pack_id)
    if is_tutor_engine_enabled():
        try:
            te = create_tutor_session(
                GENERAL_COACH_MODULE,
                item_id=clean_pack,
                solved=False,
                ai_provider=ai_provider,
            )
            te_sid = te["session_id"]
            _COACH_SESSION_META[te_sid] = {
                "pack_id": clean_pack,
                "user_id": user_id,
                "ai_provider": ai_provider,
            }
            return {**te, "pack_id": clean_pack}
        except TutorEngineError as exc:
            if exc.status_code != 503:
                raise

    local = _create_local_session(GENERAL_COACH_MODULE, clean_pack, solved=False)
    _COACH_SESSION_META[local["session_id"]] = {
        "pack_id": clean_pack,
        "user_id": user_id,
        "ai_provider": ai_provider,
    }
    return {**local, "pack_id": clean_pack}


def switch_general_coach_pack(
    *,
    session_id: str,
    pack_id: str,
    user_id: str | None = None,
) -> dict[str, Any]:
    """Switch an active `general-ai-coach` session to another pack (wiping turn history)."""
    clean_pack = _normalize_coach_pack(pack_id)
    if is_tutor_engine_enabled() and not str(session_id).startswith("local-"):
        try:
            te = update_tutor_session_state(session_id, item_id=clean_pack)
            meta = _COACH_SESSION_META.get(session_id) or {}
            _COACH_SESSION_META[session_id] = {
                "pack_id": clean_pack,
                "user_id": user_id if user_id is not None else meta.get("user_id"),
                "ai_provider": meta.get("ai_provider"),
            }
            return {**te, "pack_id": clean_pack}
        except TutorEngineError as exc:
            if exc.status_code != 503:
                raise

    with _LOCAL_LOCK:
        sess = _LOCAL_SESSIONS.setdefault(
            session_id,
            {"mode": GENERAL_COACH_MODULE, "item_id": clean_pack, "solved": False, "history": [], "attempts": 0},
        )
        sess["item_id"] = clean_pack
        sess["history"] = []
    meta = _COACH_SESSION_META.get(session_id) or {}
    _COACH_SESSION_META[session_id] = {
        "pack_id": clean_pack,
        "user_id": user_id if user_id is not None else meta.get("user_id"),
        "ai_provider": meta.get("ai_provider"),
    }
    return {
        "session_id": session_id,
        "ai_provider": "direct_gateway",
        "ai_provider_label": "Direct Gemini / AI Gateway",
        "pack_id": clean_pack,
    }


def send_general_coach_message(
    *,
    session_id: str,
    pack_id: str | None = None,
    message: str,
    user_id: str | None = None,
    tenant_id: str = DEFAULT_TENANT_ID,
    extra_context: str | None = None,
    ai_provider: str | None = None,
) -> dict[str, Any]:
    """Forward a coaching turn to `tutor-engine` `general-ai-coach`, falling back to grounded `tutor_service`."""
    clean_msg = (message or "").strip()
    if not clean_msg:
        raise ValueError("message must not be blank")
    meta = _COACH_SESSION_META.get(session_id) or {}
    chosen_pack = pack_id if pack_id is not None else meta.get("pack_id") or "placement_engineering"
    clean_pack = _normalize_coach_pack(chosen_pack)

    if meta.get("pack_id") and pack_id is not None and meta["pack_id"] != clean_pack:
        raise PermissionError(
            f"Session is locked to package '{meta['pack_id']}' and cannot be used for '{clean_pack}'."
        )

    outbound = clean_msg
    if extra_context and extra_context.strip():
        outbound = f"{extra_context.strip()}\n\nLearner Question: {clean_msg}"

    chosen_provider = ai_provider or meta.get("ai_provider")

    if is_tutor_engine_enabled() and not str(session_id).startswith("local-"):
        if user_id:
            check_and_increment_limit(tenant_id, user_id, "general_ai_coach", daily_limit=60)
        try:
            def _recreate() -> dict[str, Any]:
                return create_tutor_session(
                    GENERAL_COACH_MODULE,
                    item_id=clean_pack,
                    solved=False,
                    ai_provider=chosen_provider,
                )

            res = _send_with_session_recovery(
                session_id=session_id,
                outbound_message=outbound,
                solved=None,
                recreate_fn=_recreate,
                feature="general_ai_coach",
                tenant_id=tenant_id,
                user_id=user_id,
            )
            active_sid = res.get("session_id") or session_id
            _COACH_SESSION_META[active_sid] = {
                "pack_id": clean_pack,
                "user_id": user_id if user_id is not None else meta.get("user_id"),
                "ai_provider": chosen_provider,
            }
            return {**res, "pack_id": clean_pack}
        except TutorEngineError as exc:
            if exc.status_code != 503:
                raise

    # Direct grounded AI Gateway fallback via package-isolated tutor_service
    from services.tutor_service import submit_coach_message

    with _LOCAL_LOCK:
        sess = _LOCAL_SESSIONS.setdefault(
            session_id,
            {"mode": GENERAL_COACH_MODULE, "item_id": clean_pack, "solved": False, "history": [], "attempts": 0},
        )
        db_sid = sess.get("db_session_id")
        history_pairs = [
            (str(h.get("user") or ""), str(h.get("assistant") or ""))
            for h in sess.get("history", [])[-4:]
        ]

    coach_res = submit_coach_message(
        user_id=user_id,
        tenant_id=tenant_id,
        pack_id=clean_pack,
        message=clean_msg,
        question_text=extra_context,
        session_id=db_sid if user_id else None,
        guest_history=None if user_id else history_pairs,
        allow_tutor_engine=False,
    )
    reply_text = coach_res.get("answer") or coach_res.get("explanation") or ""
    with _LOCAL_LOCK:
        if session_id in _LOCAL_SESSIONS:
            if user_id and coach_res.get("session_id"):
                _LOCAL_SESSIONS[session_id]["db_session_id"] = coach_res["session_id"]
            if not user_id:
                _LOCAL_SESSIONS[session_id].setdefault("history", []).append(
                    {"user": clean_msg, "assistant": reply_text}
                )

    _COACH_SESSION_META[session_id] = {
        "pack_id": clean_pack,
        "user_id": user_id if user_id is not None else meta.get("user_id"),
        "ai_provider": chosen_provider,
    }
    return {
        "session_id": session_id,
        "pack_id": clean_pack,
        "reply": reply_text,
        "ai_provider": (coach_res.get("meta") or {}).get("source", "direct_gateway"),
        "ai_provider_label": f"Direct Gateway ({(coach_res.get('meta') or {}).get('model', 'gemini')})",
        "recreated": False,
        "grounded": coach_res,
    }
