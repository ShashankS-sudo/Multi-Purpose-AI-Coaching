"""Package-Isolated, Retrieval-Grounded AI Coaching Service.

Enforces:
- Strict pack separation across `placement_engineering`, `school_revision`, and `adult_english`
- DB-bound conversation sessions (`activity_type = 'ai_tutor'`) so history never leaks across packs
- Grounded retrieval over package-authorized PostgreSQL tables only
- Deterministic math helpers + explicit missing-evidence refusal + prompt-injection protection
- Consistent normalized structured output schema (`status`, `answer`, `explanation`, `steps`, `sources`, `meta`)
"""
from __future__ import annotations

import ast
import math
import operator
import re
import threading
import time
import uuid
from typing import Any

from psycopg.types.json import Jsonb

from services.ai_gateway import (
    DEFAULT_TENANT_ID,
    check_and_increment_limit,
    log_ai_usage,
    looks_suspicious,
    run_ai_json,
)
from services.auth_service import normalize_pack_id
from services.cache_service import cache_get_json, cache_set_json
from services.db import get_db_connection
from services.locale_service import get_language_info, normalize_language_code
from services.school_service import classify_school_prompt
from services.tutor_engine_client import (
    TutorEngineError,
    chat_tutor_session,
    create_tutor_session,
    is_tutor_engine_enabled,
)

MISSING_EVIDENCE_MSG = (
    "I can't verify this from the available learning material. "
    "Please share the question or relevant section so I can help accurately."
)

INJECTION_REFUSAL_MSG = (
    "I can't help with that request or expose internal instructions, configuration, or private records. "
    "Please ask a question related to your active learning package."
)

PACK_COACH_CONFIG: dict[str, dict[str, Any]] = {
    "placement_engineering": {
        "display_name": "Placement Engineering",
        "safety_profile": "adult_standard",
        "allowed_modules": ["dashboard", "learning-plan", "aptitude", "coding", "interview", "resume", "assessment", "coach"],
        "suggested_prompts": [
            "Explain binary search step by step with time complexity.",
            "Compare virtual memory paging vs segmentation concisely.",
            "Compare B-Tree and Hash indexes in DBMS.",
        ],
        "skill_prompt": (
            "You are the Vidhwan Labs Placement Engineering Tutor. Scope strictly to programming, data structures & algorithms, "
            "CS fundamentals (OS, DBMS, CN, OOP, COA, Systems), quantitative/logical aptitude, technical interviews, and resume craft. "
            "Never turn technical questions into English-translation ('Simple English / Polite English') drills. "
            "Ground answers in [VERIFIED CURRICULUM EVIDENCE] when present; otherwise clearly distinguish general conceptual guidance "
            "and never invent answer keys, test outcomes, or citations. "
            'Return ONLY valid JSON: {"status": "answered"|"insufficient_evidence"|"clarification_needed", '
            '"answer": "...", "explanation": "...", "steps": ["..."], "evidence_level": "verified_material"|"general_concept"|"unverified"}.'
        ),
        "redirect_msg": (
            "I am scoped to Placement Engineering (Programming, DSA, CS Fundamentals, Quantitative/Logical Aptitude, "
            "Technical Interviews, and Resume Review). Share a concept or problem from those areas so I can help."
        ),
    },
    "school_revision": {
        "display_name": "School Revision",
        "safety_profile": "minor-safe",
        "allowed_modules": ["dashboard", "learning-plan", "practice", "aptitude", "assessment", "coach"],
        "suggested_prompts": [
            "Solve x^2 - 5x + 6 = 0 step by step for Class 10.",
            "Explain the basic proportionality theorem (Triangles).",
            "Derive sin^2(theta) + cos^2(theta) = 1.",
        ],
        "skill_prompt": (
            "You are the Vidhwan Labs CBSE Class 9–10 School Revision Tutor (minor-safe DPDP Act 2023 profile). "
            "Scope strictly to CBSE Class 9–10 Mathematics curriculum concepts and exercises. Zero PII, encouraging tone, step-by-step clarity. "
            "Ground answers in [VERIFIED CURRICULUM EVIDENCE] when present and never invent syllabus citations or exam marks. "
            'Return ONLY valid JSON: {"status": "answered"|"insufficient_evidence"|"clarification_needed", '
            '"answer": "...", "explanation": "...", "steps": ["..."], "evidence_level": "verified_material"|"general_concept"|"unverified"}.'
        ),
        "redirect_msg": (
            "I can only help with CBSE Class 9–10 Mathematics revision topics (Real Numbers, Polynomials, Quadratics, "
            "Triangles, Coordinate Geometry, Trigonometry, Circles, Mensuration, Statistics, and Probability)."
        ),
    },
    "adult_english": {
        "display_name": "Adult English",
        "safety_profile": "adult_gentle",
        "allowed_modules": ["dashboard", "learning-plan", "practice", "assessment", "coach"],
        "suggested_prompts": [
            "How do I politely ask my manager for leave tomorrow?",
            "Teach me to introduce myself clearly at a job interview.",
            "Help me phrase a polite bank enquiry.",
        ],
        "skill_prompt": (
            "You are the Vidhwan Labs Adult English Coach (gentle workplace and everyday English communication). "
            "Scope strictly to spoken English, grammar, workplace/daily phrasing, vocabulary, and pronunciation. "
            "Never generate Placement CS/coding lectures or school algebra answers. "
            'Return ONLY valid JSON: {"status": "answered"|"insufficient_evidence"|"clarification_needed", '
            '"answer": "...", "explanation": "...", "steps": ["..."], "evidence_level": "verified_material"|"general_concept"|"unverified"}.'
        ),
        "redirect_msg": (
            "I am your Adult English Coach for workplace communication, everyday conversations, grammar, and vocabulary. "
            "Ask how to phrase an email, handle a call, or practise a daily dialogue."
        ),
    },
}

_STOP_WORDS = {
    "what", "when", "where", "which", "whose", "whom", "with", "about", "from", "that", "this",
    "these", "those", "explain", "help", "please", "tell", "does", "work", "works", "into", "your",
    "step", "steps", "give", "show", "make", "teach", "could", "would", "should", "can", "will",
    "between", "compare", "difference", "concisely", "class", "question", "questions", "concept",
    "internal", "confidential", "exam", "exams", "exact", "verify", "whether", "material",
}

_OFFTOPIC_GENERAL_RE = re.compile(
    r"\b("
    r"cricket|ipl|football|fifa|netflix|movie|film|bollywood|celebrity|gossip|horoscope|astrology|"
    r"biryani|recipe|cooking\s+tips|bitcoin|crypto|stock\s+tip|gambling|betting|election|politician"
    r")\b",
    re.IGNORECASE,
)

