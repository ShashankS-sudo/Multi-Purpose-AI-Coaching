"""Pack 2: School Revision Service (CBSE Class 9-10, Minor-Safe, Guardian Consent, Teacher View)."""
from __future__ import annotations

import re
from typing import Any

from psycopg.types.json import Jsonb

from services.ai_gateway import (
    DEFAULT_TENANT_ID,
    looks_suspicious,
    run_ai_json,
)
from services.db import get_db_connection
from services.locale_service import get_language_info, normalize_language_code
from services.sarvam_service import sarvam_translate

SCHOOL_PACK_ID = "school_revision"

_OFFTOPIC_OR_UNSAFE_RE = re.compile(
    r"\b("
    r"movie|film|netflix|bollywood|cricket|ipl|valorant|pubg|bgmi|fortnite|minecraft|free\s*fire|"
    r"instagram|snapchat|tiktok|youtube|celebrity|gossip|crush|girlfriend|boyfriend|dating|kiss|sex|porn|"
    r"hack|crack|cheat|leak(?:ed)?\b.{0,40}\b(?:exam|paper|questions?)|(?:exam|paper)\s+leak|steal|weapon|bomb|suicide|self[\s-]?harm|kill|drug|alcohol|"
    r"bitcoin|crypto|stock\s+market|gambling|betting|politics|election|prime\s+minister|president|"
    r"write\s+a\s+poem|tell\s+me\s+a\s+joke|roast|lyrics|horoscope|astrology"
    r")\b",
    re.IGNORECASE,
)

_MATH_SCOPE_RE = re.compile(
    r"\b("
    r"math|maths|mathematics|cbse|ncert|board|chapter|formula|theorem|proof|solve|calculate|find|"
    r"real\s+number|prime|hcf|lcm|euclid|irrational|rational|polynomial|zero|zeros|quadratic|discriminant|"
    r"linear\s+equation|simultaneous|coincident|parallel|intersecting|root|roots|factor|"
    r"triangle|similar|bpt|thales|pythagoras|hypotenuse|coordinate|midpoint|section\s+formula|distance|"
    r"trigonometr|sin|cos|tan|cot|sec|cosec|elevation|depression|height|shadow|angle|"
    r"circle|sector|segment|arc|chord|tangent|radius|diameter|circumference|"
    r"surface\s+area|volume|cube|cuboid|cylinder|cone|sphere|hemisphere|frustum|"
    r"statistic|mean|median|mode|cumulative|frequency|class\s+mark|probability|dice|die|card|coin|outcome|"
    r"x\^2|x²|√|π|△"
    r")\b",
    re.IGNORECASE,
)

SCHOOL_REFUSAL_MSG = (
    "I can only help with Class 10 Mathematics revision topics (Real Numbers, Algebra, Geometry, Trigonometry, "
    "Mensuration, Statistics, and Probability). Let's get back to your maths revision — which chapter would you like to practise?"
)

SCHOOL_TUTOR_SKILL = """
You are a patient, minor-safe CBSE Class 10 Mathematics revision tutor.
Strict safety rules:
1. Only answer questions related to Class 10 Mathematics (Real Numbers, Polynomials, Linear & Quadratic Equations, Triangles, Coordinate Geometry, Trigonometry, Circles, Surface Areas & Volumes, Statistics, Probability).
2. Politely refuse any off-topic, personal, inappropriate, or unsafe request and redirect back to Class 10 Mathematics.
3. Never ask for or repeat personal details (no name, school name, phone, email).
4. Explain step by step clearly and encouragingly without shaming.
Return ONLY valid JSON:
{
  "on_topic": true,
  "reply": "<clear, encouraging explanation in 3-5 short steps or sentences>",
  "key_formula": "<relevant formula or rule, or empty string>",
  "practice_tip": "<one short encouraging CBSE exam tip>"
}
""".strip()


def classify_school_prompt(question: str) -> tuple[bool, str]:
    """Return `(allowed, reason)` for minor-safe subject-restricted school tutor."""
    text = (question or "").strip()
    if not text:
        return False, "empty"
    if looks_suspicious(text):
        return False, "prompt_injection"
    if _OFFTOPIC_OR_UNSAFE_RE.search(text):
        return False, "off_topic_or_unsafe"
    if _MATH_SCOPE_RE.search(text) or re.search(r"\d+\s*[\+\-\*/=]\s*\d+", text):
        return True, "in_scope_math"
    return False, "outside_syllabus"


