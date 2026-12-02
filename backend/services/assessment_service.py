"""E4 Assessment Engine, E5 Mastery & Readiness Scoring, E6 Daily Plan Engine & Explanations."""
from __future__ import annotations

import hashlib
import random
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Any

from psycopg.types.json import Jsonb

from services.ai_gateway import DEFAULT_TENANT_ID, run_ai_json
from services.db import get_db_connection

PACK_ID = "placement_engineering"

QUIZ_SOURCES: dict[str, dict[str, str]] = {
    "aptitude": {
        "q_table": "questions",
        "key_table": "question_answer_keys",
        "attempt_table": "attempts",
        "domain_prefix": "aptitude_",
    },
    "cs_fundamentals": {
        "q_table": "cs_fundamentals_questions",
        "key_table": "cs_fundamentals_answer_keys",
        "attempt_table": "cs_attempts",
        "domain_prefix": "cs_",
        "pack_id": "placement_engineering",
    },
    "school": {
        "q_table": "school_questions",
        "key_table": "school_question_answer_keys",
        "attempt_table": "school_attempts",
        "domain_prefix": "school_",
        "pack_id": "school_revision",
    },
}

READINESS_WEIGHTS = {
    "aptitude": 0.25,
    "coding": 0.30,
    "interview": 0.25,
    "cs_fundamentals": 0.10,
    "consistency": 0.10,
}

NODE_GROUPS = {
    "aptitude": ("aptitude_quant", "aptitude_logical", "aptitude_verbal"),
    "coding": ("coding_arrays", "coding_strings", "coding_recursion", "coding_trees"),
    "cs_fundamentals": ("cs_dbms", "cs_os", "cs_cn", "cs_oop", "cs_dsa", "cs_daa", "cs_se_sd", "cs_coa"),
}


def _confidence_label(attempts_count: int) -> str:
    if attempts_count < 5:
        return "low"
    if attempts_count < 15:
        return "medium"
    return "high"


def compute_weighted_mastery(records: list[tuple[bool, str | None]]) -> float:
    """Compute 0-100 mastery weighting difficulty and recency (newest records weighted highest)."""
    if not records:
        return 0.0
    diff_w = {"easy": 0.85, "medium": 1.0, "hard": 1.2}
    n = len(records)
    num, den = 0.0, 0.0
    for idx, (is_correct, diff) in enumerate(records):
        # records ordered oldest -> newest; exponential-like recency ramp 0.5 .. 1.5
        recency = 0.5 + ((idx + 1) / max(1, n))
        w = recency * diff_w.get((diff or "medium").lower(), 1.0)
        den += w
        if is_correct:
            num += w
    return round((num / max(1e-9, den)) * 100.0, 2)


