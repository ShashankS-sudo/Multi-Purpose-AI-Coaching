"""Database-backed Coding Tutor & Interview Prep chat orchestration via standalone `tutor-engine`."""
from __future__ import annotations

import time
import uuid
from typing import Any, Callable

from services.ai_gateway import (
    DEFAULT_TENANT_ID,
    check_and_increment_limit,
    log_ai_usage,
)
from services.coaching_service import _is_problem_solved
from services.db import get_db_connection
from services.tutor_engine_client import (
    TutorEngineError,
    chat_tutor_session,
    clear_tutor_session,
    create_tutor_session,
    delete_tutor_session,
    update_tutor_session_state,
)


class TutorItemNotFoundError(ValueError):
    """Raised when a coding problem or interview question UUID does not exist in PostgreSQL."""


def _validate_uuid(raw_id: str, label: str) -> str:
    clean = str(raw_id or "").strip()
    try:
        return str(uuid.UUID(clean))
    except ValueError as exc:
        raise ValueError(f"Invalid {label}: '{raw_id}'") from exc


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
    if user_id:
        check_and_increment_limit(tenant_id, user_id, "coding_tutor_chat", daily_limit=60)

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


def start_interview_tutor_session(
    *,
    question_id: str,
    ai_provider: str | None = None,
) -> dict[str, Any]:
    item_context = _load_interview_question_context(question_id)
    qid = item_context["id"]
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


def switch_interview_tutor_question(*, session_id: str, question_id: str) -> dict[str, Any]:
    item_context = _load_interview_question_context(question_id)
    qid = item_context["id"]
    te = update_tutor_session_state(session_id, item_id=qid, item_context=item_context)
    return {
        **te,
        "question_id": qid,
        "subject": item_context["topic"],
        "difficulty": item_context["difficulty"],
        "question_text": item_context["question"],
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
    if user_id:
        check_and_increment_limit(tenant_id, user_id, "interview_tutor_chat", daily_limit=60)

    qid = _validate_uuid(question_id, "question_id")

    def _recreate() -> dict[str, Any]:
        item_context = _load_interview_question_context(qid)
        return create_tutor_session(
            "interview_prep",
            item_id=qid,
            solved=False,
            ai_provider=ai_provider,
            item_context=item_context,
        )

    res = _send_with_session_recovery(
        session_id=session_id,
        outbound_message=clean_msg,
        solved=None,
        recreate_fn=_recreate,
        feature="interview_tutor_chat",
        tenant_id=tenant_id,
        user_id=user_id,
    )
    return {**res, "question_id": qid}


def clear_tutor_chat_session(session_id: str) -> dict[str, Any]:
    return clear_tutor_session(session_id)


def delete_tutor_chat_session(session_id: str) -> dict[str, Any]:
    return delete_tutor_session(session_id)