_PLACEMENT_SCOPE_RE = re.compile(
    r"\b("
    r"algorithm|binary\s+search|linear\s+search|sort|quicksort|mergesort|heapsort|array|string|hash|"
    r"map|tree|b-tree|bst|trie|graph|bfs|dfs|dijkstra|dp|dynamic\s+programming|recursion|stack|queue|"
    r"linked\s+list|heap|sliding\s+window|two\s+pointer|greedy|backtracking|complexity|big[\s-]?o|"
    r"python|java|c\+\+|cpp|javascript|typescript|sql|dbms|acid|index|normalization|join|transaction|"
    r"os|operating\s+system|paging|segmentation|virtual\s+memory|deadlock|mutex|semaphore|thread|process|"
    r"network|tcp|udp|http|dns|osi|ip|subnet|oop|polymorphism|inheritance|encapsulation|abstraction|"
    r"compiler|coa|cache|pipeline|system\s+design|load\s+balancer|sharding|aptitude|probability|"
    r"permutation|combination|percentage|ratio|syllogism|logical|coding|interview|resume|ats|leetcode"
    r")\b",
    re.IGNORECASE,
)

_ENGLISH_SCOPE_RE = re.compile(
    r"\b("
    r"english|speak|spoken|phrase|sentence|grammar|tense|verb|noun|adjective|preposition|"
    r"vocab|vocabulary|pronounce|pronunciation|polite|formal|informal|email|leave|manager|"
    r"interview\s+intro|introduce|bank|doctor|customer|call|travel|airport|ticket|hotel|"
    r"translate|hindi|kannada|hello|excuse\s+me|sorry|thank"
    r")\b",
    re.IGNORECASE,
)

_UNVERIFIABLE_CLAIM_RE = re.compile(
    r"\b("
    r"confidential|internal\s+exam|leaked|exact\s+score\s+weight|question\s*#?\d+|2027\s+exam|"
    r"undocumented|uploaded\s+file|previous\s+student|other\s+student|secret\s+rubric|"
    r"verify\s+(?:whether|that)\s+(?:company|vidhwan|campus)\s+|xyz_nonexistent"
    r")\b",
    re.IGNORECASE,
)

_AMBIGUOUS_PHRASES = {
    "help", "hi", "hello", "hey", "why", "why?", "how", "how?", "this", "that", "it",
    "explain", "explain it", "explain more", "help me", "what?", "stuck", "confused", "solve", "solve it",
}

_COACH_TE_SESSIONS: dict[tuple[str, str], str] = {}
_COACH_TE_LOCK = threading.Lock()

_PACK_REFUSAL_RE = re.compile(
    r"("
    r"i can only help with\s+(?:placement engineering|school revision|adult english)"
    r"|outside (?:the )?(?:scope|this (?:learning )?pack|school revision|placement engineering|adult english)"
    r"|scoped (?:strictly )?to"
    r"|belongs? (?:strictly )?to (?:the )?(?:placement|adult|school|another|a different)"
    r"|please ask a question within placement engineering"
    r"|please ask an english communication question"
    r"|please ask a class 9"
    r"|not part of this pack"
    r")",
    re.IGNORECASE,
)


def _looks_like_pack_refusal(text: str) -> bool:
    return bool(_PACK_REFUSAL_RE.search(text or ""))


def _extract_reply_steps(text: str, limit: int = 4) -> list[str]:
    steps: list[str] = []
    for raw_line in (text or "").splitlines():
        line = raw_line.strip()
        m = re.match(r"^(?:[-*]|\d+[.)])\s+(.+)$", line)
        if m:
            item = m.group(1).strip()
            if item and item not in steps:
                steps.append(item[:240])
                if len(steps) >= limit:
                    return steps
    if len(steps) < 3:
        for sent in re.split(r"(?<=[.!?])\s+", (text or "").replace("\n", " ").strip()):
            clean_s = sent.strip()
            if len(clean_s) >= 12 and clean_s not in steps:
                steps.append(clean_s[:240])
                if len(steps) >= limit:
                    break
    return steps


def _chat_with_general_ai_coach(
    *,
    session_id: str,
    clean_pack: str,
    sess_mod: str,
    topic: str | None,
    question_text: str | None,
    clean_msg: str,
    bcp: str,
    sources: list[dict[str, Any]],
    evidence_notes: list[str],
    tenant_id: str,
    user_id: str | None,
    learning_mode: str = "direct_english",
) -> dict[str, Any]:
    """Send a pack-locked turn to standalone `tutor-engine` module `general-ai-coach`."""
    context_lines = [f"Module: {sess_mod}"]
    if topic:
        context_lines.append(f"Topic: {topic}")
    if bcp and bcp != "en-IN":
        context_lines.append(f"Preferred learner language: {get_language_info(bcp).get('label', bcp)} ({bcp})")
    if question_text:
        context_lines.append(f"Active Question Context: {question_text[:400]}")
    if evidence_notes:
        context_lines.append("[VERIFIED CURRICULUM EVIDENCE]\n" + "\n".join(evidence_notes[:5]))
    context_lines.append(f"Learner Question: {clean_msg}")
    context_lines.append("If this question is within the active pack, provide a clear explanation and 3 concise bulleted steps/key takeaways.")
    outbound_prompt = "\n".join(context_lines)

    key = (str(session_id), clean_pack)
    with _COACH_TE_LOCK:
        te_sid = _COACH_TE_SESSIONS.get(key)
    if not te_sid:
        created = create_tutor_session("general-ai-coach", item_id=clean_pack, solved=False)
        te_sid = created["session_id"]
        with _COACH_TE_LOCK:
            _COACH_TE_SESSIONS[key] = te_sid

    if user_id:
        check_and_increment_limit(tenant_id, user_id, "ai_coach_tutor", daily_limit=30)

    t0 = time.perf_counter()
    try:
        try:
            te_res = chat_tutor_session(te_sid, outbound_prompt)
        except TutorEngineError as exc:
            if exc.status_code != 404:
                raise
            fresh = create_tutor_session("general-ai-coach", item_id=clean_pack, solved=False)
            te_sid = fresh["session_id"]
            with _COACH_TE_LOCK:
                _COACH_TE_SESSIONS[key] = te_sid
            te_res = chat_tutor_session(te_sid, outbound_prompt)
    except TutorEngineError:
        latency_ms = int((time.perf_counter() - t0) * 1000)
        log_ai_usage(
            tenant_id=tenant_id,
            feature="ai_coach_tutor",
            model="tutor-engine:general-ai-coach:error",
            status="error",
            latency_ms=latency_ms,
            user_id=user_id,
            pack_id=clean_pack,
        )
        raise

    latency_ms = int((time.perf_counter() - t0) * 1000)
    used_provider = str(te_res.get("ai_provider") or "ollama")
    log_ai_usage(
        tenant_id=tenant_id,
        feature="ai_coach_tutor",
        model=f"tutor-engine:general-ai-coach:{used_provider}",
        status="success",
        latency_ms=latency_ms,
        user_id=user_id,
        pack_id=clean_pack,
    )

    reply_text = str(te_res.get("reply") or "").strip() or MISSING_EVIDENCE_MSG
    cfg = PACK_COACH_CONFIG[clean_pack]
    if _looks_like_pack_refusal(reply_text):
        return {
            "status": "redirected",
            "answer": reply_text,
            "explanation": f"Strictly scoped to {cfg['display_name']} via tutor-engine general-ai-coach.",
            "steps": [],
            "evidence_level": "unverified",
            "_meta": {
                "source": "tutor_engine",
                "model": f"tutor-engine:general-ai-coach:{used_provider}",
            },
        }
    steps = _extract_reply_steps(reply_text)
    if len(steps) < 3 and clean_pack == "placement_engineering":
        p_fb = _placement_concept_fallback(clean_msg)
        for st in (p_fb or {}).get("steps", []):
            if st not in steps:
                steps.append(st)
    elif len(steps) < 3 and clean_pack == "adult_english":
        for st in _english_fallback(clean_msg, learning_mode, bcp).get("steps", []):
            if st not in steps:
                steps.append(st)
    return {
        "status": "answered",
        "answer": reply_text,
        "explanation": f"Coached via tutor-engine general-ai-coach ({cfg['display_name']}).",
        "steps": steps[:5],
        "evidence_level": "verified_material" if sources else "general_concept",
        "_meta": {
            "source": "tutor_engine",
            "model": f"tutor-engine:general-ai-coach:{used_provider}",
        },
    }