def update_node_mastery(cur, *, user_id: str, tenant_id: str, node_id: str) -> dict[str, Any]:
    """Recompute and persist mastery + daily snapshot for one taxonomy node."""
    records: list[tuple[bool, str | None]] = []

    if node_id.startswith("aptitude_"):
        cur.execute(
            "SELECT is_correct, difficulty FROM attempts WHERE user_id = %s::uuid AND node_id = %s ORDER BY created_at ASC;",
            (user_id, node_id),
        )
        records = [(bool(r[0]), r[1]) for r in cur.fetchall()]
    elif node_id.startswith("cs_"):
        cur.execute(
            "SELECT is_correct, difficulty FROM cs_attempts WHERE user_id = %s::uuid AND node_id = %s ORDER BY created_at ASC;",
            (user_id, node_id),
        )
        records = [(bool(r[0]), r[1]) for r in cur.fetchall()]
    elif node_id.startswith("coding_"):
        cur.execute(
            """
            SELECT (cs.status = 'Accepted'), cp.difficulty
            FROM code_submissions cs
            JOIN coding_problems cp ON cp.id = cs.problem_id
            WHERE cs.user_id = %s::uuid AND cp.node_id = %s AND cs.run_type = 'submit'
            ORDER BY cs.created_at ASC;
            """,
            (user_id, node_id),
        )
        records = [(bool(r[0]), r[1]) for r in cur.fetchall()]
    elif node_id.startswith("school_"):
        cur.execute(
            "SELECT is_correct, difficulty FROM school_attempts WHERE user_id = %s::uuid AND node_id = %s ORDER BY created_at ASC;",
            (user_id, node_id),
        )
        records = [(bool(r[0]), r[1]) for r in cur.fetchall()]

    node_pack_id = "school_revision" if node_id.startswith("school_") else PACK_ID
    score = compute_weighted_mastery(records)
    cnt = len(records)
    conf = _confidence_label(cnt)

    cur.execute(
        """
        INSERT INTO mastery (user_id, tenant_id, pack_id, node_id, mastery, confidence, attempts, updated_at)
        VALUES (%s::uuid, %s::uuid, %s, %s, %s, %s, %s, NOW())
        ON CONFLICT (user_id, node_id) DO UPDATE SET
            mastery = EXCLUDED.mastery,
            confidence = EXCLUDED.confidence,
            attempts = EXCLUDED.attempts,
            updated_at = NOW();
        """,
        (user_id, tenant_id, node_pack_id, node_id, score, conf, cnt),
    )
    today = date.today()
    cur.execute(
        "DELETE FROM mastery_snapshots WHERE user_id = %s::uuid AND node_id = %s AND snapshot_date = %s;",
        (user_id, node_id, today),
    )
    cur.execute(
        """
        INSERT INTO mastery_snapshots (tenant_id, user_id, node_id, snapshot_date, mastery)
        VALUES (%s::uuid, %s::uuid, %s, %s, %s);
        """,
        (tenant_id, user_id, node_id, today, score),
    )
    return {"node_id": node_id, "mastery": score, "confidence": conf, "attempts": cnt}


def start_practice_session(
    *,
    user_id: str,
    tenant_id: str,
    source: str = "aptitude",
    node_id: str | None = None,
    mode: str = "practice",
    count: int = 10,
    duration_minutes: int = 20,
) -> dict[str, Any]:
    if source not in QUIZ_SOURCES:
        raise ValueError(f"Unsupported quiz source '{source}'. Expected: {list(QUIZ_SOURCES)}")
    if mode not in ("practice", "mock_test", "placement_check"):
        mode = "practice"
    cfg = QUIZ_SOURCES[source]
    count = max(1, min(50, int(count)))

    with get_db_connection() as conn:
        cur = conn.cursor()
        if node_id:
            cur.execute(
                f"SELECT id, node_id, difficulty, stem, options FROM {cfg['q_table']} WHERE node_id = %s;",
                (node_id,),
            )
        else:
            cur.execute(f"SELECT id, node_id, difficulty, stem, options FROM {cfg['q_table']};")
        pool = cur.fetchall()
        if not pool:
            raise ValueError("No questions available for the selected filter.")

        seed = random.randint(10000, 999999)
        rng = random.Random(seed)
        selected = list(pool)
        rng.shuffle(selected)
        selected = selected[:count]

        q_ids = [str(r[0]) for r in selected]
        session_id = str(uuid.uuid4())
        deadline = datetime.now(timezone.utc) + timedelta(minutes=duration_minutes)

        session_pack_id = cfg.get("pack_id", PACK_ID)
        cur.execute(
            """
            INSERT INTO practice_sessions (
                id, tenant_id, user_id, pack_id, mode, node_id, deadline, status, question_order, shuffle_seed
            )
            VALUES (%s::uuid, %s::uuid, %s::uuid, %s, %s, %s, %s, 'in_progress', %s, %s);
            """,
            (session_id, tenant_id, user_id, session_pack_id, mode, node_id, deadline, Jsonb(q_ids), seed),
        )
        conn.commit()

    return {
        "session_id": session_id,
        "source": source,
        "mode": mode,
        "node_id": node_id,
        "deadline": deadline.isoformat(),
        "total_questions": len(selected),
        "questions": [
            {
                "id": str(r[0]),
                "node_id": r[1],
                "difficulty": r[2],
                "stem": r[3],
                "options": r[4],
            }
            for r in selected
        ],
    }


