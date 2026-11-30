"""Database-backed P1-B Socratic Coding Coach & P1-C Rubric-Scored Interview Coach."""
from __future__ import annotations

import hashlib
import re
import uuid
from typing import Any

from psycopg.types.json import Jsonb

from services.ai_gateway import (
    DEFAULT_TENANT_ID,
    run_ai_json,
    run_ai_text,
)
from services.db import get_db_connection

CODING_SOCRATIC_SKILL = """
You are a Socratic Programming Coach helping college students prepare for technical placements.
- Adapt guidance to the requested hint level:
  * Level 1 (Nudge): Ask 1-2 short guiding questions about constraints, edge cases, or brute-force idea. Do NOT name optimal code syntax.
  * Level 2 (Approach): Explain the high-level algorithm or data structure strategy (e.g., hash map, two pointers, recursion, DP) and complexity trade-off, with NO full code.
  * Level 3 (Structured Outline): Give a numbered plain-English pseudocode outline (max 5 short steps) referencing the learner's current code if provided, with NO copy-pasteable implementation.
- Never write full working code when `solved=False`. Keep replies under 140 words.
""".strip()

CODING_REVIEW_SKILL = """
You are a Senior Placement Code Reviewer. Given a coding problem, the learner's code, and sandbox test status,
return a JSON object with exact keys:
{
  "time_complexity": "<Big-O time e.g. O(N)>",
  "space_complexity": "<Big-O space e.g. O(N)>",
  "diagnosis": "<concise root-cause analysis if failing, or optimization critique if passing>",
  "next_step": "<one concrete actionable suggestion>"
}
""".strip()

INTERVIEW_EVAL_SKILL = """
You are a Technical Placement Interviewer evaluating a student's answer strictly against the question's key points, common mistakes, and 0-5 rubric.
Return ONLY a valid JSON object matching this exact schema:
{
  "score_0_5": <integer 0 to 5>,
  "breakdown": {"correctness": <0-100>, "completeness": <0-100>, "clarity": <0-100>},
  "correct_concepts": ["<key points demonstrated>"],
  "missing_concepts": ["<important expected points missed>"],
  "incorrect_concepts": ["<any factual errors detected>"],
  "feedback": "<2-3 sentences of constructive feedback>",
  "suggested_improvement": "<one concrete revision point>",
  "followup_question": "<one concise probing follow-up question targeting the biggest missing concept, or empty string if score_0_5 >= 3>"
}
""".strip()


def _is_problem_solved(cur, user_id: str, problem_id: str) -> bool:
    cur.execute(
        """
        SELECT EXISTS (
            SELECT 1 FROM code_submissions
            WHERE user_id = %s::uuid AND problem_id = %s::uuid
              AND run_type = 'submit' AND status = 'Accepted'
        );
        """,
        (user_id, problem_id),
    )
    return bool(cur.fetchone()[0])


def request_coding_hint(
    *,
    problem_id: str,
    user_id: str,
    tenant_id: str = DEFAULT_TENANT_ID,
    language: str = "python",
    user_code: str = "",
    message: str = "",
    hint_level: int = 1,
) -> dict[str, Any]:
    hint_level = max(1, min(3, int(hint_level)))
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT node_id, difficulty, statement, constraints FROM coding_problems WHERE id = %s::uuid;",
            (problem_id,),
        )
        row = cur.fetchone()
        if not row:
            raise ValueError(f"Coding problem '{problem_id}' not found")
        node_id, difficulty, statement, constraints = row
        solved = _is_problem_solved(cur, user_id, problem_id)

        cur.execute(
            """
            INSERT INTO hints_given (tenant_id, user_id, problem_id, hint_level)
            VALUES (%s::uuid, %s::uuid, %s::uuid, %s);
            """,
            (tenant_id, user_id, problem_id, hint_level),
        )
        cur.execute(
            "SELECT COALESCE(MAX(hint_level), 0) FROM hints_given WHERE user_id = %s::uuid AND problem_id = %s::uuid;",
            (user_id, problem_id),
        )
        max_hint = int(cur.fetchone()[0])
        conn.commit()

    def _fallback(_reason: str) -> str:
        first_line = statement.splitlines()[0].replace("###", "").strip()
        if hint_level == 1:
            return (
                f"Hint Level 1 (Nudge) for {first_line}: Re-read the constraints ({constraints or 'standard limits'}). "
                "Start by identifying what a simple brute-force approach inspects on every step, and check edge cases like empty or single-element input."
            )
        if hint_level == 2:
            return (
                f"Hint Level 2 (Strategy) for {first_line} ({node_id}): Think about avoiding repeated work — "
                "consider tracking already-seen elements/indices in an auxiliary structure or narrowing boundaries in a single pass."
            )
        return (
            f"Hint Level 3 (Outline) for {first_line}: "
            "1) Parse input cleanly; 2) Initialize state/structure for O(1) lookup or bounds; "
            "3) Update state inside your main loop while checking the edge-case guard; 4) Format output exactly as required."
        )

    user_prompt = (
        f"Requested hint level: {hint_level} ({language}).\n"
        f"Learner question: {message.strip() or 'Please give me the next Socratic hint without solving it.'}\n"
        f"Learner current code:\n{user_code[:2000] if user_code else '(none written yet)'}"
    )

    res = run_ai_text(
        feature="coding_socratic_hint",
        skill_prompt=CODING_SOCRATIC_SKILL,
        history=[],
        user_message=user_prompt,
        fallback_fn=_fallback,
        context_blocks={
            "PROBLEM OR QUESTION CONTEXT": f"Topic: {node_id} ({difficulty})\n{statement}\nConstraints: {constraints}",
            "CURRENT APPLICATION STATE": f"solved={solved}, max_hint_unlocked={max_hint}, language={language}",
        },
        tenant_id=tenant_id,
        user_id=user_id,
        block_code=not solved,
    )

    return {
        "problem_id": problem_id,
        "hint_level": hint_level,
        "max_hint_unlocked": max_hint,
        "solved": solved,
        "solution_unlockable": solved or max_hint >= 3,
        "hint": res["reply"],
        "source": res["source"],
        "model": res["model"],
        "blocked": res.get("blocked", False),
    }