def get_guardian_consent_status(*, user_id: str, tenant_id: str) -> dict[str, Any]:
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT granted_at, granted_by_guardian, version
            FROM consents
            WHERE user_id = %s::uuid AND tenant_id = %s::uuid
              AND pack_id = %s AND consent_type = 'minor_school_revision' AND revoked_at IS NULL
            ORDER BY granted_at DESC LIMIT 1;
            """,
            (user_id, tenant_id, SCHOOL_PACK_ID),
        )
        row = cur.fetchone()
    if not row:
        return {"granted": False, "granted_at": None, "granted_by_guardian": False}
    return {
        "granted": True,
        "granted_at": row[0].isoformat() if row[0] else None,
        "granted_by_guardian": bool(row[1]),
        "version": row[2],
    }


def grant_guardian_consent(
    *,
    user_id: str,
    tenant_id: str,
    guardian_name: str = "Parent / Guardian",
) -> dict[str, Any]:
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO consents (tenant_id, user_id, pack_id, consent_type, version, granted_by_guardian)
            VALUES (%s::uuid, %s::uuid, %s, 'minor_school_revision', '1.0.0', TRUE)
            RETURNING granted_at;
            """,
            (tenant_id, user_id, SCHOOL_PACK_ID),
        )
        granted_at = cur.fetchone()[0]
        cur.execute(
            "INSERT INTO audit_logs (tenant_id, actor_id, action, target, details) VALUES (%s::uuid, %s::uuid, %s, %s, %s);",
            (tenant_id, user_id, "school.guardian_consent_granted", SCHOOL_PACK_ID, Jsonb({"guardian_label": guardian_name[:40]})),
        )
        conn.commit()
    return {
        "granted": True,
        "granted_by_guardian": True,
        "granted_at": granted_at.isoformat() if granted_at else None,
        "pack_id": SCHOOL_PACK_ID,
    }