def submit_practice_answer(
    *,
    session_id: str | None,
    user_id: str,
    tenant_id: str,
    source: str,
    question_id: str,
    chosen_option: str,
    time_taken_seconds: float = 0.0,
    idempotency_key: str | None = None,
) -> dict[str, Any]:
    if source not in QUIZ_SOURCES:
        raise ValueError(f"Unsupported quiz source '{source}'")
    cfg = QUIZ_SOURCES[source]
    raw_idem = idempotency_key or f"{user_id}:{session_id or 'single'}:{question_id}"
    idem = hashlib.sha256(raw_idem.encode("utf-8")).hexdigest() if len(raw_idem) > 95 else raw_idem

    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            f"""
            SELECT q.node_id, q.difficulty, k.correct_option, k.explanation
            FROM {cfg['q_table']} q
            JOIN {cfg['key_table']} k ON k.question_id = q.id
            WHERE q.id = %s::uuid;
            """,
            (question_id,),
        )
        row = cur.fetchone()
        if not row:
            raise ValueError("Question or answer key not found.")

        node_id, difficulty, correct_opt, explanation = row
        is_correct = chosen_option.strip().upper() == correct_opt.strip().upper()

        cur.execute(
            f"""
            INSERT INTO {cfg['attempt_table']} (
                tenant_id, session_id, user_id, question_id, node_id,
                chosen_option, is_correct, difficulty, time_taken_seconds, idempotency_key
            )
            VALUES (%s::uuid, %s::uuid, %s::uuid, %s::uuid, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (idempotency_key) DO NOTHING;
            """,
            (
                tenant_id, session_id, user_id, question_id, node_id,
                chosen_option.upper(), is_correct, difficulty, time_taken_seconds, idem,
            ),
        )
        mastery_info = update_node_mastery(cur, user_id=user_id, tenant_id=tenant_id, node_id=node_id)
        conn.commit()

    return {
        "question_id": question_id,
        "node_id": node_id,
        "chosen_option": chosen_option.upper(),
        "correct_option": correct_opt,
        "is_correct": is_correct,
        "explanation": explanation,
        "mastery": mastery_info,
    }


def finish_practice_session(
    *,
    session_id: str,
    user_id: str,
    tenant_id: str,
    source: str = "aptitude",
) -> dict[str, Any]:
    if source not in QUIZ_SOURCES:
        raise ValueError(f"Unsupported quiz source '{source}'")
    cfg = QUIZ_SOURCES[source]

    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            f"""
            SELECT node_id, is_correct
            FROM {cfg['attempt_table']}
            WHERE session_id = %s::uuid AND user_id = %s::uuid;
            """,
            (session_id, user_id),
        )
        rows = cur.fetchall()
        cur.execute(
            "UPDATE practice_sessions SET status = 'completed', finished_at = NOW() WHERE id = %s::uuid AND user_id = %s::uuid;",
            (session_id, user_id),
        )

        by_node: dict[str, list[bool]] = {}
        for nid, ok in rows:
            by_node.setdefault(nid, []).append(bool(ok))

        strong, weak = [], []
        breakdown = {}
        for nid, vals in by_node.items():
            pct = round((sum(1 for v in vals if v) / len(vals)) * 100.0, 1)
            breakdown[nid] = {"correct": sum(1 for v in vals if v), "total": len(vals), "accuracy_pct": pct}
            if pct >= 70.0:
                strong.append(nid)
            else:
                weak.append(nid)

        cur.execute(
            """
            INSERT INTO assessment_reports (session_id, tenant_id, strong_areas, weak_areas, evidence_json)
            VALUES (%s::uuid, %s::uuid, %s, %s, %s)
            ON CONFLICT (session_id) DO UPDATE SET
                strong_areas = EXCLUDED.strong_areas,
                weak_areas = EXCLUDED.weak_areas,
                evidence_json = EXCLUDED.evidence_json;
            """,
            (session_id, tenant_id, Jsonb(strong), Jsonb(weak), Jsonb(breakdown)),
        )
        conn.commit()

    readiness = compute_readiness_snapshot(user_id=user_id, tenant_id=tenant_id)
    total = len(rows)
    correct = sum(1 for _, ok in rows if ok)
    return {
        "session_id": session_id,
        "status": "completed",
        "correct": correct,
        "total": total,
        "accuracy_pct": round((correct / max(1, total)) * 100.0, 1),
        "strong_areas": strong,
        "weak_areas": weak,
        "breakdown": breakdown,
        "readiness_score": readiness["readiness_score"],
    }