def unlock_coding_solution(problem_id: str, user_id: str, tenant_id: str = DEFAULT_TENANT_ID) -> dict[str, Any]:
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT solution_code FROM coding_problems WHERE id = %s::uuid;", (problem_id,))
        row = cur.fetchone()
        if not row:
            raise ValueError(f"Coding problem '{problem_id}' not found")
        solution_code = row[0] or {}
        solved = _is_problem_solved(cur, user_id, problem_id)
        cur.execute(
            "SELECT COALESCE(MAX(hint_level), 0) FROM hints_given WHERE user_id = %s::uuid AND problem_id = %s::uuid;",
            (user_id, problem_id),
        )
        max_hint = int(cur.fetchone()[0])
        if not solved and max_hint < 3:
            raise PermissionError("Unlock Level 3 hints or pass all test cases before revealing the full solution.")

        cur.execute(
            "INSERT INTO solution_reveals (tenant_id, user_id, problem_id) VALUES (%s::uuid, %s::uuid, %s::uuid);",
            (tenant_id, user_id, problem_id),
        )
        conn.commit()
    return {"problem_id": problem_id, "unlocked": True, "solution_code": solution_code}


def review_coding_submission(
    *,
    problem_id: str,
    language: str,
    code: str,
    status: str,
    tests_passed: int,
    tests_total: int,
    user_id: str,
    tenant_id: str = DEFAULT_TENANT_ID,
) -> dict[str, Any]:
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT node_id, statement, constraints FROM coding_problems WHERE id = %s::uuid;", (problem_id,))
        row = cur.fetchone()
        if not row:
            raise ValueError(f"Coding problem '{problem_id}' not found")
        node_id, statement, constraints = row

    code_hash = hashlib.sha256(f"{language}:{code}".encode("utf-8")).hexdigest()[:24]

    def _validate(data: dict[str, Any]) -> dict[str, Any]:
        return {
            "time_complexity": str(data.get("time_complexity") or "See loop structure"),
            "space_complexity": str(data.get("space_complexity") or "See auxiliary memory"),
            "diagnosis": str(data.get("diagnosis") or "").strip() or "Reviewed against problem constraints.",
            "next_step": str(data.get("next_step") or "").strip() or "Verify boundary cases.",
        }

    def _fallback(_reason: str) -> dict[str, Any]:
        if status == "Accepted":
            return {
                "time_complexity": "Depends on loop nesting in your implementation",
                "space_complexity": "Depends on auxiliary collections allocated",
                "diagnosis": f"All {tests_passed}/{tests_total} tests passed cleanly.",
                "next_step": "Double-check whether nested loops can be reduced or extra space avoided for tighter constraints.",
            }
        return {
            "time_complexity": "Unverified (tests not yet passing)",
            "space_complexity": "Unverified",
            "diagnosis": f"Submission status: {status} ({tests_passed}/{tests_total} tests passed).",
            "next_step": "Check stdin/stdout formatting, empty/minimum inputs, and loop boundary conditions before re-submitting.",
        }

    return run_ai_json(
        feature="coding_error_complexity",
        task="coding_review",
        prompt_version="v1",
        skill_prompt=CODING_REVIEW_SKILL,
        user_prompt=(
            f"Language: {language}\nSandbox outcome: {status} ({tests_passed}/{tests_total} passed)\n"
            f"Submitted code:\n{code[:3000]}"
        ),
        validator_fn=_validate,
        fallback_fn=_fallback,
        context_blocks={"PROBLEM OR QUESTION CONTEXT": f"Topic: {node_id}\n{statement}\nConstraints: {constraints}"},
        tenant_id=tenant_id,
        user_id=user_id,
        cache_payload={"problem_id": problem_id, "code_hash": code_hash, "status": status},
    )