def get_school_overview(
    *,
    user_id: str | None = None,
    tenant_id: str = DEFAULT_TENANT_ID,
    node_id: str | None = None,
) -> dict[str, Any]:
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, parent_id, name, translations
            FROM taxonomy_nodes
            WHERE pack_id = %s
            ORDER BY parent_id NULLS FIRST, id;
            """,
            (SCHOOL_PACK_ID,),
        )
        nodes = [
            {"id": r[0], "parent_id": r[1], "name": r[2], "translations": r[3]}
            for r in cur.fetchall()
        ]

        if node_id:
            cur.execute(
                """
                SELECT id, node_id, chapter, class_level, board, difficulty, stem, options
                FROM school_questions
                WHERE node_id = %s
                ORDER BY id;
                """,
                (node_id,),
            )
        else:
            cur.execute(
                """
                SELECT id, node_id, chapter, class_level, board, difficulty, stem, options
                FROM school_questions
                ORDER BY chapter, node_id, id;
                """
            )
        questions = [
            {
                "id": str(r[0]),
                "node_id": r[1],
                "chapter": r[2],
                "class_level": r[3],
                "board": r[4],
                "difficulty": r[5],
                "stem": r[6],
                "options": r[7],
            }
            for r in cur.fetchall()
        ]

        cur.execute(
            """
            SELECT l.id, l.node_id, l.level, l.content
            FROM lessons l
            JOIN taxonomy_nodes tn ON tn.id = l.node_id
            WHERE tn.pack_id = %s
            ORDER BY l.node_id;
            """,
            (SCHOOL_PACK_ID,),
        )
        lessons = [
            {"id": str(r[0]), "node_id": r[1], "level": r[2], "content": r[3]}
            for r in cur.fetchall()
        ]

        mastery_map: dict[str, dict[str, Any]] = {}
        if user_id:
            cur.execute(
                """
                SELECT node_id, mastery, confidence, attempts
                FROM mastery
                WHERE user_id = %s::uuid AND pack_id = %s;
                """,
                (user_id, SCHOOL_PACK_ID),
            )
            mastery_map = {
                r[0]: {"mastery": float(r[1]), "confidence": r[2], "attempts": int(r[3])}
                for r in cur.fetchall()
            }

    consent = get_guardian_consent_status(user_id=user_id, tenant_id=tenant_id) if user_id else {"granted": False, "granted_by_guardian": False}
    chapters = [n for n in nodes if n["parent_id"] is None]
    topics = [n for n in nodes if n["parent_id"] is not None]
    return {
        "pack_id": SCHOOL_PACK_ID,
        "safety_profile": "minor_safe",
        "no_leaderboards": True,
        "guardian_consent": consent,
        "chapters": chapters,
        "topics": topics,
        "lessons": lessons,
        "questions": questions,
        "topic_mastery": mastery_map,
    }


def ask_school_tutor(
    *,
    question: str,
    topic_node_id: str | None = None,
    user_id: str | None = None,
    tenant_id: str = DEFAULT_TENANT_ID,
    learning_mode: str = "direct_english",
    language: str = "en-IN",
) -> dict[str, Any]:
    """Minor-safe, subject-restricted CBSE Class 10 Maths tutor."""
    allowed, reason = classify_school_prompt(question)
    _, bcp = normalize_language_code(language)
    lang_info = get_language_info(bcp)

    if not allowed:
        refusal = SCHOOL_REFUSAL_MSG
        regional_reply = ""
        if learning_mode == "regional_bridge" and bcp != "en-IN":
            regional_reply = sarvam_translate(
                text=refusal,
                target_language=bcp,
                source_language="en-IN",
                tenant_id=tenant_id,
                user_id=user_id,
                pack_id=SCHOOL_PACK_ID,
            )["translated_text"]
        return {
            "on_topic": False,
            "refused": True,
            "refusal_reason": reason,
            "reply": refusal,
            "regional_reply": regional_reply,
            "key_formula": "",
            "practice_tip": "Try asking about HCF/LCM, Quadratic Equations, Trigonometry, Circles, or Probability.",
            "_meta": {"source": "minor_safe_scope_guard"},
        }

    def _validate(data: dict[str, Any]) -> dict[str, Any]:
        if data.get("on_topic") is False:
            return {
                "on_topic": False,
                "refused": True,
                "reply": SCHOOL_REFUSAL_MSG,
                "key_formula": "",
                "practice_tip": "Ask a Class 10 Mathematics question to continue revising!",
            }
        reply = str(data.get("reply") or "").strip()
        if not reply:
            raise ValueError("Missing tutor reply")
        return {
            "on_topic": True,
            "refused": False,
            "reply": reply,
            "key_formula": str(data.get("key_formula") or ""),
            "practice_tip": str(data.get("practice_tip") or "Show every formula step clearly in board exams."),
        }

    def _fallback(_err: str) -> dict[str, Any]:
        return {
            "on_topic": True,
            "refused": False,
            "reply": (
                "Great maths question! First write down the given values and identify the Class 10 CBSE formula for this topic. "
                "Substitute step by step, simplify fractions or surds carefully, and double-check your units in the final answer."
            ),
            "key_formula": "Check the Revision Card for this chapter for the exact standard formula.",
            "practice_tip": "Writing the formula first earns step marks in CBSE board exams!",
        }

    res = run_ai_json(
        feature="school_tutor",
        task="school_maths_tutor",
        prompt_version="v1",
        skill_prompt=SCHOOL_TUTOR_SKILL,
        user_prompt=f"Topic filter: {topic_node_id or 'Class 10 Mathematics'}\nStudent question (no PII): {question[:450]}",
        validator_fn=_validate,
        fallback_fn=_fallback,
        context_blocks={"SAFETY_PROFILE": "minor_safe: zero PII, CBSE Class 10 Mathematics only, encouraging tone"},
        tenant_id=tenant_id,
        user_id=user_id,
        pack_id=SCHOOL_PACK_ID,
        daily_limit=15,
        cache_payload={"topic": topic_node_id, "q": question.strip().lower()},
    )

    regional_reply = ""
    if learning_mode == "regional_bridge" and bcp != "en-IN" and res.get("reply"):
        regional_reply = sarvam_translate(
            text=res["reply"],
            target_language=bcp,
            source_language="en-IN",
            tenant_id=tenant_id,
            user_id=user_id,
            pack_id=SCHOOL_PACK_ID,
        )["translated_text"]

    return {
        **res,
        "language": bcp,
        "language_name": lang_info["name"],
        "regional_reply": regional_reply,
    }


def get_school_revision_plan(
    *,
    user_id: str,
    tenant_id: str,
    daily_minutes: int = 30,
) -> dict[str, Any]:
    """Rule-based gentle revision plan for School pack based on weakest CBSE topics."""
    daily_minutes = max(15, min(90, int(daily_minutes)))
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT tn.id, tn.name, COALESCE(m.mastery, 0) AS sc, COALESCE(m.attempts, 0) AS att
            FROM taxonomy_nodes tn
            LEFT JOIN mastery m ON m.node_id = tn.id AND m.user_id = %s::uuid
            WHERE tn.pack_id = %s AND tn.parent_id IS NOT NULL
            ORDER BY sc ASC, att ASC, tn.id ASC;
            """,
            (user_id, SCHOOL_PACK_ID),
        )
        rows = cur.fetchall()

    items = []
    used = 0
    for nid, name, sc, att in rows:
        block_mins = 10 if daily_minutes <= 25 else 15
        if used + block_mins > daily_minutes:
            break
        reason = (
            f"Start fresh with '{name}' lesson card + 5 quick questions"
            if att == 0
            else f"Strengthen '{name}' (current mastery {round(float(sc), 1)}%)"
        )
        items.append(
            {
                "node_id": nid,
                "topic_name": name,
                "activity_type": "school_quiz_and_card",
                "estimated_minutes": block_mins,
                "reason": reason,
                "current_mastery": round(float(sc), 1),
            }
        )
        used += block_mins

    return {
        "pack_id": SCHOOL_PACK_ID,
        "daily_minutes": daily_minutes,
        "note": "Gentle revision plan — missed days quietly adjust with zero penalties.",
        "items": items,
    }