def compute_readiness_snapshot(*, user_id: str, tenant_id: str) -> dict[str, Any]:
    """Compute weighted Pack 1 Readiness Score & per-node mastery snapshot."""
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT node_id, mastery, confidence, attempts FROM mastery WHERE user_id = %s::uuid;",
            (user_id,),
        )
        m_map = {
            r[0]: {"mastery": float(r[1]), "confidence": r[2], "attempts": int(r[3])}
            for r in cur.fetchall()
        }

        # Interview average converted from 0-5 to 0-100
        cur.execute(
            """
            SELECT (ct.scores->>'score_0_5')::float
            FROM conversation_turns ct
            JOIN conversation_sessions cs ON cs.id = ct.session_id
            WHERE cs.user_id = %s::uuid AND cs.activity_type = 'technical_interview'
              AND ct.evaluation_status = 'evaluated' AND ct.scores ? 'score_0_5';
            """,
            (user_id,),
        )
        int_scores = [float(r[0]) for r in cur.fetchall() if r[0] is not None]
        interview_pct = round((sum(int_scores) / max(1, len(int_scores))) * 20.0, 2) if int_scores else 0.0

        # Consistency over last 7 days (active days with attempts, submissions, or interview turns)
        cur.execute(
            """
            SELECT COUNT(DISTINCT d)::int FROM (
                SELECT DATE(created_at) AS d FROM attempts WHERE user_id = %s::uuid AND created_at >= NOW() - INTERVAL '7 days'
                UNION
                SELECT DATE(created_at) AS d FROM cs_attempts WHERE user_id = %s::uuid AND created_at >= NOW() - INTERVAL '7 days'
                UNION
                SELECT DATE(created_at) AS d FROM code_submissions WHERE user_id = %s::uuid AND created_at >= NOW() - INTERVAL '7 days'
                UNION
                SELECT DATE(started_at) AS d FROM conversation_sessions WHERE user_id = %s::uuid AND started_at >= NOW() - INTERVAL '7 days'
            ) t;
            """,
            (user_id, user_id, user_id, user_id),
        )
        active_days = int(cur.fetchone()[0] or 0)
        consistency_pct = round(min(100.0, (active_days / 5.0) * 100.0), 2)

        def _avg_group(nodes: tuple[str, ...]) -> float:
            vals = [m_map[nid]["mastery"] for nid in nodes if nid in m_map]
            return round(sum(vals) / len(vals), 2) if vals else 0.0

        apt_score = _avg_group(NODE_GROUPS["aptitude"])
        coding_score = _avg_group(NODE_GROUPS["coding"])
        cs_score = _avg_group(NODE_GROUPS["cs_fundamentals"])

        readiness = round(
            apt_score * READINESS_WEIGHTS["aptitude"]
            + coding_score * READINESS_WEIGHTS["coding"]
            + interview_pct * READINESS_WEIGHTS["interview"]
            + cs_score * READINESS_WEIGHTS["cs_fundamentals"]
            + consistency_pct * READINESS_WEIGHTS["consistency"],
            2,
        )

        explanation = (
            f"Aptitude {apt_score}% (25%) + Coding {coding_score}% (30%) + "
            f"Interview {interview_pct}% (25%) + CS {cs_score}% (10%) + Consistency {consistency_pct}% (10%)"
        )
        cur.execute(
            """
            INSERT INTO score_snapshots (tenant_id, user_id, pack_id, snapshot_date, readiness_score, explanation)
            VALUES (%s::uuid, %s::uuid, %s, %s, %s, %s);
            """,
            (tenant_id, user_id, PACK_ID, date.today(), readiness, explanation),
        )
        conn.commit()

    return {
        "readiness_score": readiness,
        "explanation": explanation,
        "components": {
            "aptitude": apt_score,
            "coding": coding_score,
            "interview": interview_pct,
            "cs_fundamentals": cs_score,
            "consistency": consistency_pct,
        },
        "active_days_7d": active_days,
        "node_mastery": m_map,
    }


