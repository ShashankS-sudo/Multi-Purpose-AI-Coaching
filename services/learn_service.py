"""Pack 1 Interactive Learning Hub Service (W3Schools-style Lesson Cards + Check Questions + Multilingual AI Tutor)."""
from __future__ import annotations

from typing import Any

from services.ai_gateway import DEFAULT_TENANT_ID, run_ai_text
from services.cache_service import cache_get_json, cache_set_json
from services.db import get_db_connection

LANG_NAMES = {
    "en": "English",
    "hi": "Hindi (Devanagari / simple everyday technical terms)",
    "kn": "Kannada (simple everyday technical terms)",
}


def list_placement_lessons(node_id: str | None = None) -> dict[str, Any]:
    """Return Pack 1 lesson cards with taxonomy translations, runnable snippets, and server-gated check questions."""
    cache_key = f"curriculum:placement_lessons:{node_id or 'all'}"
    cached = cache_get_json(cache_key)
    if isinstance(cached, dict):
        return cached
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT tn.id, tn.parent_id, tn.name, tn.translations
            FROM taxonomy_nodes tn
            WHERE tn.pack_id = 'placement_engineering' AND tn.parent_id IS NOT NULL
            ORDER BY tn.parent_id, tn.id;
            """
        )
        nodes = [
            {"id": r[0], "parent_id": r[1], "name": r[2], "translations": r[3] or {}}
            for r in cur.fetchall()
        ]

        if node_id:
            cur.execute(
                """
                SELECT l.id, l.node_id, l.level, l.title, l.content, l.try_it_code, l.check_questions,
                       tn.name, tn.translations
                FROM lessons l
                JOIN taxonomy_nodes tn ON tn.id = l.node_id
                WHERE l.node_id = %s AND tn.pack_id = 'placement_engineering'
                ORDER BY l.created_at ASC, l.id ASC;
                """,
                (node_id,),
            )
        else:
            cur.execute(
                """
                SELECT l.id, l.node_id, l.level, l.title, l.content, l.try_it_code, l.check_questions,
                       tn.name, tn.translations
                FROM lessons l
                JOIN taxonomy_nodes tn ON tn.id = l.node_id
                WHERE tn.pack_id = 'placement_engineering'
                ORDER BY tn.parent_id, l.node_id, l.created_at ASC, l.id ASC;
                """
            )
        rows = cur.fetchall()

    lessons_out = []
    for r in rows:
        sanitized_checks = [
            {
                "index": idx,
                "stem": ck.get("stem", ""),
                "options": ck.get("options", {}),
            }
            for idx, ck in enumerate(r[6] or [])
        ]
        lessons_out.append(
            {
                "id": str(r[0]),
                "node_id": r[1],
                "level": r[2],
                "title": r[3] or "Untitled Lesson",
                "content": r[4],
                "try_it_code": r[5] or {},
                "check_questions": sanitized_checks,
                "node_name": r[7],
                "node_translations": r[8] or {},
            }
        )

    result = {"nodes": nodes, "lessons": lessons_out}
    cache_set_json(cache_key, result, ttl_s=600)
    return result


def check_lesson_question(
    *,
    lesson_id: str,
    question_index: int,
    chosen_option: str,
) -> dict[str, Any]:
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT check_questions FROM lessons WHERE id = %s::uuid;", (lesson_id,))
        row = cur.fetchone()
    if not row:
        raise ValueError("Lesson not found.")
    checks = row[0] or []
    if question_index < 0 or question_index >= len(checks):
        raise ValueError("Check question index out of range.")
    item = checks[question_index]
    corr = str(item.get("correct_option", "")).upper()
    chosen = chosen_option.strip().upper()
    return {
        "lesson_id": lesson_id,
        "question_index": question_index,
        "chosen_option": chosen,
        "correct_option": corr,
        "is_correct": chosen == corr,
        "explanation": item.get("explanation", ""),
    }


def ask_lesson_ai_tutor(
    *,
    lesson_id: str,
    question: str,
    language: str = "en",
    user_id: str | None = None,
    tenant_id: str = DEFAULT_TENANT_ID,
) -> dict[str, Any]:
    if not (question or "").strip():
        raise ValueError("Please enter a question about this lesson.")
    lang_label = LANG_NAMES.get(language, "English")

    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT node_id, title, content FROM lessons WHERE id = %s::uuid;", (lesson_id,))
        row = cur.fetchone()
    if not row:
        raise ValueError("Lesson not found.")
    node_id, title, content = row

    def _fallback(_reason: str) -> str:
        bullets = [ln.lstrip("- ").strip() for ln in content.splitlines() if ln.strip().startswith("- ")][:3]
        joined = " | ".join(bullets) if bullets else content[:240]
        return f"[{title}] Key takeaways to review: {joined}"

    skill = (
        f"You are an interactive concept tutor explaining '{title}' ({node_id}) clearly for an engineering student. "
        f"Reply in {lang_label}, keep technical terms/syntax intact, be concise (under 140 words), "
        "and ground your answer in the provided lesson card."
    )
    res = run_ai_text(
        feature="lesson_concept_tutor",
        skill_prompt=skill,
        history=[],
        user_message=question.strip()[:1200],
        fallback_fn=_fallback,
        context_blocks={"PROBLEM OR QUESTION CONTEXT": f"Lesson: {title}\n\n{content[:3000]}"},
        tenant_id=tenant_id,
        user_id=user_id,
        block_code=False,
    )
    return {
        "lesson_id": lesson_id,
        "language": language,
        "answer": res["reply"],
        "source": res["source"],
        "model": res["model"],
        "blocked": res.get("blocked", False),
    }