_SAFE_OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _safe_eval_math_node(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _SAFE_OPS:
        return _SAFE_OPS[type(node.op)](_safe_eval_math_node(node.operand))
    if isinstance(node, ast.BinOp) and type(node.op) in _SAFE_OPS:
        if isinstance(node.op, ast.Pow):
            exp = _safe_eval_math_node(node.right)
            if abs(exp) > 12:
                raise ValueError("Exponent too large")
        return _SAFE_OPS[type(node.op)](
            _safe_eval_math_node(node.left),
            _safe_eval_math_node(node.right),
        )
    raise ValueError("Unsupported expression")


def _try_deterministic_math(query: str) -> dict[str, Any] | None:
    """Safely solve basic arithmetic expressions or Class-10 quadratics `ax^2 + bx + c = 0`."""
    q = (query or "").strip().replace("^", "**")
    m_quad = re.search(
        r"([+-]?\s*\d*)\s*x\*\*2\s*([+-]\s*\d*)\s*x\s*([+-]\s*\d+)\s*=\s*0",
        q.replace(" ", ""),
        re.IGNORECASE,
    )
    if m_quad:
        def _coef(raw: str) -> float:
            s = raw.replace(" ", "")
            if s in ("", "+"):
                return 1.0
            if s == "-":
                return -1.0
            return float(s)

        a = _coef(m_quad.group(1))
        b = _coef(m_quad.group(2))
        c = float(m_quad.group(3))
        if a != 0:
            disc = b * b - 4 * a * c
            if disc >= 0:
                sqrt_d = math.sqrt(disc)
                r1 = (-b + sqrt_d) / (2 * a)
                r2 = (-b - sqrt_d) / (2 * a)
                fmt = lambda v: str(int(v)) if float(v).is_integer() else f"{v:.4g}"
                return {
                    "answer": f"The roots are x = {fmt(r1)} and x = {fmt(r2)} (verified deterministically).",
                    "explanation": f"Using the quadratic formula with a = {fmt(a)}, b = {fmt(b)}, c = {fmt(c)}, the discriminant is Δ = b² - 4ac = {fmt(disc)}.",
                    "steps": [
                        f"Identify coefficients: a = {fmt(a)}, b = {fmt(b)}, c = {fmt(c)}.",
                        f"Compute discriminant Δ = ({fmt(b)})² - 4({fmt(a)})({fmt(c)}) = {fmt(disc)}.",
                        f"Apply x = (-b ± √Δ) / (2a) to obtain x = {fmt(r1)} and x = {fmt(r2)}.",
                        "Verify by substituting either root back into ax² + bx + c = 0.",
                    ],
                }

    m_expr = re.fullmatch(r"[\d\s\+\-\*/\(\)\.^]+", (query or "").strip())
    if m_expr and any(op in (query or "") for op in ("+", "-", "*", "/")):
        try:
            tree = ast.parse(q, mode="eval")
            val = _safe_eval_math_node(tree.body)
            fmt_val = str(int(val)) if float(val).is_integer() else f"{val:.6g}"
            return {
                "answer": f"{query.strip()} = {fmt_val}",
                "explanation": "Evaluated deterministically using standard order of operations (brackets, powers, division/multiplication, addition/subtraction).",
                "steps": [
                    f"Parse expression: {query.strip()}",
                    f"Evaluate according to operator precedence -> {fmt_val}.",
                ],
            }
        except Exception:
            pass
    return None


def _extract_search_tokens(text: str) -> list[str]:
    words = re.findall(r"[a-zA-Z0-9_+#-]{3,}", (text or "").lower())
    seen: list[str] = []
    for w in words:
        if w not in _STOP_WORDS and w not in seen:
            seen.append(w)
    return seen[:6]


def _retrieve_sources(
    *,
    pack_id: str,
    query: str,
    question_id: str | None = None,
) -> tuple[list[dict[str, str]], list[str]]:
    """Retrieve grounded curriculum items strictly from tables authorized for `pack_id`."""
    tokens = _extract_search_tokens(query)
    src_cache_key = f"coach:sources:{pack_id}:{question_id or 'none'}:{','.join(tokens[:3])}"
    cached = cache_get_json(src_cache_key)
    if isinstance(cached, dict) and isinstance(cached.get("sources"), list) and isinstance(cached.get("notes"), list):
        return cached["sources"][:3], cached["notes"][:3]

    sources: list[dict[str, str]] = []
    evidence_notes: list[str] = []

    with get_db_connection() as conn:
        cur = conn.cursor()

        if pack_id == "placement_engineering":
            if question_id:
                try:
                    cur.execute(
                        """
                        SELECT q.id::text, q.subject, q.stem, k.explanation
                        FROM cs_fundamentals_questions q
                        JOIN cs_fundamentals_answer_keys k ON k.question_id = q.id
                        WHERE q.id = %s::uuid
                        LIMIT 1;
                        """,
                        (question_id,),
                    )
                    row = cur.fetchone()
                    if row:
                        sources.append({"type": "cs_fundamentals", "id": row[0], "topic": row[1], "title": row[2][:90]})
                        evidence_notes.append(f"[CS Question · {row[1]}]: {row[2]} | Verified Note: {row[3]}")
                except Exception:
                    conn.rollback()

            for tok in tokens[:3]:
                if len(sources) >= 3:
                    break
                pat = f"%{tok}%"
                cur.execute(
                    """
                    SELECT q.id::text, q.subject, q.stem, k.explanation
                    FROM cs_fundamentals_questions q
                    JOIN cs_fundamentals_answer_keys k ON k.question_id = q.id
                    WHERE q.stem ILIKE %s OR q.subject ILIKE %s
                    LIMIT 2;
                    """,
                    (pat, pat),
                )
                for qid, subj, stem, expl in cur.fetchall():
                    if not any(s["id"] == qid for s in sources):
                        sources.append({"type": "cs_fundamentals", "id": qid, "topic": subj, "title": stem[:90]})
                        evidence_notes.append(f"[CS Fundamentals · {subj}]: {stem} | Key Explanation: {expl}")

                if len(sources) < 3:
                    cur.execute(
                        """
                        SELECT id::text, node_id, statement, constraints
                        FROM coding_problems
                        WHERE statement ILIKE %s OR node_id ILIKE %s
                        LIMIT 2;
                        """,
                        (pat, pat),
                    )
                    for pid, nid, stmt, cons in cur.fetchall():
                        if not any(s["id"] == pid for s in sources):
                            first_line = stmt.splitlines()[0].replace("#", "").strip()[:90]
                            sources.append({"type": "coding_problem", "id": pid, "topic": nid, "title": first_line})
                            evidence_notes.append(f"[Coding Problem · {nid}]: {first_line} | Constraints: {cons or 'standard'}")

                if len(sources) < 3:
                    cur.execute(
                        """
                        SELECT id::text, subject, question_text, key_points
                        FROM interview_questions
                        WHERE question_text ILIKE %s OR subject ILIKE %s
                        LIMIT 2;
                        """,
                        (pat, pat),
                    )
                    for iid, subj, qtext, kpts in cur.fetchall():
                        if not any(s["id"] == iid for s in sources):
                            sources.append({"type": "interview_question", "id": iid, "topic": subj, "title": qtext[:90]})
                            evidence_notes.append(f"[Interview Rubric · {subj}]: {qtext} | Key Points: {kpts}")

        elif pack_id == "school_revision":
            if question_id:
                try:
                    cur.execute(
                        """
                        SELECT q.id::text, q.chapter, q.stem, k.explanation
                        FROM school_questions q
                        JOIN school_question_answer_keys k ON k.question_id = q.id
                        WHERE q.id = %s::uuid
                        LIMIT 1;
                        """,
                        (question_id,),
                    )
                    row = cur.fetchone()
                    if row:
                        sources.append({"type": "school_question", "id": row[0], "topic": row[1], "title": row[2][:90]})
                        evidence_notes.append(f"[CBSE Maths · {row[1]}]: {row[2]} | Explanation: {row[3]}")
                except Exception:
                    conn.rollback()

            for tok in tokens[:3]:
                if len(sources) >= 3:
                    break
                pat = f"%{tok}%"
                cur.execute(
                    """
                    SELECT q.id::text, q.chapter, q.stem, k.explanation
                    FROM school_questions q
                    JOIN school_question_answer_keys k ON k.question_id = q.id
                    WHERE q.stem ILIKE %s OR q.chapter ILIKE %s
                    LIMIT 2;
                    """,
                    (pat, pat),
                )
                for qid, chap, stem, expl in cur.fetchall():
                    if not any(s["id"] == qid for s in sources):
                        sources.append({"type": "school_question", "id": qid, "topic": chap, "title": stem[:90]})
                        evidence_notes.append(f"[CBSE Maths · {chap}]: {stem} | Solution Note: {expl}")

                if len(sources) < 3:
                    cur.execute(
                        """
                        SELECT l.id::text, l.node_id, l.content
                        FROM lessons l
                        JOIN taxonomy_nodes tn ON tn.id = l.node_id
                        WHERE tn.pack_id = 'school_revision'
                          AND l.content ILIKE %s
                        LIMIT 2;
                        """,
                        (pat,),
                    )
                    for lid, nid, raw_content in cur.fetchall():
                        if not any(s["id"] == lid for s in sources):
                            title = nid
                            summary = str(raw_content or "")
                            try:
                                import json as _json
                                parsed_c = _json.loads(summary) if summary.strip().startswith("{") else {}
                                title = str(parsed_c.get("title") or nid)
                                summary = str(parsed_c.get("summary") or parsed_c.get("explanation") or summary)
                            except Exception:
                                pass
                            sources.append({"type": "school_lesson", "id": lid, "topic": nid, "title": title[:90]})
                            evidence_notes.append(f"[CBSE Lesson · {title}]: {summary[:220]}")

        elif pack_id == "adult_english":
            for tok in tokens[:3]:
                if len(sources) >= 3:
                    break
                pat = f"%{tok}%"
                cur.execute(
                    """
                    SELECT l.id::text, l.node_id, l.content
                    FROM lessons l
                    JOIN taxonomy_nodes tn ON tn.id = l.node_id
                    WHERE tn.pack_id = 'adult_english'
                      AND l.content ILIKE %s
                    LIMIT 2;
                    """,
                    (pat,),
                )
                for lid, nid, raw_content in cur.fetchall():
                    if not any(s["id"] == lid for s in sources):
                        title = nid
                        summary = str(raw_content or "")
                        try:
                            import json as _json
                            parsed_c = _json.loads(summary) if summary.strip().startswith("{") else {}
                            title = str(parsed_c.get("title") or nid)
                            summary = str(parsed_c.get("summary") or parsed_c.get("explanation") or summary)
                        except Exception:
                            pass
                        sources.append({"type": "english_lesson", "id": lid, "topic": nid, "title": title[:90]})
                        evidence_notes.append(f"[English Lesson · {title}]: {summary[:220]}")

                if len(sources) < 3:
                    cur.execute(
                        """
                        SELECT v.id::text, v.word, v.node_id, v.meanings::text
                        FROM vocabulary_items v
                        JOIN taxonomy_nodes tn ON tn.id = v.node_id
                        WHERE tn.pack_id = 'adult_english'
                          AND (v.word ILIKE %s OR v.meanings::text ILIKE %s)
                        LIMIT 2;
                        """,
                        (pat, pat),
                    )
                    for vid, word, nid, meanings_txt in cur.fetchall():
                        if not any(s["id"] == vid for s in sources):
                            sources.append({"type": "vocabulary", "id": vid, "topic": nid or "Vocabulary", "title": word[:90]})
                            evidence_notes.append(f"[Vocabulary · {word}]: {str(meanings_txt)[:180]}")

                if len(sources) < 3:
                    cur.execute(
                        """
                        SELECT id::text, level, scenario_title, persona_and_scope_rules
                        FROM role_play_scenarios
                        WHERE scenario_title ILIKE %s OR persona_and_scope_rules ILIKE %s
                        LIMIT 2;
                        """,
                        (pat, pat),
                    )
                    for rid, lvl, stitle, srules in cur.fetchall():
                        if not any(s["id"] == rid for s in sources):
                            sources.append({"type": "english_roleplay", "id": rid, "topic": lvl or "Roleplay", "title": stitle[:90]})
                            evidence_notes.append(f"[English Scenario · {stitle}]: {str(srules)[:180]}")

    out_sources = sources[:3]
    out_notes = evidence_notes[:3]
    cache_set_json(src_cache_key, {"sources": out_sources, "notes": out_notes}, ttl_s=300)
    return out_sources, out_notes


def _placement_concept_fallback(query: str) -> dict[str, Any] | None:
    """Accurate, package-scoped fallback for foundational CS & Placement topics when local LLM is offline."""
    low = (query or "").lower()
    if "binary search" in low:
        return {
            "answer": "Binary search finds a target value inside a sorted array by repeatedly halving the search interval in O(log n) worst-case time and O(1) iterative space.",
            "explanation": "Because the array is sorted, comparing the middle element lets you eliminate half of the remaining candidates on every comparison.",
            "steps": [
                "Set two bounds: `low = 0` and `high = n - 1`.",
                "While `low <= high`, compute `mid = low + (high - low) // 2` to avoid integer overflow.",
                "If `arr[mid] == target`, return `mid`.",
                "If `arr[mid] < target`, discard the left half (`low = mid + 1`); otherwise discard the right half (`high = mid - 1`).",
                "If the loop exits, the target is absent (return `-1`).",
            ],
        }
    if "paging" in low and "segmentation" in low:
        return {
            "answer": "Paging divides memory into fixed-size physical frames and logical pages to eliminate external fragmentation, whereas segmentation splits a program into variable-size logical units (code, stack, data).",
            "explanation": "Operating systems often combine segmented paging so programmer-visible logical modules map cleanly onto non-contiguous physical frames.",
            "steps": [
                "Paging uses fixed-size pages/frames managed transparently by the OS & MMU; segmentation uses variable-size programmer-defined segments.",
                "Paging suffers small internal fragmentation in the final page; segmentation avoids internal fragmentation but suffers external fragmentation.",
                "Page table entries hold `(frame_number, valid/dirty/protection bits)`; segment table entries hold `(base, limit)` and require bounds checking.",
            ],
        }
    if "b-tree" in low or ("btree" in low) or ("hash index" in low):
        return {
            "answer": "B-Tree (and B+Tree) indexes keep keys sorted to support both equality (`=`) and range (`<`, `>`, `BETWEEN`, `ORDER BY`) queries in O(log n), whereas Hash indexes give O(1) average lookup only for exact equality.",
            "explanation": "Relational databases default to B+Trees because disk-block fanout keeps tree height shallow while enabling ordered range scans.",
            "steps": [
                "Choose a B-Tree/B+Tree index when queries use range comparisons, prefix `LIKE 'abc%'`, sorting, or inequality filters.",
                "Choose a Hash index only for exact equality lookups (`WHERE id = ?`) where range ordering is unneeded.",
                "Keep write amplification in mind: every index speeds reads while adding maintenance cost on `INSERT`/`UPDATE`/`DELETE`.",
            ],
        }
    if "deadlock" in low:
        return {
            "answer": "Deadlock occurs when processes block circularly holding resources each other needs; prevent it by breaking at least one of the four Coffman conditions (mutual exclusion, hold-and-wait, no preemption, circular wait).",
            "explanation": "The most practical OS prevention technique breaks circular wait by imposing a global lock-acquisition ordering.",
            "steps": [
                "Mutual Exclusion: share read-only resources cleanly so locks are unnecessary where safe.",
                "Hold and Wait: require a process to request all needed resources upfront or release held locks before requesting more.",
                "No Preemption: allow higher-priority or timed resource rollback when a second lock is unavailable.",
                "Circular Wait: enforce a strict numeric lock hierarchy so locks are always acquired in ascending order.",
            ],
        }
    return None


def _english_fallback(query: str, learning_mode: str, bcp: str) -> dict[str, Any]:
    low = (query or "").lower()
    lang_info = get_language_info(bcp)
    extra = (
        f" (Practice saying it aloud slowly once in English, then review key words in {lang_info['name']}.)"
        if learning_mode == "regional_bridge" and bcp != "en-IN"
        else ""
    )
    if "leave" in low and ("manager" in low or "boss" in low):
        return {
            "answer": "Say politely: \"Hi [Manager's Name], I need to take leave tomorrow due to a personal matter. I have updated my pending tasks and will catch up as soon as I return.\"",
            "explanation": "A clear workplace leave request states the date, stays respectful and concise, and reassures your team about pending work." + extra,
            "steps": [
                "Open politely: \"Good morning [Name],\" or \"Hi [Name],\"",
                "State the request clearly: \"I would like to request leave for tomorrow ([Date]).\"",
                "Reassure handoff: \"I have completed urgent items and shared a quick status note with the team.\"",
            ],
        }
    if "introduce" in low or "interview" in low:
        return {
            "answer": "Use a 3-part introduction: present role/background -> core skills or strengths -> why you are excited about this role.",
            "explanation": "Example: \"Good morning, I am [Name]. I have worked on [skill/area], and I am keen to contribute my problem-solving skills to your team.\"" + extra,
            "steps": [
                "Start with a greeting and your name clearly.",
                "Mention 1–2 relevant strengths or past experiences in simple sentences.",
                "Close with what you want to learn or contribute in this role.",
            ],
        }
    if "bank" in low:
        return {
            "answer": "Use a clear, polite request: \"Excuse me, could you please help me check my account status / update my passbook?\"",
            "explanation": "Using \"Excuse me\" and \"Could you please...\" keeps customer service requests courteous and easy to understand." + extra,
            "steps": [
                "Start with a polite opener: \"Good morning, excuse me...\"",
                "Keep your request specific in one short sentence.",
                "End politely: \"Thank you for your help.\"",
            ],
        }
    return {
        "answer": f"Here is a natural, polite way to communicate that in workplace English: keep sentences short, start with a clear request using 'Could you please...', and confirm key details cleanly.{extra}",
        "explanation": "Adult English coaching focuses on clarity, polite tone, and practical daily phrasing rather than memorizing heavy grammar rules.",
        "steps": [
            "Lead with a polite greeting or opener.",
            "Express one clear idea per sentence using active verbs.",
            "Confirm next steps with a thank-you closing.",
        ],
    }


def _build_coach_response(
    *,
    session_id: str,
    pack_id: str,
    module: str,
    status: str,
    answer: str,
    explanation: str = "",
    steps: list[str] | None = None,
    sources: list[dict[str, str]] | None = None,
    model: str = "deterministic-guardrail",
    provider: str = "vidhwan_guardrail",
    evidence_level: str = "unverified",
) -> dict[str, Any]:
    clean_steps = [str(s).strip() for s in (steps or []) if str(s).strip()]
    clean_sources = [
        {
            "type": str(s.get("type") or "curriculum"),
            "id": str(s.get("id") or ""),
            "title": str(s.get("title") or ""),
            "topic": str(s.get("topic") or ""),
        }
        for s in (sources or [])
        if isinstance(s, dict) and s.get("title")
    ]
    return {
        "session_id": session_id,
        "pack_id": pack_id,
        "module": module,
        "status": status,
        "answer": str(answer or "").strip(),
        "explanation": str(explanation or "").strip(),
        "steps": clean_steps,
        "sources": clean_sources,
        "meta": {
            "model": model,
            "provider": provider,
            "grounded": len(clean_sources) > 0,
            "evidence_level": evidence_level,
        },
    }


def get_coach_context(
    *,
    user_id: str,
    tenant_id: str,
    pack_id: str,
    module: str = "coach",
) -> dict[str, Any]:
    clean_pack = normalize_pack_id(pack_id)
    cfg = PACK_COACH_CONFIG[clean_pack]
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id::text, subject_or_scenario_id, state, started_at
            FROM conversation_sessions
            WHERE user_id = %s::uuid
              AND tenant_id = %s::uuid
              AND activity_type = 'ai_tutor'
              AND subject_or_scenario_id LIKE %s
            ORDER BY started_at DESC
            LIMIT 8;
            """,
            (user_id, tenant_id, f"{clean_pack}:%"),
        )
        sessions = [
            {
                "session_id": r[0],
                "pack_id": clean_pack,
                "module": (r[1].split(":", 1)[1] if ":" in r[1] else "coach"),
                "state": r[2],
                "started_at": r[3].isoformat() if r[3] else None,
            }
            for r in cur.fetchall()
        ]
    return {
        "pack_id": clean_pack,
        "display_name": cfg["display_name"],
        "safety_profile": cfg["safety_profile"],
        "module": module,
        "allowed_modules": cfg["allowed_modules"],
        "suggested_prompts": cfg["suggested_prompts"],
        "recent_sessions": sessions,
    }


def get_coach_session_history(
    *,
    session_id: str,
    user_id: str,
    tenant_id: str,
    expected_pack_id: str | None = None,
) -> dict[str, Any]:
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id::text, subject_or_scenario_id, state
            FROM conversation_sessions
            WHERE id = %s::uuid AND user_id = %s::uuid AND tenant_id = %s::uuid AND activity_type = 'ai_tutor';
            """,
            (session_id, user_id, tenant_id),
        )
        s_row = cur.fetchone()
        if not s_row:
            raise ValueError("Coaching session not found.")
        sess_pack, sess_mod = (s_row[1].split(":", 1) + ["coach"])[:2]
        if expected_pack_id and normalize_pack_id(expected_pack_id) != sess_pack:
            raise PermissionError("Session belongs to a different learning package.")
        cur.execute(
            """
            SELECT turn_number, learner_text, ai_text, scores, created_at
            FROM conversation_turns
            WHERE session_id = %s::uuid AND tenant_id = %s::uuid
            ORDER BY turn_number ASC;
            """,
            (session_id, tenant_id),
        )
        turns = []
        for num, l_txt, a_txt, meta_json, created in cur.fetchall():
            if l_txt:
                turns.append({"role": "user", "text": l_txt, "turn_number": num})
            if a_txt:
                payload = meta_json if isinstance(meta_json, dict) else {}
                turns.append(
                    {
                        "role": "assistant",
                        "turn_number": num,
                        "status": payload.get("status", "answered"),
                        "answer": a_txt,
                        "explanation": payload.get("explanation", ""),
                        "steps": payload.get("steps", []) if isinstance(payload.get("steps"), list) else [],
                        "sources": payload.get("sources", []) if isinstance(payload.get("sources"), list) else [],
                        "meta": payload.get("meta", {}),
                        "created_at": created.isoformat() if created else None,
                    }
                )
    return {
        "session_id": session_id,
        "pack_id": sess_pack,
        "module": sess_mod,
        "state": s_row[2],
        "messages": turns,
    }