def explain_mcq_question(
    *,
    source: str,
    question_id: str,
    user_id: str | None = None,
    tenant_id: str = DEFAULT_TENANT_ID,
) -> dict[str, Any]:
    """Generate and cache a concise step-by-step MCQ explanation via E8 AI Gateway."""
    if source not in QUIZ_SOURCES:
        raise ValueError(f"Unsupported quiz source '{source}'")
    cfg = QUIZ_SOURCES[source]

    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            f"""
            SELECT q.stem, q.options, k.correct_option, k.explanation
            FROM {cfg['q_table']} q
            JOIN {cfg['key_table']} k ON k.question_id = q.id
            WHERE q.id = %s::uuid;
            """,
            (question_id,),
        )
        row = cur.fetchone()
        if not row:
            raise ValueError("Question not found.")
    stem, options, correct_opt, base_expl = row

    def _validate(data: dict[str, Any]) -> dict[str, Any]:
        steps = [str(s) for s in (data.get("steps") or []) if str(s).strip()]
        if not steps:
            raise ValueError("Missing explanation steps")
        return {
            "summary": str(data.get("summary") or base_expl),
            "steps": steps[:5],
            "key_takeaway": str(data.get("key_takeaway") or base_expl),
        }

    def _resolve_correct_option_text() -> str:
        if isinstance(options, dict):
            return str(options.get(correct_opt, ""))
        if isinstance(options, list):
            target = str(correct_opt).strip().upper()
            for idx_opt, item in enumerate(options):
                if isinstance(item, dict):
                    item_key = str(item.get("key") or (["A", "B", "C", "D"][idx_opt] if idx_opt < 4 else "")).strip().upper()
                    if item_key == target:
                        return str(item.get("text") or item.get("label") or "")
                elif idx_opt < 4 and ["A", "B", "C", "D"][idx_opt] == target:
                    return str(item)
        return ""

    def _fallback(_err: str) -> dict[str, Any]:
        opt_text = _resolve_correct_option_text()
        suffix = f" — {opt_text}" if opt_text else ""
        return {
            "summary": f"Correct Answer: Option {correct_opt}{suffix}",
            "steps": [
                f"Review question prompt: {stem}",
                f"Apply core concept: {base_expl}",
            ],
            "key_takeaway": base_expl,
        }

    return run_ai_json(
        feature="mcq_explanation",
        task=f"{source}_explain",
        prompt_version="v1",
        skill_prompt=(
            "Explain why the verified option is correct in 2-4 crisp bullet steps at the learner's level. "
            'Return ONLY JSON: {"summary": "...", "steps": ["..."], "key_takeaway": "..."}.'
        ),
        user_prompt=f"Question: {stem}\nOptions: {options}\nVerified Correct Option: {correct_opt}\nReference Note: {base_expl}",
        validator_fn=_validate,
        fallback_fn=_fallback,
        tenant_id=tenant_id,
        user_id=user_id,
        pack_id=cfg.get("pack_id", PACK_ID),
        cache_payload={"source": source, "question_id": question_id},
    )