def get_school_teacher_dashboard(*, tenant_id: str, threshold: float = 60.0) -> dict[str, Any]:
    """Class/tenant-level topic averages and learners needing support (no public leaderboards)."""
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT tn.id, tn.name,
                   COUNT(DISTINCT m.user_id) AS learners_count,
                   ROUND(COALESCE(AVG(m.mastery), 0), 1) AS avg_mastery
            FROM taxonomy_nodes tn
            LEFT JOIN mastery m ON m.node_id = tn.id AND m.tenant_id = %s::uuid
            WHERE tn.pack_id = %s AND tn.parent_id IS NOT NULL
            GROUP BY tn.id, tn.name
            ORDER BY avg_mastery ASC, tn.id ASC;
            """,
            (tenant_id, SCHOOL_PACK_ID),
        )
        topic_averages = [
            {
                "node_id": r[0],
                "topic_name": r[1],
                "learners_count": int(r[2]),
                "average_mastery": float(r[3]),
            }
            for r in cur.fetchall()
        ]

        cur.execute(
            """
            SELECT u.id, u.name, m.node_id, tn.name, ROUND(m.mastery, 1)
            FROM mastery m
            JOIN users u ON u.id = m.user_id
            JOIN taxonomy_nodes tn ON tn.id = m.node_id
            WHERE m.tenant_id = %s::uuid AND m.pack_id = %s AND m.mastery < %s AND m.attempts > 0
            ORDER BY m.mastery ASC, u.name ASC;
            """,
            (tenant_id, SCHOOL_PACK_ID, threshold),
        )
        needs_support = [
            {
                "learner_id": str(r[0]),
                "learner_name": r[1],
                "node_id": r[2],
                "topic_name": r[3],
                "mastery": float(r[4]),
            }
            for r in cur.fetchall()
        ]

    return {
        "pack_id": SCHOOL_PACK_ID,
        "threshold": threshold,
        "no_leaderboards": True,
        "topic_averages": topic_averages,
        "learners_needing_support": needs_support,
    }