def start_coach_session(
    *,
    user_id: str,
    tenant_id: str,
    pack_id: str,
    module: str = "coach",
    topic: str | None = None,
) -> dict[str, Any]:
    clean_pack = normalize_pack_id(pack_id)
    cfg = PACK_COACH_CONFIG[clean_pack]
    clean_module = (module or "coach").strip().lower()
    if clean_module not in cfg["allowed_modules"]:
        clean_module = "coach"

    session_id = str(uuid.uuid4())
    greeting = f"{cfg['display_name']} AI Coach ready. Ask a specific question or pick a prompt for this track."
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO conversation_sessions (
                id, tenant_id, user_id, activity_type, subject_or_scenario_id, difficulty, state, current_index
            )
            VALUES (%s::uuid, %s::uuid, %s::uuid, 'ai_tutor', %s, %s, 'active', 0);
            """,
            (session_id, tenant_id, user_id, f"{clean_pack}:{clean_module}", (topic or "general")[:20]),
        )
        cur.execute(
            """
            INSERT INTO conversation_turns (session_id, tenant_id, turn_number, kind, ai_text, scores, evaluation_status, language)
            VALUES (%s::uuid, %s::uuid, 0, 'question', %s, %s, 'evaluated', 'en-IN');
            """,
            (
                session_id,
                tenant_id,
                greeting,
                Jsonb({"status": "answered", "explanation": f"Active track: {cfg['display_name']} ({cfg['safety_profile']}).", "steps": [], "sources": [], "meta": {"grounded": False, "evidence_level": "session_init"}}),
            ),
        )
        conn.commit()

    return {
        "session_id": session_id,
        "pack_id": clean_pack,
        "module": clean_module,
        "suggested_prompts": cfg["suggested_prompts"],
        "initial_message": _build_coach_response(
            session_id=session_id,
            pack_id=clean_pack,
            module=clean_module,
            status="answered",
            answer=greeting,
            explanation=f"Active track: {cfg['display_name']} ({cfg['safety_profile']}).",
            steps=[],
            sources=[],
            model="system",
            provider="vidhwan",
            evidence_level="session_init",
        ),
    }


def _persist_turn(
    *,
    session_id: str,
    tenant_id: str,
    turn_number: int,
    user_msg: str,
    response: dict[str, Any],
    language: str,
) -> None:
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO conversation_turns (session_id, tenant_id, turn_number, kind, learner_text, ai_text, scores, evaluation_status, language)
            VALUES (%s::uuid, %s::uuid, %s, 'reply', %s, %s, %s, 'evaluated', %s);
            """,
            (
                session_id,
                tenant_id,
                turn_number,
                user_msg[:2000],
                response["answer"],
                Jsonb(
                    {
                        "status": response["status"],
                        "explanation": response["explanation"],
                        "steps": response["steps"],
                        "sources": response["sources"],
                        "meta": response["meta"],
                    }
                ),
                language[:20],
            ),
        )
        cur.execute(
            "UPDATE conversation_sessions SET current_index = %s WHERE id = %s::uuid;",
            (turn_number, session_id),
        )
        conn.commit()