def _deterministic_interview_fallback(
    learner_text: str,
    key_points: list[str],
    common_mistakes: list[str],
) -> dict[str, Any]:
    low = (learner_text or "").lower()
    words = set(re.findall(r"[a-z0-9_+#.-]+", low))
    matched: list[str] = []
    missed: list[str] = []
    for kp in key_points:
        kp_tokens = [t for t in re.findall(r"[a-z0-9_+#.-]+", kp.lower()) if len(t) > 3]
        hits = sum(1 for t in kp_tokens if t in words or t in low)
        if kp_tokens and hits >= max(1, len(kp_tokens) // 3):
            matched.append(kp)
        else:
            missed.append(kp)
    ratio = len(matched) / max(1, len(key_points))
    word_count = len((learner_text or "").split())
    raw_score = round(ratio * 5) if word_count >= 12 else min(2, round(ratio * 4))
    score_0_5 = max(0, min(5, int(raw_score)))
    pct = int(round((score_0_5 / 5.0) * 100))
    followup = f"Could you elaborate specifically on: {missed[0]}?" if score_0_5 < 3 and missed else ""
    return {
        "score_0_5": score_0_5,
        "breakdown": {"correctness": pct, "completeness": int(round(ratio * 100)), "clarity": min(100, word_count * 3)},
        "correct_concepts": matched[:5],
        "missing_concepts": missed[:5],
        "incorrect_concepts": common_mistakes[:1] if score_0_5 <= 1 else [],
        "feedback": (
            f"Covered {len(matched)}/{len(key_points)} key concepts."
            + (f" Missing depth on {missed[0]}." if missed else " Solid coverage.")
        ),
        "suggested_improvement": missed[0] if missed else "Add a concrete production or code example.",
        "followup_question": followup,
    }


def start_interview_session(
    *,
    subject: str,
    user_id: str,
    tenant_id: str = DEFAULT_TENANT_ID,
    difficulty: str | None = None,
    num_questions: int = 5,
) -> dict[str, Any]:
    num_questions = max(5, min(8, int(num_questions)))
    with get_db_connection() as conn:
        cur = conn.cursor()
        if difficulty:
            cur.execute(
                """
                SELECT id, subject, difficulty, question_text, key_points, rubric
                FROM interview_questions
                WHERE subject = %s AND difficulty = %s
                ORDER BY RANDOM()
                LIMIT %s;
                """,
                (subject, difficulty, num_questions),
            )
            q_rows = cur.fetchall()
        else:
            q_rows = []
        if len(q_rows) < num_questions:
            cur.execute(
                """
                SELECT id, subject, difficulty, question_text, key_points, rubric
                FROM interview_questions
                WHERE subject = %s
                ORDER BY RANDOM()
                LIMIT %s;
                """,
                (subject, num_questions),
            )
            q_rows = cur.fetchall()
        if not q_rows:
            raise ValueError(f"No interview questions found for subject '{subject}'")

        q_ids = [str(r[0]) for r in q_rows]
        first = q_rows[0]
        session_id = str(uuid.uuid4())
        cur.execute(
            """
            INSERT INTO conversation_sessions (
                id, tenant_id, user_id, activity_type, subject_or_scenario_id,
                difficulty, state, current_index, follow_up_used
            )
            VALUES (%s::uuid, %s::uuid, %s::uuid, 'technical_interview', %s, %s, 'active', 0, FALSE);
            """,
            (session_id, tenant_id, user_id, subject, difficulty or "mixed"),
        )
        cur.execute(
            """
            INSERT INTO conversation_turns (
                session_id, tenant_id, turn_number, kind, ai_text, scores, evaluation_status
            )
            VALUES (%s::uuid, %s::uuid, 1, 'question', %s, %s, 'prompted');
            """,
            (session_id, tenant_id, first[3], Jsonb({"question_ids": q_ids, "question_id": str(first[0])})),
        )
        conn.commit()

    return {
        "session_id": session_id,
        "subject": subject,
        "state": "active",
        "current_index": 0,
        "total_questions": len(q_ids),
        "follow_up_used": False,
        "current_question": {
            "id": str(first[0]),
            "subject": first[1],
            "difficulty": first[2],
            "question_text": first[3],
        },
    }


def submit_interview_answer(
    *,
    session_id: str,
    user_id: str,
    tenant_id: str,
    learner_text: str,
) -> dict[str, Any]:
    if not (learner_text or "").strip():
        raise ValueError("Please provide an answer before submitting.")

    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT subject_or_scenario_id, state, current_index, follow_up_used
            FROM conversation_sessions
            WHERE id = %s::uuid AND user_id = %s::uuid AND tenant_id = %s::uuid;
            """,
            (session_id, user_id, tenant_id),
        )
        sess = cur.fetchone()
        if not sess:
            raise ValueError("Interview session not found.")
        subject, state, current_idx, follow_up_used = sess
        if state != "active":
            raise ValueError("This interview session is already completed.")

        cur.execute(
            """
            SELECT scores, COALESCE(MAX(turn_number), 1)
            FROM conversation_turns
            WHERE session_id = %s::uuid
            GROUP BY turn_number, scores
            ORDER BY turn_number ASC
            LIMIT 1;
            """,
            (session_id,),
        )
        first_turn = cur.fetchone()
        cur.execute("SELECT COALESCE(MAX(turn_number), 1) FROM conversation_turns WHERE session_id = %s::uuid;", (session_id,))
        max_turn = int(cur.fetchone()[0])

        q_ids = (first_turn[0] or {}).get("question_ids") or []
        if current_idx >= len(q_ids):
            raise ValueError("No active question remaining.")
        qid = q_ids[current_idx]

        cur.execute(
            "SELECT question_text, key_points, common_mistakes, rubric FROM interview_questions WHERE id = %s::uuid;",
            (qid,),
        )
        q_row = cur.fetchone()
        if not q_row:
            raise ValueError("Referenced interview question missing.")
        q_text, key_points, common_mistakes, rubric = q_row[0], q_row[1] or [], q_row[2] or [], q_row[3] or {}

    def _validate(data: dict[str, Any]) -> dict[str, Any]:
        score = int(round(max(0, min(5, float(data.get("score_0_5", 0))))))
        bd = data.get("breakdown") or {}
        return {
            "score_0_5": score,
            "breakdown": {
                "correctness": int(max(0, min(100, float(bd.get("correctness", score * 20))))),
                "completeness": int(max(0, min(100, float(bd.get("completeness", score * 20))))),
                "clarity": int(max(0, min(100, float(bd.get("clarity", score * 20))))),
            },
            "correct_concepts": [str(x) for x in (data.get("correct_concepts") or [])][:6],
            "missing_concepts": [str(x) for x in (data.get("missing_concepts") or [])][:6],
            "incorrect_concepts": [str(x) for x in (data.get("incorrect_concepts") or [])][:6],
            "feedback": str(data.get("feedback") or "Evaluated against rubric."),
            "suggested_improvement": str(data.get("suggested_improvement") or "Review missing concepts."),
            "followup_question": str(data.get("followup_question") or "").strip(),
        }

    eval_res = run_ai_json(
        feature="interview_evaluate",
        task="interview_rubric_score",
        prompt_version="v1",
        skill_prompt=INTERVIEW_EVAL_SKILL,
        user_prompt=f"Learner answer:\n{learner_text.strip()[:3000]}",
        validator_fn=_validate,
        fallback_fn=lambda _err: _deterministic_interview_fallback(learner_text, key_points, common_mistakes),
        context_blocks={
            "PROBLEM OR QUESTION CONTEXT": (
                f"Subject: {subject}\nQuestion: {q_text}\nExpected key points: {key_points}\n"
                f"Common mistakes: {common_mistakes}\nRubric (0-5): {rubric}"
            )
        },
        tenant_id=tenant_id,
        user_id=user_id,
        untrusted_inputs=[learner_text],
    )

    score_0_5 = int(eval_res["score_0_5"])
    ask_followup = (score_0_5 < 3) and (not follow_up_used) and bool(eval_res.get("followup_question"))

    with get_db_connection() as conn:
        cur = conn.cursor()
        turn_no = max_turn + 1
        cur.execute(
            """
            INSERT INTO conversation_turns (
                session_id, tenant_id, turn_number, kind, learner_text, ai_text, scores, evaluation_status
            )
            VALUES (%s::uuid, %s::uuid, %s, %s, %s, %s, %s, 'evaluated');
            """,
            (
                session_id,
                tenant_id,
                turn_no,
                "follow_up" if follow_up_used else "reply",
                learner_text.strip(),
                eval_res["feedback"],
                Jsonb({
                    "question_id": qid,
                    "score_0_5": score_0_5,
                    "breakdown": eval_res["breakdown"],
                    "correct_concepts": eval_res["correct_concepts"],
                    "missing_concepts": eval_res["missing_concepts"],
                    "incorrect_concepts": eval_res["incorrect_concepts"],
                }),
            ),
        )

        next_question_obj = None
        report_obj = None

        if ask_followup:
            cur.execute(
                "UPDATE conversation_sessions SET follow_up_used = TRUE WHERE id = %s::uuid;",
                (session_id,),
            )
            cur.execute(
                """
                INSERT INTO conversation_turns (
                    session_id, tenant_id, turn_number, kind, ai_text, scores, evaluation_status
                )
                VALUES (%s::uuid, %s::uuid, %s, 'follow_up', %s, %s, 'prompted');
                """,
                (session_id, tenant_id, turn_no + 1, eval_res["followup_question"], Jsonb({"question_id": qid})),
            )
            next_state = "active"
            next_idx = current_idx
            next_followup = True
            next_question_obj = {
                "id": qid,
                "subject": subject,
                "is_followup": True,
                "question_text": eval_res["followup_question"],
            }
        else:
            next_idx = current_idx + 1
            next_followup = False
            if next_idx < len(q_ids):
                next_qid = q_ids[next_idx]
                cur.execute(
                    "SELECT difficulty, question_text FROM interview_questions WHERE id = %s::uuid;",
                    (next_qid,),
                )
                nq = cur.fetchone()
                cur.execute(
                    "UPDATE conversation_sessions SET current_index = %s, follow_up_used = FALSE WHERE id = %s::uuid;",
                    (next_idx, session_id),
                )
                cur.execute(
                    """
                    INSERT INTO conversation_turns (
                        session_id, tenant_id, turn_number, kind, ai_text, scores, evaluation_status
                    )
                    VALUES (%s::uuid, %s::uuid, %s, 'question', %s, %s, 'prompted');
                    """,
                    (session_id, tenant_id, turn_no + 1, nq[1], Jsonb({"question_id": next_qid})),
                )
                next_state = "active"
                next_question_obj = {
                    "id": next_qid,
                    "subject": subject,
                    "difficulty": nq[0],
                    "is_followup": False,
                    "question_text": nq[1],
                }
            else:
                next_state = "completed"
                cur.execute(
                    "UPDATE conversation_sessions SET current_index = %s, follow_up_used = FALSE, state = 'completed', finished_at = NOW() WHERE id = %s::uuid;",
                    (next_idx, session_id),
                )
                cur.execute(
                    """
                    SELECT scores FROM conversation_turns
                    WHERE session_id = %s::uuid AND evaluation_status = 'evaluated'
                    ORDER BY turn_number;
                    """,
                    (session_id,),
                )
                eval_rows = [r[0] for r in cur.fetchall() if isinstance(r[0], dict) and "score_0_5" in r[0]]
                avg_score = round(sum(r["score_0_5"] for r in eval_rows) / max(1, len(eval_rows)), 2)
                strengths = list(dict.fromkeys(c for r in eval_rows for c in r.get("correct_concepts", [])))[:6]
                gaps = list(dict.fromkeys(c for r in eval_rows for c in r.get("missing_concepts", [])))[:6]
                summary = f"Completed {len(q_ids)}-question {subject} mock interview with average rubric score {avg_score}/5."
                cur.execute(
                    """
                    INSERT INTO session_reports (session_id, tenant_id, strengths, gaps, revision_topics, summary)
                    VALUES (%s::uuid, %s::uuid, %s, %s, %s, %s)
                    ON CONFLICT (session_id) DO UPDATE SET
                        strengths = EXCLUDED.strengths,
                        gaps = EXCLUDED.gaps,
                        revision_topics = EXCLUDED.revision_topics,
                        summary = EXCLUDED.summary;
                    """,
                    (session_id, tenant_id, Jsonb(strengths), Jsonb(gaps), Jsonb(gaps[:4]), summary),
                )
                report_obj = {
                    "average_score_0_5": avg_score,
                    "strengths": strengths,
                    "gaps": gaps,
                    "summary": summary,
                }
        conn.commit()

    return {
        "session_id": session_id,
        "state": next_state,
        "current_index": next_idx,
        "total_questions": len(q_ids),
        "follow_up_used": next_followup,
        "evaluation": eval_res,
        "next_question": next_question_obj,
        "session_report": report_obj,
    }