def get_or_create_daily_plan(
    *,
    user_id: str,
    tenant_id: str,
    daily_minutes: int = 60,
) -> dict[str, Any]:
    """Rule-based E6 Daily Plan fitting daily_minutes, carrying forward uncompleted yesterday items."""
    daily_minutes = max(15, min(180, int(daily_minutes)))
    today = date.today()
    yesterday = today - timedelta(days=1)

    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT id FROM plans WHERE user_id = %s::uuid AND plan_date = %s;",
            (user_id, today),
        )
        p_row = cur.fetchone()
        if p_row:
            plan_id = str(p_row[0])
        else:
            plan_id = str(uuid.uuid4())
            cur.execute(
                "INSERT INTO plans (id, tenant_id, user_id, plan_date) VALUES (%s::uuid, %s::uuid, %s::uuid, %s);",
                (plan_id, tenant_id, user_id, today),
            )

            # Check yesterday's pending/failed items for gentle carry-over
            cur.execute(
                """
                SELECT pi.id, pi.activity_type, pi.node_id, pi.estimated_minutes
                FROM plan_items pi
                JOIN plans p ON p.id = pi.plan_id
                WHERE p.user_id = %s::uuid AND p.plan_date = %s AND pi.status IN ('pending', 'failed')
                LIMIT 2;
                """,
                (user_id, yesterday),
            )
            carry_rows = cur.fetchall()

            # Find weakest taxonomy nodes
            cur.execute(
                """
                SELECT tn.id, tn.name, COALESCE(m.mastery, 0) AS sc
                FROM taxonomy_nodes tn
                LEFT JOIN mastery m ON m.node_id = tn.id AND m.user_id = %s::uuid
                WHERE tn.pack_id = %s AND tn.parent_id IS NOT NULL
                ORDER BY sc ASC, tn.id ASC;
                """,
                (user_id, PACK_ID),
            )
            node_rank = cur.fetchall()

            items_to_create: list[tuple[str, str | None, int, str, str | None]] = []
            used_mins = 0
            for cid, act_type, nid, mins in carry_rows:
                if used_mins + mins <= daily_minutes:
                    items_to_create.append((act_type, nid, mins, "Carried over gently from yesterday", str(cid)))
                    used_mins += mins

            # Allocate remaining budget across weakest Aptitude, CS, Coding, and Interview
            templates = [
                ("aptitude_practice", next((n[0] for n in node_rank if n[0].startswith("aptitude_")), "aptitude_quant"), 15, "Target weakest aptitude topic"),
                ("cs_fundamentals_quiz", next((n[0] for n in node_rank if n[0].startswith("cs_")), "cs_dbms"), 15, "Reinforce CS fundamentals (10% Readiness)"),
                ("coding_practice", next((n[0] for n in node_rank if n[0].startswith("coding_")), "coding_arrays"), 20, "Solve 1 problem with Socratic hints"),
                ("technical_interview", None, 15, "5-question mock interview practice"),
            ]
            for act_type, nid, mins, reason in templates:
                if used_mins + mins <= daily_minutes:
                    items_to_create.append((act_type, nid, mins, reason, None))
                    used_mins += mins

            if not items_to_create:
                items_to_create.append(("aptitude_practice", "aptitude_quant", daily_minutes, "Quick daily warm-up", None))

            for act_type, nid, mins, reason, carried_id in items_to_create:
                cur.execute(
                    """
                    INSERT INTO plan_items (plan_id, tenant_id, activity_type, node_id, estimated_minutes, status, reason, carried_from)
                    VALUES (%s::uuid, %s::uuid, %s, %s, %s, 'pending', %s, %s::uuid);
                    """,
                    (plan_id, tenant_id, act_type, nid, mins, reason, carried_id),
                )
            conn.commit()

        cur.execute(
            """
            SELECT id, activity_type, node_id, estimated_minutes, status, reason, carried_from, completed_at
            FROM plan_items
            WHERE plan_id = %s::uuid
            ORDER BY id;
            """,
            (plan_id,),
        )
        items = [
            {
                "id": str(r[0]),
                "activity_type": r[1],
                "node_id": r[2],
                "estimated_minutes": r[3],
                "status": r[4],
                "reason": r[5],
                "carried_from": str(r[6]) if r[6] else None,
                "completed_at": r[7].isoformat() if r[7] else None,
            }
            for r in cur.fetchall()
        ]
    return {"plan_id": plan_id, "plan_date": today.isoformat(), "daily_minutes": daily_minutes, "items": items}


def update_plan_item_status(*, item_id: str, user_id: str, tenant_id: str, status: str) -> dict[str, Any]:
    if status not in ("pending", "completed", "skipped", "failed"):
        raise ValueError("Invalid plan item status")
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            UPDATE plan_items pi
            SET status = %s,
                completed_at = CASE WHEN %s = 'completed' THEN NOW() ELSE NULL END
            FROM plans p
            WHERE pi.plan_id = p.id AND pi.id = %s::uuid AND p.user_id = %s::uuid AND p.tenant_id = %s::uuid
            RETURNING pi.id, pi.status;
            """,
            (status, status, item_id, user_id, tenant_id),
        )
        row = cur.fetchone()
        conn.commit()
    if not row:
        raise ValueError("Plan item not found")
    return {"id": str(row[0]), "status": row[1]}