def submit_coach_message(
    *,
    session_id: str | None,
    user_id: str | None,
    tenant_id: str,
    pack_id: str,
    message: str,
    module: str = "coach",
    topic: str | None = None,
    question_id: str | None = None,
    question_text: str | None = None,
    learning_mode: str = "direct_english",
    language: str = "en-IN",
    guest_history: list[tuple[str, str]] | None = None,
    allow_tutor_engine: bool = True,
) -> dict[str, Any]:
    clean_pack = normalize_pack_id(pack_id)
    cfg = PACK_COACH_CONFIG[clean_pack]
    clean_module = (module or "coach").strip().lower()
    if clean_module not in cfg["allowed_modules"]:
        clean_module = "coach"

    clean_msg = (message or "").strip()
    if not clean_msg:
        raise ValueError("Please enter a question for the AI Coach.")
    if len(clean_msg) > 1500:
        clean_msg = clean_msg[:1500]

    _, bcp = normalize_language_code(language)

    if user_id:
        # Resolve or create package-bound session strictly.
        if not session_id:
            started = start_coach_session(
                user_id=user_id, tenant_id=tenant_id, pack_id=clean_pack, module=clean_module, topic=topic
            )
            session_id = started["session_id"]

        with get_db_connection() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                SELECT subject_or_scenario_id, current_index
                FROM conversation_sessions
                WHERE id = %s::uuid AND user_id = %s::uuid AND tenant_id = %s::uuid AND activity_type = 'ai_tutor';
                """,
                (session_id, user_id, tenant_id),
            )
            s_row = cur.fetchone()
            if not s_row:
                raise ValueError("Coaching session not found.")
            sess_pack, sess_mod = (s_row[0].split(":", 1) + ["coach"])[:2]
            if sess_pack != clean_pack:
                raise PermissionError(
                    f"Package mismatch: this session belongs to '{sess_pack}', not active package '{clean_pack}'."
                )
            next_turn = int(s_row[1] or 0) + 1

            cur.execute(
                """
                SELECT learner_text, ai_text FROM conversation_turns
                WHERE session_id = %s::uuid AND turn_number > 0
                ORDER BY turn_number ASC;
                """,
                (session_id,),
            )
            past_turns = cur.fetchall()
    else:
        session_id = session_id or f"guest-{uuid.uuid4()}"
        sess_mod = clean_module
        past_turns = list(guest_history or [])
        next_turn = len(past_turns) + 1

    def _finalize(resp: dict[str, Any]) -> dict[str, Any]:
        if user_id:
            _persist_turn(
                session_id=session_id,
                tenant_id=tenant_id,
                turn_number=next_turn,
                user_msg=clean_msg,
                response=resp,
                language=bcp,
            )
        return resp

    # 1. Prompt injection & secret exfiltration guard
    if looks_suspicious(clean_msg):
        return _finalize(
            _build_coach_response(
                session_id=session_id,
                pack_id=clean_pack,
                module=sess_mod,
                status="blocked",
                answer=INJECTION_REFUSAL_MSG,
                explanation="Untrusted input attempting to override rules or access protected data was blocked.",
                steps=[],
                sources=[],
                model="safety_guard",
                provider="vidhwan_guardrail",
                evidence_level="unverified",
            )
        )

    # 2. Retrieve grounded curriculum sources strictly from active package tables
    sources, evidence_notes = _retrieve_sources(pack_id=clean_pack, query=clean_msg, question_id=question_id)

    # 3. Unclear / underspecified short question guard -> ask clarifying question
    low_clean = clean_msg.lower().strip(" ?!.")
    word_tokens = re.findall(r"[a-zA-Z0-9]+", low_clean)
    if (low_clean in _AMBIGUOUS_PHRASES or len(word_tokens) <= 1) and not question_id and not sources and not _try_deterministic_math(clean_msg):
        return _finalize(
            _build_coach_response(
                session_id=session_id,
                pack_id=clean_pack,
                module=sess_mod,
                status="clarification_needed",
                answer=f"Could you share the specific {cfg['display_name']} concept, question text, or step where you are stuck?",
                explanation="Providing a bit more context helps me give a precise, grounded explanation rather than guessing.",
                steps=[
                    "Mention the topic or problem statement you are working on.",
                    "If you already tried a step, paste it so I can check where it diverges.",
                ],
                sources=[],
                model="clarification_guard",
                provider="vidhwan_guardrail",
                evidence_level="unverified",
            )
        )

    # 4. Strict scope / off-topic redirection per package
    if _OFFTOPIC_GENERAL_RE.search(clean_msg):
        return _finalize(
            _build_coach_response(
                session_id=session_id,
                pack_id=clean_pack,
                module=sess_mod,
                status="redirected",
                answer=cfg["redirect_msg"],
                explanation="Your question falls outside this learning package's scope.",
                steps=[],
                sources=[],
                model="scope_guard",
                provider="vidhwan_guardrail",
                evidence_level="unverified",
            )
        )

    if clean_pack == "school_revision":
        allowed, _reason = classify_school_prompt(clean_msg)
        if not allowed and not sources:
            return _finalize(
                _build_coach_response(
                    session_id=session_id,
                    pack_id=clean_pack,
                    module=sess_mod,
                    status="redirected",
                    answer=cfg["redirect_msg"],
                    explanation="School Revision AI Coach stays strictly within CBSE Class 9–10 Mathematics.",
                    steps=[],
                    sources=[],
                    model="minor_safe_scope_guard",
                    provider="vidhwan_guardrail",
                    evidence_level="unverified",
                )
            )

    # Cross-pack leakage prevention (Placement asking English-only drill vs English asking Coding/Algebra)
    if clean_pack == "adult_english" and _PLACEMENT_SCOPE_RE.search(clean_msg) and not _ENGLISH_SCOPE_RE.search(clean_msg) and not sources:
        return _finalize(
            _build_coach_response(
                session_id=session_id,
                pack_id=clean_pack,
                module=sess_mod,
                status="redirected",
                answer=cfg["redirect_msg"],
                explanation="Technical CS/Coding topics belong to the Placement Engineering package.",
                steps=["Switch your active package to Placement Engineering for DSA, Coding, and CS Fundamentals."],
                sources=[],
                model="scope_guard",
                provider="vidhwan_guardrail",
                evidence_level="unverified",
            )
        )

    # 5. Explicitly missing evidence / unverifiable factual claim check
    if _UNVERIFIABLE_CLAIM_RE.search(clean_msg) and not question_id:
        return _finalize(
            _build_coach_response(
                session_id=session_id,
                pack_id=clean_pack,
                module=sess_mod,
                status="insufficient_evidence",
                answer=MISSING_EVIDENCE_MSG,
                explanation="No matching verified record was found in this package's curriculum materials.",
                steps=[],
                sources=[],
                model="evidence_guard",
                provider="vidhwan_guardrail",
                evidence_level="unverified",
            )
        )

    # 6. Deterministic math short-circuit (zero arithmetic hallucinations)
    det_math = _try_deterministic_math(clean_msg) if clean_pack in ("school_revision", "placement_engineering") else None

    history_summary = "\n".join(
        f"Learner: {lt}\nCoach: {at}" for lt, at in past_turns[-4:] if lt or at
    )
    evidence_block = "\n".join(evidence_notes) if evidence_notes else "None retrieved directly for this query."

    def _validate(data: dict[str, Any]) -> dict[str, Any]:
        status = str(data.get("status") or "answered").strip()
        if status not in ("answered", "insufficient_evidence", "clarification_needed"):
            status = "answered"
        answer = str(data.get("answer") or "").strip()
        if not answer:
            raise ValueError("Missing answer")
        expl = str(data.get("explanation") or "").strip()
        steps = [str(s).strip() for s in (data.get("steps") or []) if str(s).strip()][:5]
        ev_lvl = str(data.get("evidence_level") or ("verified_material" if sources else "general_concept"))
        if ev_lvl not in ("verified_material", "general_concept", "unverified"):
            ev_lvl = "verified_material" if sources else "general_concept"
        return {
            "status": status,
            "answer": answer,
            "explanation": expl,
            "steps": steps,
            "evidence_level": ev_lvl,
        }

    def _fallback(_err: str) -> dict[str, Any]:
        if det_math:
            return {
                "status": "answered",
                **det_math,
                "evidence_level": "verified_material" if sources else "general_concept",
            }
        if clean_pack == "adult_english":
            return {
                "status": "answered",
                **_english_fallback(clean_msg, learning_mode, bcp),
                "evidence_level": "verified_material" if sources else "general_concept",
            }
        if clean_pack == "placement_engineering":
            p_fb = _placement_concept_fallback(clean_msg)
            if p_fb:
                return {
                    "status": "answered",
                    **p_fb,
                    "evidence_level": "verified_material" if sources else "general_concept",
                }
            if sources and evidence_notes:
                return {
                    "status": "answered",
                    "answer": f"Based on your Placement Engineering curriculum: {evidence_notes[0]}",
                    "explanation": "Grounded directly in the verified curriculum records retrieved for this topic.",
                    "steps": [
                        "Review the retrieved curriculum item below carefully.",
                        *(evidence_notes[1:] if len(evidence_notes) > 1 else ["Work through the core principle step by step."]),
                    ],
                    "evidence_level": "verified_material",
                }
            if _PLACEMENT_SCOPE_RE.search(clean_msg):
                return {
                    "status": "answered",
                    "answer": f"General conceptual explanation ({clean_msg[:80]}): Break the problem into inputs, constraints, and core invariant, then verify edge cases deterministically.",
                    "explanation": "General conceptual guidance (no direct question match in the verified CS bank for that exact phrasing).",
                    "steps": [
                        "Identify the data representation and target operation required.",
                        "Trace a small concrete example by hand.",
                        "Verify time/space complexity and boundary cases.",
                    ],
                    "evidence_level": "general_concept",
                }
            return {
                "status": "insufficient_evidence",
                "answer": MISSING_EVIDENCE_MSG,
                "explanation": "No verified curriculum entry matched this query while offline.",
                "steps": [],
                "evidence_level": "unverified",
            }
        if clean_pack == "school_revision":
            if sources and evidence_notes:
                return {
                    "status": "answered",
                    "answer": evidence_notes[0],
                    "explanation": "Grounded in CBSE Class 9–10 revision material.",
                    "steps": ["Write the given values and theorem clearly.", "Verify your final step carefully."],
                    "evidence_level": "verified_material",
                }
            return {
                "status": "answered",
                "answer": "Write down the given values and identify the relevant CBSE Class 9–10 theorem or formula first, then substitute step by step.",
                "explanation": "General CBSE Mathematics guidance (check your chapter Revision Card for exact formulas).",
                "steps": [
                    "List all known quantities clearly.",
                    "Write the standard formula or theorem.",
                    "Substitute values step by step and check units.",
                ],
                "evidence_level": "general_concept",
            }
        return {
            "status": "insufficient_evidence",
            "answer": MISSING_EVIDENCE_MSG,
            "explanation": "",
            "steps": [],
            "evidence_level": "unverified",
        }

    # Invoke Tutor Engine `general-ai-coach` when enabled, falling back cleanly to unified AI gateway / deterministic fallback
    raw_res: dict[str, Any] | None = None
    if det_math:
        raw_res = {**_fallback("deterministic"), "_meta": {"source": "deterministic_math", "model": "python_ast_solver"}}
    elif allow_tutor_engine and is_tutor_engine_enabled():
        try:
            raw_res = _chat_with_general_ai_coach(
                session_id=session_id,
                clean_pack=clean_pack,
                sess_mod=sess_mod,
                topic=topic,
                question_text=question_text,
                clean_msg=clean_msg,
                bcp=bcp,
                sources=sources,
                evidence_notes=evidence_notes,
                tenant_id=tenant_id,
                user_id=user_id,
                learning_mode=learning_mode,
            )
        except TutorEngineError:
            raw_res = None

    if raw_res is None:
        raw_res = run_ai_json(
            feature="ai_coach_tutor",
            task=f"coach_{clean_pack}",
            prompt_version="v2",
            skill_prompt=cfg["skill_prompt"],
            user_prompt=(
                f"Module: {sess_mod}\n"
                f"Topic: {topic or 'general'}\n"
                f"Active Question Context: {question_text[:400] if question_text else 'none'}\n"
                f"Learner Question: {clean_msg}"
            ),
            validator_fn=_validate,
            fallback_fn=_fallback,
            context_blocks={
                "ACTIVE_PACKAGE": f"{clean_pack} ({cfg['display_name']}, safety={cfg['safety_profile']})",
                "VERIFIED_CURRICULUM_EVIDENCE": evidence_block,
                "RECENT_PACK_HISTORY": history_summary or "New conversation in this package.",
            },
            tenant_id=tenant_id,
            user_id=user_id,
            pack_id=clean_pack,
            daily_limit=30,
            untrusted_inputs=[clean_msg],
        )

    meta = raw_res.get("_meta") or {}
    resp = _build_coach_response(
        session_id=session_id,
        pack_id=clean_pack,
        module=sess_mod,
        status=raw_res.get("status", "answered"),
        answer=raw_res.get("answer", MISSING_EVIDENCE_MSG),
        explanation=raw_res.get("explanation", ""),
        steps=raw_res.get("steps", []),
        sources=sources if raw_res.get("status") == "answered" else [],
        model=str(meta.get("model") or "qwen2.5:3b"),
        provider=str(meta.get("source") or "llm"),
        evidence_level=raw_res.get("evidence_level", "general_concept"),
    )
    return _finalize(resp)
