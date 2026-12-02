"""FastAPI Test & Coaching Engine API."""
from __future__ import annotations

from contextlib import asynccontextmanager
import asyncio
import os
import sys
import threading
import time
import traceback
from pathlib import Path
from typing import Any, Literal, Optional

from fastapi import FastAPI, File, Form, Header, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from config.loader import get_settings
from services.ai_gateway import DEFAULT_TENANT_ID, RateLimitExceededError, check_llm_health
from services.cache_service import cache_get_json, cache_set_json, check_redis_health
from services.assessment_service import (
    compute_readiness_snapshot,
    explain_mcq_question,
    finish_practice_session,
    get_or_create_daily_plan,
    start_practice_session,
    submit_practice_answer,
    update_node_mastery,
    update_plan_item_status,
)
from services.auth_service import (
    invalidate_user_auth_cache,
    login_user,
    normalize_pack_id,
    register_user,
    resend_otp,
    update_user_preferences,
    verify_otp,
    verify_user_sha_access,
)
from services.tutor_service import (
    get_coach_context,
    get_coach_session_history,
    start_coach_session,
    submit_coach_message,
)
from services.coaching_service import (
    request_coding_hint,
    review_coding_submission,
    start_interview_session,
    submit_interview_answer,
    unlock_coding_solution,
)
from services.db import get_db_connection
from services.governance_service import (
    create_cohort,
    enroll_cohort_member,
    export_coach_csv,
    get_admin_usage_console,
    get_coach_dashboard,
    get_profile_and_governance,
    list_cohorts,
    record_consent,
    request_account_deletion,
    set_workspace_role,
    submit_feedback,
    submit_feedback_batch,
    update_tenant_config,
    upsert_learner_profile,
)
from services.learn_service import ask_lesson_ai_tutor, check_lesson_question, list_placement_lessons
from services.english_tutor_service import (
    bridge_phrase_to_english,
    evaluate_spoken_bilingual,
    start_english_roleplay,
    submit_english_roleplay_turn,
)
from services.locale_service import (
    get_state_language_recommendation,
    list_states_and_languages,
)
from services.resume_service import (
    BACKEND_DIR as RESUME_BASE_DIR,
    delete_resume_document,
    upload_and_review_resume,
    verify_signed_download_token,
)
from services.sandbox_service import evaluate_problem, execute_code
from services.sarvam_service import (
    sarvam_status,
    sarvam_stt_audio,
    sarvam_translate,
)
from services.school_service import (
    ask_school_tutor,
    get_school_overview,
    get_school_revision_plan,
    get_school_teacher_dashboard,
    grant_guardian_consent,
)
from services.speech_service import (
    TTS_VOICES,
    compute_cefr_level,
    synthesize_speech_async,
)
from services.tutor_chat_service import (
    TutorItemNotFoundError,
    clear_tutor_chat_session,
    delete_tutor_chat_session,
    send_coding_tutor_message,
    send_general_coach_message,
    send_interview_tutor_message,
    start_coding_tutor_session,
    start_general_coach_session,
    start_interview_tutor_session,
    switch_general_coach_pack,
    switch_interview_tutor_question,
)
from services.tutor_engine_client import (
    TutorEngineError,
    assess_speaking_session as te_assess_speaking,
    create_speaking_session as te_create_speaking_session,
    delete_speaking_session as te_delete_speaking_session,
    get_speaking_lesson as te_get_speaking_lesson,
    get_speaking_session as te_get_speaking_session,
    get_tutor_engine_health,
    get_tutor_speech_health,
    is_tutor_engine_enabled,
    list_speaking_lessons as te_list_speaking_lessons,
    list_tutor_providers,
    submit_speaking_conversation as te_speaking_conversation,
    submit_speaking_repeat as te_speaking_repeat,
    tutor_engine_fetch_audio,
    tutor_engine_synthesize,
    tutor_engine_transcribe,
    update_speaking_session as te_update_speaking_session,
)

_DB_INIT_LOCK = threading.Lock()


def _ensure_database_initialized() -> None:
    """Initialize schema and seed packs with startup retries for booting DB containers."""
    with _DB_INIT_LOCK:
        last_exc: Exception | None = None
        for attempt in range(5):
            try:
                with get_db_connection() as conn:
                    cur = conn.cursor()
                    cur.execute("SELECT to_regclass('public.users');")
                    has_users = cur.fetchone()[0] is not None
                    cur.execute("SELECT to_regclass('public.school_questions');")
                    has_school = cur.fetchone()[0] is not None
                    cur.execute("SELECT to_regclass('public.packs');")
                    has_packs = cur.fetchone()[0] is not None
                    pack_count = 0
                    cs_count = 0
                    if has_packs:
                        cur.execute("SELECT COUNT(*) FROM packs;")
                        pack_count = cur.fetchone()[0]
                        cur.execute("SELECT COUNT(*) FROM cs_fundamentals_questions;")
                        cs_count = cur.fetchone()[0]
                if (
                    not has_users
                    or not has_school
                    or pack_count < 3
                    or cs_count < 400
                    or os.getenv("AUTO_SEED_ON_STARTUP", "").lower() == "true"
                ):
                    from seed import run_migration_and_seed

                    run_migration_and_seed()
                return
            except Exception as exc:
                last_exc = exc
                if attempt < 4:
                    time.sleep(1.5)
        if last_exc is not None:
            print(
                f"[startup] DB auto-seed failed after 5 attempts: {last_exc}\n{traceback.format_exc()}",
                flush=True,
            )


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Auto-initialize schema and seed packs if database is fresh."""
    _ensure_database_initialized()
    yield


app = FastAPI(title="Vidhwan Multi-Purpose AI Coaching API", version="2.0.0", lifespan=lifespan)

_extra_origins = [
    o.strip().rstrip("/") for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip().rstrip("/")
]
_cors_regex = r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$"
_extra_origin_regex = os.getenv("CORS_ORIGIN_REGEX", "").strip()
if _extra_origin_regex:
    _cors_regex = rf"(?:{_cors_regex})|(?:{_extra_origin_regex})"

app.add_middleware(
    CORSMiddleware,
    allow_origins=_extra_origins,
    allow_origin_regex=_cors_regex,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

AUDIO_DIR = BACKEND_DIR / "audio_cache"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/audio", StaticFiles(directory=str(AUDIO_DIR)), name="audio")


# ---------------------------------------------------------------------------
# Request Schemas
# ---------------------------------------------------------------------------
class AptitudeCheckRequest(BaseModel):
    question_id: str
    chosen_option: str


class CodingRunRequest(BaseModel):
    problem_id: Optional[str] = None
    language: str
    code: str
    run_type: str = "sample"  # "sample" | "submit"
    custom_input: Optional[str] = None


class ProficiencySubmitRequest(BaseModel):
    answers: dict[str, str]  # {question_id: chosen_option}


class TTSRequest(BaseModel):
    text: str
    voice_id: str = "indian_female"
    rate: str = "-10%"
    language_code: str = "en-IN"
    provider: str = "auto"


class TranslateRequest(BaseModel):
    text: str
    target_language: str = "hi-IN"
    source_language: str = "en-IN"
    mode: str = "formal"


class BridgePhraseRequest(BaseModel):
    phrase: str
    learning_mode: str = "regional_bridge"
    language: str = "hi-IN"


class RolePlayStartRequest(BaseModel):
    scenario_id: Optional[str] = None
    learning_mode: str = "direct_english"
    language: str = "en-IN"


class RolePlayTurnRequest(BaseModel):
    learner_text: str
    learning_mode: str = "direct_english"
    language: str = "en-IN"


class SpeakingEvalRequest(BaseModel):
    expected_text: str
    transcribed_text: str
    learning_mode: str = "direct_english"
    language: str = "en-IN"


class RegisterRequest(BaseModel):
    email: str
    password: str
    name: str
    language: str = "en-IN"
    age_band: str = "adult"
    state: Optional[str] = None
    learning_mode: str = "direct_english"
    active_pack: str = "placement_engineering"


class PreferencesUpdateRequest(BaseModel):
    state: Optional[str] = None
    language: str = "en-IN"
    learning_mode: str = "direct_english"
    active_pack: Optional[str] = None


class CoachStartRequest(BaseModel):
    pack_id: Optional[str] = None
    module: str = "coach"
    topic: Optional[str] = None


class CoachMessageRequest(BaseModel):
    message: str
    pack_id: Optional[str] = None
    module: str = "coach"
    topic: Optional[str] = None
    question_id: Optional[str] = None
    question_text: Optional[str] = None


class AdminRoleUpdateRequest(BaseModel):
    role: str


class SchoolConsentRequest(BaseModel):
    guardian_name: str = "Parent / Guardian"


class SchoolTutorRequest(BaseModel):
    question: str
    topic_node_id: Optional[str] = None
    learning_mode: str = "direct_english"
    language: str = "en-IN"


class LoginRequest(BaseModel):
    email: str
    password: str


class VerifyOtpRequest(BaseModel):
    email: str
    otp: str
    user_sha_key: Optional[str] = None


class VerifySessionRequest(BaseModel):
    user_id: str
    user_sha_key: str


class ResendOtpRequest(BaseModel):
    email: str


class PracticeStartRequest(BaseModel):
    source: str = "aptitude"
    node_id: Optional[str] = None
    mode: str = "practice"
    count: int = 10
    duration_minutes: int = 20


class PracticeAnswerRequest(BaseModel):
    session_id: Optional[str] = None
    source: str = "aptitude"
    question_id: str
    chosen_option: str
    time_taken_seconds: float = 0.0
    idempotency_key: Optional[str] = None


class PracticeFinishRequest(BaseModel):
    session_id: str
    source: str = "aptitude"


class ExplainQuestionRequest(BaseModel):
    source: str = "aptitude"
    question_id: str


class CodingHintRequest(BaseModel):
    problem_id: str
    language: str = "python"
    user_code: str = ""
    message: str = ""
    hint_level: int = 1


class CodingUnlockRequest(BaseModel):
    problem_id: str


class CodingReviewRequest(BaseModel):
    problem_id: str
    language: str = "python"
    code: str
    status: str
    tests_passed: int = 0
    tests_total: int = 0


class InterviewStartRequest(BaseModel):
    subject: str
    difficulty: Optional[str] = None
    num_questions: int = 5


class InterviewAnswerRequest(BaseModel):
    learner_text: str


class LessonCheckRequest(BaseModel):
    lesson_id: str
    question_index: int
    chosen_option: str


class LessonAskRequest(BaseModel):
    lesson_id: str
    question: str
    language: str = "en"


class PlanItemStatusRequest(BaseModel):
    status: str


class TutorSynthesizeRequest(BaseModel):
    text: str
    speed: Optional[float] = None


class TutorSpeakingSessionCreateRequest(BaseModel):
    lesson_id: str
    ai_provider: Optional[str] = None


class TutorSpeakingSessionUpdateRequest(BaseModel):
    sentence_index: Optional[int] = None
    action: Optional[Literal["next", "prev", "reset"]] = None


class TutorCodingSessionCreateRequest(BaseModel):
    problem_id: str
    ai_provider: Optional[str] = None


class TutorCodingChatRequest(BaseModel):
    problem_id: str
    message: str
    language: str = "python"
    user_code: str = ""
    include_code: bool = False
    ai_provider: Optional[str] = None


class TutorInterviewSessionCreateRequest(BaseModel):
    question_id: str
    ai_provider: Optional[str] = None


class TutorInterviewSwitchQuestionRequest(BaseModel):
    question_id: str


class TutorInterviewChatRequest(BaseModel):
    question_id: str
    message: str
    ai_provider: Optional[str] = None


class TutorCoachSessionCreateRequest(BaseModel):
    pack_id: Optional[str] = None
    ai_provider: Optional[str] = None


class TutorCoachPackSwitchRequest(BaseModel):
    pack_id: str


class TutorCoachChatRequest(BaseModel):
    pack_id: Optional[str] = None
    message: str
    extra_context: Optional[str] = None
    ai_provider: Optional[str] = None


def _require_auth(x_user_id: Optional[str], x_user_sha_key: Optional[str]) -> dict:
    if not x_user_id or not x_user_sha_key:
        raise HTTPException(status_code=401, detail="Missing X-User-Id or X-User-Sha-Key header")
    try:
        return verify_user_sha_access(user_id=x_user_id, provided_sha_key=x_user_sha_key)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


def _optional_auth(x_user_id: Optional[str], x_user_sha_key: Optional[str]) -> dict | None:
    if not x_user_id or not x_user_sha_key:
        return None
    try:
        return verify_user_sha_access(user_id=x_user_id, provided_sha_key=x_user_sha_key)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


def _require_admin(
    x_user_id: Optional[str],
    x_user_sha_key: Optional[str],
    allow_teacher: bool = True,
) -> dict:
    auth = _require_auth(x_user_id, x_user_sha_key)
    allowed = ("admin", "teacher") if allow_teacher else ("admin",)
    if auth.get("role") not in allowed:
        raise HTTPException(
            status_code=403,
            detail="Administrator authorization required for this resource.",
        )
    return auth


def _require_pack_access(auth: dict, allowed_packs: tuple[str, ...]) -> None:
    if auth.get("active_pack") not in allowed_packs:
        raise HTTPException(
            status_code=403,
            detail=f"Current active package '{auth.get('active_pack')}' does not permit access to this module.",
        )


def _require_pack_if_auth(
    x_user_id: Optional[str],
    x_user_sha_key: Optional[str],
    allowed_packs: tuple[str, ...],
) -> dict | None:
    auth = _optional_auth(x_user_id, x_user_sha_key)
    if auth:
        _require_pack_access(auth, allowed_packs)
    return auth


# ---------------------------------------------------------------------------
# Health & Stats
# ---------------------------------------------------------------------------
@app.get("/api/health")
def health():
    settings = get_settings()
    counts = cache_get_json("health:table_counts")
    if not isinstance(counts, dict):
        with get_db_connection() as conn:
            cur = conn.cursor()
            counts = {}
            for tbl in [
                "questions",
                "cs_fundamentals_questions",
                "school_questions",
                "coding_problems",
                "coding_tests",
                "interview_questions",
                "english_questions",
                "lessons",
                "vocabulary_items",
                "listening_items",
                "role_play_scenarios",
            ]:
                try:
                    cur.execute(f"SELECT COUNT(*) FROM {tbl};")
                    counts[tbl] = cur.fetchone()[0]
                except Exception:
                    conn.rollback()
                    counts[tbl] = 0
            try:
                cur.execute("SELECT COUNT(*) FROM lessons WHERE title IS NOT NULL AND node_id NOT LIKE 'eng_%' AND node_id NOT LIKE 'school_%';")
                counts["placement_lessons"] = cur.fetchone()[0]
            except Exception:
                conn.rollback()
                counts["placement_lessons"] = 0
        cache_set_json("health:table_counts", counts, ttl_s=300)
    return {
        "status": "ok",
        "sandbox_provider": settings.sandbox.provider,
        "compilers": settings.sandbox.compilers,
        "llm": check_llm_health(),
        "redis": check_redis_health(),
        "sarvam": sarvam_status(),
        "tutor_engine": get_tutor_engine_health(),
        "tts_voices": TTS_VOICES,
        "counts": counts,
    }


# ---------------------------------------------------------------------------
# Indian States, Regional Languages & Learning Mode Locales
# ---------------------------------------------------------------------------
@app.get("/api/locales/states")
def api_locales_states():
    return {**list_states_and_languages(), "sarvam": sarvam_status()}


@app.get("/api/locales/recommend")
def api_locales_recommend(state: Optional[str] = Query(default=None)):
    return get_state_language_recommendation(state)


# ---------------------------------------------------------------------------
# Placement Pack: Aptitude Quiz (questions + question_answer_keys)
# ---------------------------------------------------------------------------
@app.get("/api/aptitude/questions")
def list_aptitude_questions(
    node_id: Optional[str] = Query(default=None),
    limit: int = Query(default=15, ge=1, le=100),
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    _require_pack_if_auth(x_user_id, x_user_sha_key, ("placement_engineering",))
    cache_key = f"curriculum:aptitude:{node_id or 'all'}:{limit}"
    cached = cache_get_json(cache_key)
    if isinstance(cached, dict):
        return cached
    with get_db_connection() as conn:
        cur = conn.cursor()
        if node_id:
            cur.execute(
                """
                SELECT id, node_id, difficulty, stem, options
                FROM questions
                WHERE node_id = %s
                ORDER BY id
                LIMIT %s;
                """,
                (node_id, limit),
            )
        else:
            cur.execute(
                """
                SELECT id, node_id, difficulty, stem, options
                FROM questions
                ORDER BY node_id, id
                LIMIT %s;
                """,
                (limit,),
            )
        rows = cur.fetchall()
    result = {
        "questions": [
            {
                "id": str(r[0]),
                "node_id": r[1],
                "difficulty": r[2],
                "stem": r[3],
                "options": r[4],
            }
            for r in rows
        ]
    }
    cache_set_json(cache_key, result, ttl_s=600)
    return result


@app.post("/api/aptitude/check")
def check_aptitude_answer(
    req: AptitudeCheckRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    _require_pack_if_auth(x_user_id, x_user_sha_key, ("placement_engineering",))
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT correct_option, explanation FROM question_answer_keys WHERE question_id = %s;",
            (req.question_id,),
        )
        row = cur.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Question answer key not found")
    correct_opt, explanation = row
    return {
        "question_id": req.question_id,
        "chosen_option": req.chosen_option,
        "correct_option": correct_opt,
        "is_correct": req.chosen_option.upper() == correct_opt.upper(),
        "explanation": explanation,
    }


# ---------------------------------------------------------------------------
# Placement Pack: Coding Coach (OnlineCompiler.io Sandbox)
# ---------------------------------------------------------------------------
@app.get("/api/coding/problems")
def list_coding_problems(
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    _require_pack_if_auth(x_user_id, x_user_sha_key, ("placement_engineering",))
    cache_key = "curriculum:coding_problems:all"
    cached = cache_get_json(cache_key)
    if isinstance(cached, dict):
        return cached
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT p.id, p.node_id, p.difficulty, p.statement, p.constraints, p.starter_code
            FROM coding_problems p
            ORDER BY p.node_id, p.difficulty, p.id;
            """
        )
        probs = cur.fetchall()
        cur.execute(
            """
            SELECT problem_id, input, expected_output, test_order
            FROM coding_tests
            WHERE kind = 'sample'
            ORDER BY problem_id, test_order;
            """
        )
        sample_rows = cur.fetchall()

    samples_by_prob: dict[str, list] = {}
    for pid, inp, exp, order in sample_rows:
        samples_by_prob.setdefault(str(pid), []).append(
            {"test_order": order, "input": inp, "expected_output": exp}
        )

    out = []
    for pid, node_id, diff, stmt, const, starter in probs:
        title = stmt.splitlines()[0].replace("###", "").strip()
        out.append(
            {
                "id": str(pid),
                "title": title,
                "node_id": node_id,
                "difficulty": diff,
                "statement": stmt,
                "constraints": const,
                "starter_code": starter,
                "sample_tests": samples_by_prob.get(str(pid), []),
            }
        )
    result = {"problems": out}
    cache_set_json(cache_key, result, ttl_s=600)
    return result


@app.post("/api/coding/run")
def run_coding_submission(
    req: CodingRunRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_pack_if_auth(x_user_id, x_user_sha_key, ("placement_engineering",))
    try:
        if req.custom_input is not None and not req.problem_id:
            return execute_code(language=req.language, code=req.code, stdin_input=req.custom_input)
        if not req.problem_id:
            raise HTTPException(status_code=400, detail="problem_id is required when evaluating problem tests")
        if req.custom_input is not None and req.run_type == "custom":
            return execute_code(language=req.language, code=req.code, stdin_input=req.custom_input)
        res = evaluate_problem(
            problem_id=req.problem_id,
            language=req.language,
            code=req.code,
            run_type=req.run_type,
            user_id=auth["user_id"] if auth else None,
            tenant_id=auth["tenant_id"] if auth else None,
        )
        if auth and req.run_type == "submit":
            with get_db_connection() as conn:
                cur = conn.cursor()
                cur.execute("SELECT node_id FROM coding_problems WHERE id = %s::uuid;", (req.problem_id,))
                row = cur.fetchone()
                if row:
                    res["mastery"] = update_node_mastery(
                        cur, user_id=auth["user_id"], tenant_id=auth["tenant_id"], node_id=row[0]
                    )
                    conn.commit()
        return res
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Sandbox execution failed: {exc}") from exc


# ---------------------------------------------------------------------------
# Placement Pack: Technical Interview (8 Subject Sets)
# ---------------------------------------------------------------------------
@app.get("/api/interview/questions")
def list_interview_questions(
    subject: Optional[str] = Query(default=None),
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    _require_pack_if_auth(x_user_id, x_user_sha_key, ("placement_engineering",))
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT DISTINCT subject FROM interview_questions ORDER BY subject;")
        subjects = [r[0] for r in cur.fetchall()]
        if subject:
            cur.execute(
                """
                SELECT id, subject, difficulty, question_text, key_points, common_mistakes, rubric
                FROM interview_questions
                WHERE subject = %s
                ORDER BY id;
                """,
                (subject,),
            )
        else:
            cur.execute(
                """
                SELECT id, subject, difficulty, question_text, key_points, common_mistakes, rubric
                FROM interview_questions
                ORDER BY subject, id;
                """
            )
        rows = cur.fetchall()
    return {
        "subjects": subjects,
        "questions": [
            {
                "id": str(r[0]),
                "subject": r[1],
                "difficulty": r[2],
                "question_text": r[3],
                "key_points": r[4],
                "common_mistakes": r[5],
                "rubric": r[6],
            }
            for r in rows
        ],
    }


# ---------------------------------------------------------------------------
# Adult English Pack: Proficiency Check, Lessons, Vocab, Listening, Role-Play
# ---------------------------------------------------------------------------
@app.get("/api/english/overview")
def get_english_overview(
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    _require_pack_if_auth(x_user_id, x_user_sha_key, ("adult_english",))
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, node_id, level, question_kind, difficulty, stem, options
            FROM english_questions
            ORDER BY question_kind DESC, level, id;
            """
        )
        eq_rows = cur.fetchall()

        cur.execute("SELECT id, node_id, level, content FROM lessons WHERE node_id LIKE 'eng_%' ORDER BY level, id;")
        lesson_rows = cur.fetchall()

        cur.execute("SELECT id, word, level, node_id, meanings, audio_path FROM vocabulary_items ORDER BY level, word LIMIT 40;")
        vocab_rows = cur.fetchall()

        cur.execute("SELECT id, level, audio_path, transcript, check_questions FROM listening_items ORDER BY level, id;")
        listen_rows = cur.fetchall()

        cur.execute("SELECT id, level, scenario_title, persona_and_scope_rules, turn_limit FROM role_play_scenarios ORDER BY level, id;")
        rp_rows = cur.fetchall()

    return {
        "proficiency_questions": [
            {
                "id": str(r[0]),
                "node_id": r[1],
                "level": r[2],
                "question_kind": r[3],
                "difficulty": r[4],
                "stem": r[5],
                "options": r[6],
            }
            for r in eq_rows
            if r[3] == "proficiency_check"
        ],
        "practice_questions": [
            {
                "id": str(r[0]),
                "node_id": r[1],
                "level": r[2],
                "question_kind": r[3],
                "difficulty": r[4],
                "stem": r[5],
                "options": r[6],
            }
            for r in eq_rows
            if r[3] == "practice_quiz"
        ],
        "lessons": [
            {"id": str(r[0]), "node_id": r[1], "level": r[2], "content": r[3]}
            for r in lesson_rows
        ],
        "vocabulary": [
            {
                "id": str(r[0]),
                "word": r[1],
                "level": r[2],
                "node_id": r[3],
                "meanings": r[4],
                "audio_url": f"/{r[5].replace('audio_cache/', 'audio/')}" if r[5] else None,
            }
            for r in vocab_rows
        ],
        "listening": [
            {
                "id": str(r[0]),
                "level": r[1],
                "audio_url": f"/{r[2].replace('audio_cache/', 'audio/')}" if r[2] else None,
                "transcript": r[3],
                "check_questions": r[4],
            }
            for r in listen_rows
        ],
        "role_plays": [
            {
                "id": r[0],
                "level": r[1],
                "scenario_title": r[2],
                "persona_and_scope_rules": r[3],
                "turn_limit": r[4],
            }
            for r in rp_rows
        ],
        "tts_voices": TTS_VOICES,
    }


@app.post("/api/english/proficiency/grade")
def grade_english_questions(req: ProficiencySubmitRequest):
    if not req.answers:
        raise HTTPException(status_code=400, detail="No answers submitted")

    q_ids = list(req.answers.keys())
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT question_id::text, correct_option, explanation
            FROM english_question_answer_keys
            WHERE question_id = ANY(%s::uuid[]);
            """,
            (q_ids,),
        )
        key_map = {qid: (opt, expl) for qid, opt, expl in cur.fetchall()}

    correct_count = 0
    details = []
    for qid, chosen in req.answers.items():
        if qid not in key_map:
            continue
        corr, expl = key_map[qid]
        ok = chosen.upper() == corr.upper()
        if ok:
            correct_count += 1
        details.append(
            {
                "question_id": qid,
                "chosen_option": chosen,
                "correct_option": corr,
                "is_correct": ok,
                "explanation": expl,
            }
        )

    total = len(details)
    level = compute_cefr_level(correct_count, total)
    return {
        "score": correct_count,
        "total": total,
        "cefr_level": level,
        "details": details,
    }


@app.post("/api/english/tts")
async def generate_tts(req: TTSRequest):
    try:
        res = await synthesize_speech_async(
            text=req.text,
            voice_id=req.voice_id,
            rate=req.rate,
            language_code=req.language_code,
            provider=req.provider,
        )
        storage_path = res.get("storage_path")
        if storage_path:
            with get_db_connection() as conn:
                cur = conn.cursor()
                cur.execute(
                    """
                    INSERT INTO audio_assets (text_hash, language, storage_path)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (text_hash) DO UPDATE SET storage_path = EXCLUDED.storage_path;
                    """,
                    (res["text_hash"], res["language"], storage_path),
                )
                conn.commit()
            audio_url = res.get("audio_url") or ("/" + storage_path.replace("audio_cache/", "audio/"))
        else:
            audio_url = res.get("audio_url")
        return {**res, "audio_url": audio_url}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"TTS generation failed: {exc}") from exc


@app.post("/api/english/translate")
def api_english_translate(
    req: TranslateRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _optional_auth(x_user_id, x_user_sha_key)
    return sarvam_translate(
        text=req.text,
        target_language=req.target_language,
        source_language=req.source_language,
        tenant_id=auth["tenant_id"] if auth else DEFAULT_TENANT_ID,
        user_id=auth["user_id"] if auth else None,
        pack_id="adult_english",
        mode=req.mode,
    )


@app.post("/api/english/stt")
async def api_english_stt(
    file: UploadFile = File(...),
    language_code: str = Form(default="unknown"),
    translate_to_english: bool = Form(default=False),
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _optional_auth(x_user_id, x_user_sha_key)
    audio_bytes = await file.read()
    try:
        stt_res = sarvam_stt_audio(
            audio_bytes=audio_bytes,
            filename=file.filename or "speech.wav",
            language_code=language_code,
            translate_to_english=translate_to_english,
            tenant_id=auth["tenant_id"] if auth else DEFAULT_TENANT_ID,
            user_id=auth["user_id"] if auth else None,
            pack_id="adult_english",
        )
        if not stt_res.get("ok") and stt_res.get("provider") == "offline_fallback" and is_tutor_engine_enabled():
            try:
                te = await asyncio.to_thread(
                    tutor_engine_transcribe,
                    audio_bytes,
                    file.filename or "speech.wav",
                    file.content_type or "audio/wav",
                )
                return {
                    "ok": True,
                    "transcript": te.get("text", ""),
                    "detected_language": te.get("language") or "en",
                    "translated_to_english": False,
                    "latency_ms": te.get("processing_time_ms", 0),
                    "provider": f"tutor_engine:{te.get('provider', 'faster_whisper')}",
                    "model": te.get("model"),
                }
            except TutorEngineError:
                pass
        return stt_res
    except RateLimitExceededError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/english/bridge-phrase")
def api_english_bridge_phrase(
    req: BridgePhraseRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _optional_auth(x_user_id, x_user_sha_key)
    try:
        return bridge_phrase_to_english(
            phrase=req.phrase,
            learning_mode=req.learning_mode,
            language=req.language,
            tenant_id=auth["tenant_id"] if auth else DEFAULT_TENANT_ID,
            user_id=auth["user_id"] if auth else None,
        )
    except RateLimitExceededError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/english/roleplay/start")
def api_english_roleplay_start(
    req: RolePlayStartRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    try:
        return start_english_roleplay(
            scenario_id=req.scenario_id,
            user_id=auth["user_id"],
            tenant_id=auth["tenant_id"],
            learning_mode=req.learning_mode,
            language=req.language,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/english/roleplay/{session_id}/turn")
def api_english_roleplay_turn(
    session_id: str,
    req: RolePlayTurnRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    try:
        return submit_english_roleplay_turn(
            session_id=session_id,
            user_id=auth["user_id"],
            tenant_id=auth["tenant_id"],
            learner_text=req.learner_text,
            learning_mode=req.learning_mode,
            language=req.language,
        )
    except RateLimitExceededError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/english/speaking/evaluate")
def evaluate_speaking(
    req: SpeakingEvalRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _optional_auth(x_user_id, x_user_sha_key)
    return evaluate_spoken_bilingual(
        expected_text=req.expected_text,
        transcribed_text=req.transcribed_text,
        learning_mode=req.learning_mode,
        language=req.language,
        tenant_id=auth["tenant_id"] if auth else DEFAULT_TENANT_ID,
        user_id=auth["user_id"] if auth else None,
    )


# ---------------------------------------------------------------------------
# Pack 2: School Revision (CBSE Class 9-10, Minor-Safe, Guardian Consent)
# ---------------------------------------------------------------------------
@app.get("/api/school/overview")
def api_school_overview(
    node_id: Optional[str] = Query(default=None),
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_pack_if_auth(x_user_id, x_user_sha_key, ("school_revision",))
    return get_school_overview(
        user_id=auth["user_id"] if auth else None,
        tenant_id=auth["tenant_id"] if auth else DEFAULT_TENANT_ID,
        node_id=node_id,
    )


@app.post("/api/school/consent")
def api_school_consent(
    req: SchoolConsentRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    return grant_guardian_consent(
        user_id=auth["user_id"],
        tenant_id=auth["tenant_id"],
        guardian_name=req.guardian_name,
    )


@app.post("/api/school/check")
def api_school_check(
    req: AptitudeCheckRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    _require_pack_if_auth(x_user_id, x_user_sha_key, ("school_revision",))
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT correct_option, explanation FROM school_question_answer_keys WHERE question_id = %s::uuid;",
            (req.question_id,),
        )
        row = cur.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="School question answer key not found")
    correct_opt, explanation = row
    return {
        "question_id": req.question_id,
        "chosen_option": req.chosen_option,
        "correct_option": correct_opt,
        "is_correct": req.chosen_option.upper() == correct_opt.upper(),
        "explanation": explanation,
    }


@app.post("/api/school/tutor")
def api_school_tutor(
    req: SchoolTutorRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_pack_if_auth(x_user_id, x_user_sha_key, ("school_revision",))
    try:
        return ask_school_tutor(
            question=req.question,
            topic_node_id=req.topic_node_id,
            user_id=auth["user_id"] if auth else None,
            tenant_id=auth["tenant_id"] if auth else DEFAULT_TENANT_ID,
            learning_mode=req.learning_mode,
            language=req.language,
        )
    except RateLimitExceededError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc


@app.get("/api/school/plan")
def api_school_plan(
    daily_minutes: Optional[int] = Query(default=None, ge=15, le=90),
    minutes_per_day: Optional[int] = Query(default=None, ge=15, le=90),
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    _require_pack_access(auth, ("school_revision",))
    effective_minutes = daily_minutes if daily_minutes is not None else (minutes_per_day if minutes_per_day is not None else 30)
    return get_school_revision_plan(
        user_id=auth["user_id"],
        tenant_id=auth["tenant_id"],
        daily_minutes=effective_minutes,
    )


@app.get("/api/school/teacher-dashboard")
def api_school_teacher_dashboard(
    threshold: float = Query(default=60.0, ge=10.0, le=95.0),
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_admin(x_user_id, x_user_sha_key, allow_teacher=True)
    return get_school_teacher_dashboard(
        tenant_id=auth["tenant_id"],
        threshold=threshold,
    )


# ---------------------------------------------------------------------------
# Role-Protected Administrative Endpoints (401 Unauthenticated / 403 Unauthorized)
# ---------------------------------------------------------------------------
@app.get("/api/admin/overview")
def api_admin_overview(
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_admin(x_user_id, x_user_sha_key, allow_teacher=True)
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT COUNT(*), COUNT(*) FILTER (WHERE is_verified) FROM users;")
        total_users, verified_users = cur.fetchone()
        cur.execute(
            """
            SELECT active_pack, COUNT(*)
            FROM users
            GROUP BY active_pack;
            """
        )
        pack_distribution = {str(r[0] or "placement_engineering"): int(r[1]) for r in cur.fetchall()}
        cur.execute(
            """
            SELECT COALESCE(pack_id, 'unknown'), COUNT(*), COUNT(*) FILTER (WHERE status = 'blocked_injection')
            FROM ai_usage_logs
            GROUP BY COALESCE(pack_id, 'unknown');
            """
        )
        ai_stats = [
            {"pack_id": r[0], "calls": int(r[1]), "blocked_injections": int(r[2])}
            for r in cur.fetchall()
        ]
    return {
        "role": auth["role"],
        "total_users": int(total_users or 0),
        "verified_users": int(verified_users or 0),
        "pack_distribution": pack_distribution,
        "ai_stats": ai_stats,
        "llm_health": check_llm_health(),
    }


@app.get("/api/admin/users")
def api_admin_list_users(
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    _require_admin(x_user_id, x_user_sha_key, allow_teacher=False)
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT id, email, name, is_verified, active_pack, role, created_at
            FROM (
                SELECT DISTINCT ON (u.id)
                       u.id::text AS id,
                       u.email,
                       u.name,
                       u.is_verified,
                       COALESCE(u.active_pack, 'placement_engineering') AS active_pack,
                       COALESCE(m.role, 'learner') AS role,
                       u.created_at
                FROM users u
                LEFT JOIN memberships m ON m.user_id = u.id
                ORDER BY
                    u.id,
                    CASE m.role
                        WHEN 'platform_admin' THEN 1
                        WHEN 'tenant_admin' THEN 2
                        WHEN 'coach' THEN 3
                        ELSE 4
                    END ASC,
                    m.created_at ASC
            ) AS deduped
            ORDER BY created_at DESC
            LIMIT 100;
            """
        )
        rows = cur.fetchall()
    return {
        "users": [
            {
                "id": r[0],
                "email": r[1],
                "name": r[2],
                "is_verified": bool(r[3]),
                "active_pack": r[4],
                "role": r[5],
                "created_at": r[6].isoformat() if r[6] else None,
            }
            for r in rows
        ]
    }


@app.post("/api/admin/users/{target_user_id}/role")
def api_admin_update_user_role(
    target_user_id: str,
    req: AdminRoleUpdateRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_admin(x_user_id, x_user_sha_key, allow_teacher=False)
    allowed_db_roles = ("learner", "coach", "tenant_admin", "platform_admin")
    clean_role = req.role.strip().lower()
    if clean_role not in allowed_db_roles:
        raise HTTPException(status_code=400, detail=f"Invalid role. Expected one of: {allowed_db_roles}")
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM users WHERE id = %s::uuid;", (target_user_id,))
        if not cur.fetchone():
            raise HTTPException(status_code=404, detail="Target user not found")
        cur.execute("SELECT tenant_id FROM memberships WHERE user_id = %s::uuid LIMIT 1;", (target_user_id,))
        m_row = cur.fetchone()
        t_id = str(m_row[0]) if m_row else auth["tenant_id"]
        cur.execute("DELETE FROM memberships WHERE user_id = %s::uuid AND tenant_id = %s::uuid;", (target_user_id, t_id))
        cur.execute(
            "INSERT INTO memberships (user_id, tenant_id, role) VALUES (%s::uuid, %s::uuid, %s);",
            (target_user_id, t_id, clean_role),
        )
        cur.execute(
            "INSERT INTO audit_logs (tenant_id, actor_id, action, target) VALUES (%s::uuid, %s::uuid, %s, %s);",
            (t_id, auth["user_id"], f"admin.role_updated:{clean_role}", target_user_id),
        )
        conn.commit()
    invalidate_user_auth_cache(target_user_id)
    return {"user_id": target_user_id, "role": clean_role}


# ---------------------------------------------------------------------------
# Package-Isolated, Grounded AI Coach Endpoints
# ---------------------------------------------------------------------------
@app.get("/api/coach/context")
def api_coach_context(
    pack_id: Optional[str] = Query(default=None),
    module: str = Query(default="coach"),
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    target_pack = normalize_pack_id(pack_id) if pack_id else auth["active_pack"]
    return get_coach_context(
        user_id=auth["user_id"],
        tenant_id=auth["tenant_id"],
        pack_id=target_pack,
        module=module,
    )


@app.post("/api/coach/session/start")
def api_coach_session_start(
    req: CoachStartRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    target_pack = normalize_pack_id(req.pack_id) if req.pack_id else auth["active_pack"]
    return start_coach_session(
        user_id=auth["user_id"],
        tenant_id=auth["tenant_id"],
        pack_id=target_pack,
        module=req.module,
        topic=req.topic,
    )


@app.get("/api/coach/session/{session_id}")
def api_coach_session_history(
    session_id: str,
    pack_id: Optional[str] = Query(default=None),
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    try:
        return get_coach_session_history(
            session_id=session_id,
            user_id=auth["user_id"],
            tenant_id=auth["tenant_id"],
            expected_pack_id=pack_id,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/coach/session/{session_id}/message")
def api_coach_session_message(
    session_id: str,
    req: CoachMessageRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    target_pack = normalize_pack_id(req.pack_id) if req.pack_id else auth["active_pack"]
    try:
        return submit_coach_message(
            session_id=session_id,
            user_id=auth["user_id"],
            tenant_id=auth["tenant_id"],
            pack_id=target_pack,
            message=req.message,
            module=req.module,
            topic=req.topic,
            question_id=req.question_id,
            question_text=req.question_text,
            learning_mode=auth.get("learning_mode", "direct_english"),
            language=auth.get("language", "en-IN"),
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except RateLimitExceededError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/coach/ask")
def api_coach_ask(
    req: CoachMessageRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    target_pack = normalize_pack_id(req.pack_id) if req.pack_id else auth["active_pack"]
    try:
        return submit_coach_message(
            session_id=None,
            user_id=auth["user_id"],
            tenant_id=auth["tenant_id"],
            pack_id=target_pack,
            message=req.message,
            module=req.module,
            topic=req.topic,
            question_id=req.question_id,
            question_text=req.question_text,
            learning_mode=auth.get("learning_mode", "direct_english"),
            language=auth.get("language", "en-IN"),
        )
    except RateLimitExceededError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Auth & User-ID SHA-256 Security Gate
# ---------------------------------------------------------------------------
@app.post("/api/auth/register")
def api_register(req: RegisterRequest):
    try:
        return register_user(
            email=req.email,
            password=req.password,
            name=req.name,
            language=req.language,
            age_band=req.age_band,
            state=req.state,
            learning_mode=req.learning_mode,
            active_pack=req.active_pack,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/auth/preferences")
def api_auth_preferences(
    req: PreferencesUpdateRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    try:
        return update_user_preferences(
            user_id=auth["user_id"],
            state=req.state,
            language=req.language,
            learning_mode=req.learning_mode,
            active_pack=req.active_pack,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/auth/login")
def api_login(req: LoginRequest):
    try:
        return login_user(email=req.email, password=req.password)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc


@app.post("/api/auth/verify-otp")
def api_verify_otp(req: VerifyOtpRequest):
    try:
        return verify_otp(email=req.email, otp=req.otp, provided_sha_key=req.user_sha_key)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc



@app.post("/api/auth/resend-otp")
def api_resend_otp(req: ResendOtpRequest):
    try:
        return resend_otp(email=req.email)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/auth/verify-session")
def api_verify_session(req: VerifySessionRequest):
    try:
        return verify_user_sha_access(user_id=req.user_id, provided_sha_key=req.user_sha_key)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@app.get("/api/auth/me")
def api_auth_me(
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    return _require_auth(x_user_id, x_user_sha_key)


# ---------------------------------------------------------------------------
# Placement Pack: CS Fundamentals MCQs (Dedicated Isolated Tables)
# ---------------------------------------------------------------------------
@app.get("/api/cs/questions")
def list_cs_questions(
    subject: Optional[str] = Query(default=None),
    node_id: Optional[str] = Query(default=None),
    difficulty: Optional[str] = Query(default=None),
    limit: int = Query(default=25, ge=1, le=400),
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    _require_pack_if_auth(x_user_id, x_user_sha_key, ("placement_engineering",))
    cache_key = f"curriculum:cs:{subject or 'all'}:{node_id or 'all'}:{difficulty or 'all'}:{limit}"
    cached = cache_get_json(cache_key)
    if isinstance(cached, dict):
        return cached
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT node_id, subject, COUNT(*) AS cnt
            FROM cs_fundamentals_questions
            GROUP BY node_id, subject
            ORDER BY subject;
            """
        )
        subjects = [{"node_id": r[0], "subject": r[1], "count": int(r[2])} for r in cur.fetchall()]

        clauses = []
        params: list = []
        if node_id:
            clauses.append("node_id = %s")
            params.append(node_id)
        elif subject:
            clauses.append("subject = %s")
            params.append(subject)
        if difficulty in ("easy", "medium", "hard"):
            clauses.append("difficulty = %s")
            params.append(difficulty)

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        params.append(limit)
        cur.execute(
            f"SELECT id, node_id, subject, difficulty, stem, options FROM cs_fundamentals_questions {where_sql} ORDER BY subject, id LIMIT %s;",
            tuple(params),
        )
        rows = cur.fetchall()
    result = {
        "subjects": subjects,
        "questions": [
            {
                "id": str(r[0]),
                "node_id": r[1],
                "subject": r[2],
                "difficulty": r[3],
                "stem": r[4],
                "options": r[5],
            }
            for r in rows
        ],
    }
    cache_set_json(cache_key, result, ttl_s=600)
    return result


@app.post("/api/cs/check")
def check_cs_answer(
    req: AptitudeCheckRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    _require_pack_if_auth(x_user_id, x_user_sha_key, ("placement_engineering",))
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT correct_option, explanation FROM cs_fundamentals_answer_keys WHERE question_id = %s::uuid;",
            (req.question_id,),
        )
        row = cur.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="CS question answer key not found")
    correct_opt, explanation = row
    return {
        "question_id": req.question_id,
        "chosen_option": req.chosen_option,
        "correct_option": correct_opt,
        "is_correct": req.chosen_option.upper() == correct_opt.upper(),
        "explanation": explanation,
    }


# ---------------------------------------------------------------------------
# E4 Assessment Engine, E5 Mastery & AI MCQ Explanations
# ---------------------------------------------------------------------------
@app.post("/api/practice/start")
def api_practice_start(
    req: PracticeStartRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    try:
        return start_practice_session(
            user_id=auth["user_id"],
            tenant_id=auth["tenant_id"],
            source=req.source,
            node_id=req.node_id,
            mode=req.mode,
            count=req.count,
            duration_minutes=req.duration_minutes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/practice/answer")
def api_practice_answer(
    req: PracticeAnswerRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    try:
        return submit_practice_answer(
            session_id=req.session_id,
            user_id=auth["user_id"],
            tenant_id=auth["tenant_id"],
            source=req.source,
            question_id=req.question_id,
            chosen_option=req.chosen_option,
            time_taken_seconds=req.time_taken_seconds,
            idempotency_key=req.idempotency_key,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/practice/finish")
def api_practice_finish(
    req: PracticeFinishRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    try:
        return finish_practice_session(
            session_id=req.session_id,
            user_id=auth["user_id"],
            tenant_id=auth["tenant_id"],
            source=req.source,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/practice/explain")
def api_practice_explain(
    req: ExplainQuestionRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _optional_auth(x_user_id, x_user_sha_key)
    try:
        return explain_mcq_question(
            source=req.source,
            question_id=req.question_id,
            user_id=auth["user_id"] if auth else None,
            tenant_id=auth["tenant_id"] if auth else DEFAULT_TENANT_ID,
        )
    except RateLimitExceededError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# P1-B Socratic Coding Coach (Levelled Hints, Spoiler Guard, Review)
# ---------------------------------------------------------------------------
@app.post("/api/coding/hint")
def api_coding_hint(
    req: CodingHintRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    _require_pack_access(auth, ("placement_engineering",))
    try:
        return request_coding_hint(
            problem_id=req.problem_id,
            user_id=auth["user_id"],
            tenant_id=auth["tenant_id"],
            language=req.language,
            user_code=req.user_code,
            message=req.message,
            hint_level=req.hint_level,
        )
    except RateLimitExceededError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/coding/unlock-solution")
def api_coding_unlock_solution(
    req: CodingUnlockRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    try:
        return unlock_coding_solution(
            problem_id=req.problem_id,
            user_id=auth["user_id"],
            tenant_id=auth["tenant_id"],
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc



@app.post("/api/coding/review")
def api_coding_review(
    req: CodingReviewRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    try:
        return review_coding_submission(
            problem_id=req.problem_id,
            language=req.language,
            code=req.code,
            status=req.status,
            tests_passed=req.tests_passed,
            tests_total=req.tests_total,
            user_id=auth["user_id"],
            tenant_id=auth["tenant_id"],
        )
    except RateLimitExceededError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# P1-C Technical Interview Coach (Stateful Multi-Turn + 0-5 Rubric)
# ---------------------------------------------------------------------------
@app.post("/api/interview/session/start")
def api_interview_session_start(
    req: InterviewStartRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    _require_pack_access(auth, ("placement_engineering",))
    try:
        return start_interview_session(
            subject=req.subject,
            user_id=auth["user_id"],
            tenant_id=auth["tenant_id"],
            difficulty=req.difficulty,
            num_questions=req.num_questions,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/interview/session/{session_id}/answer")
def api_interview_session_answer(
    session_id: str,
    req: InterviewAnswerRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    try:
        return submit_interview_answer(
            session_id=session_id,
            user_id=auth["user_id"],
            tenant_id=auth["tenant_id"],
            learner_text=req.learner_text,
        )
    except RateLimitExceededError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# E5 Readiness Dashboard & E6 Daily Plan
# ---------------------------------------------------------------------------
@app.get("/api/dashboard/readiness")
def api_dashboard_readiness(
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    snap = compute_readiness_snapshot(user_id=auth["user_id"], tenant_id=auth["tenant_id"])
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            SELECT feature, model, cached, status, latency_ms, created_at
            FROM ai_usage_logs
            WHERE tenant_id = %s::uuid
            ORDER BY created_at DESC
            LIMIT 10;
            """,
            (auth["tenant_id"],),
        )
        recent_ai = [
            {
                "feature": r[0],
                "model": r[1],
                "cached": r[2],
                "status": r[3],
                "latency_ms": r[4],
                "created_at": r[5].isoformat(),
            }
            for r in cur.fetchall()
        ]
    return {**snap, "recent_ai_logs": recent_ai, "llm_health": check_llm_health()}


@app.get("/api/plan/today")
def api_plan_today(
    daily_minutes: int = Query(default=60, ge=15, le=180),
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    return get_or_create_daily_plan(
        user_id=auth["user_id"],
        tenant_id=auth["tenant_id"],
        daily_minutes=daily_minutes,
    )


@app.post("/api/plan/item/{item_id}/status")
def api_plan_item_status(
    item_id: str,
    req: PlanItemStatusRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    try:
        return update_plan_item_status(
            item_id=item_id,
            user_id=auth["user_id"],
            tenant_id=auth["tenant_id"],
            status=req.status,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# P1-D Resume Review (PDF Upload, Signed Download, Delete)
# ---------------------------------------------------------------------------
@app.post("/api/resume/review")
async def api_resume_review(
    file: UploadFile = File(...),
    job_description: str = Form(default=""),
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    _require_pack_access(auth, ("placement_engineering",))
    pdf_bytes = await file.read()
    try:
        return upload_and_review_resume(
            filename=file.filename or "resume.pdf",
            pdf_bytes=pdf_bytes,
            user_id=auth["user_id"],
            tenant_id=auth["tenant_id"],
            job_description=job_description,
        )
    except RateLimitExceededError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/resume/{document_id}/download")
def api_resume_download(document_id: str, token: str = Query(...), user_id: str = Query(...)):
    if not verify_signed_download_token(document_id, user_id, token):
        raise HTTPException(status_code=403, detail="Invalid or expired signed URL token")
    with get_db_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            "SELECT storage_path FROM documents WHERE id = %s::uuid AND user_id = %s::uuid AND deleted_at IS NULL;",
            (document_id, user_id),
        )
        row = cur.fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Document not found")
    pdf_path = RESUME_BASE_DIR / row[0]
    if not pdf_path.is_file():
        raise HTTPException(status_code=404, detail="Stored PDF file missing")
    return Response(content=pdf_path.read_bytes(), media_type="application/pdf")


@app.delete("/api/resume/{document_id}")
def api_resume_delete(
    document_id: str,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    try:
        return delete_resume_document(
            document_id=document_id,
            user_id=auth["user_id"],
            tenant_id=auth["tenant_id"],
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Pack 1 Interactive Learning Hub (W3Schools-style Lessons + Try It + AI)
# ---------------------------------------------------------------------------
@app.get("/api/learn/lessons")
def api_list_placement_lessons(node_id: Optional[str] = Query(default=None)):
    return list_placement_lessons(node_id=node_id)


@app.post("/api/learn/check")
def api_check_lesson_question(req: LessonCheckRequest):
    try:
        return check_lesson_question(
            lesson_id=req.lesson_id,
            question_index=req.question_index,
            chosen_option=req.chosen_option,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/learn/ask")
def api_ask_lesson_tutor(
    req: LessonAskRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _optional_auth(x_user_id, x_user_sha_key)
    try:
        return ask_lesson_ai_tutor(
            lesson_id=req.lesson_id,
            question=req.question,
            language=req.language,
            user_id=auth["user_id"] if auth else None,
            tenant_id=auth["tenant_id"] if auth else DEFAULT_TENANT_ID,
        )
    except RateLimitExceededError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# E1/E2/E9/E11/S11/S14: Governance, Onboarding, Consent, Cohorts, Coach, Admin, Feedback
# ---------------------------------------------------------------------------
class LearnerProfileRequest(BaseModel):
    pack_id: str = "placement_engineering"
    goal: str
    daily_minutes: int = 45
    target_role: str = "Software Development Engineer (SDE)"
    branch: str = "CSE"
    graduation_year: str = "2027"
    starting_level: str = "intermediate"
    language: str = "en"


class ConsentRequest(BaseModel):
    consent_type: str
    granted: bool = True
    pack_id: str = "placement_engineering"
    version: str = "1.0"
    granted_by_guardian: bool = False


class DeletionRequestBody(BaseModel):
    reason: str = ""


class FeedbackRequest(BaseModel):
    pack_id: str = "placement_engineering"
    feedback_kind: Optional[str] = None
    score: Optional[int] = None
    ratings: Optional[dict[str, int]] = None
    comment: str = ""


class WorkspaceRoleRequest(BaseModel):
    role: str
    enabled: bool = True


class CohortCreateRequest(BaseModel):
    name: str


class CohortMemberEnrollRequest(BaseModel):
    email: str


class AdminConfigUpdateRequest(BaseModel):
    monthly_ai_budget: Optional[float] = None
    pack_id: Optional[str] = None
    enabled: Optional[bool] = None


@app.get("/api/profile/onboarding")
def api_get_onboarding_profile(
    pack_id: str = Query(default="placement_engineering"),
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    try:
        return get_profile_and_governance(user_id=auth["user_id"], tenant_id=auth["tenant_id"], pack_id=pack_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.put("/api/profile/onboarding")
def api_put_onboarding_profile(
    req: LearnerProfileRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    try:
        return upsert_learner_profile(
            user_id=auth["user_id"],
            tenant_id=auth["tenant_id"],
            pack_id=req.pack_id,
            goal=req.goal,
            daily_minutes=req.daily_minutes,
            target_role=req.target_role,
            branch=req.branch,
            graduation_year=req.graduation_year,
            starting_level=req.starting_level,
            language=req.language,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/profile/consent")
def api_record_consent(
    req: ConsentRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    try:
        return record_consent(
            user_id=auth["user_id"],
            tenant_id=auth["tenant_id"],
            consent_type=req.consent_type,
            granted=req.granted,
            pack_id=req.pack_id,
            version=req.version,
            granted_by_guardian=req.granted_by_guardian,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/profile/delete-request")
def api_request_account_deletion(
    req: DeletionRequestBody,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    return request_account_deletion(user_id=auth["user_id"], tenant_id=auth["tenant_id"], reason=req.reason)


@app.post("/api/feedback")
def api_submit_feedback(
    req: FeedbackRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    try:
        if req.ratings:
            return submit_feedback_batch(
                user_id=auth["user_id"],
                tenant_id=auth["tenant_id"],
                ratings=req.ratings,
                comment=req.comment,
                pack_id=req.pack_id,
            )
        if req.feedback_kind and req.score is not None:
            return submit_feedback(
                user_id=auth["user_id"],
                tenant_id=auth["tenant_id"],
                feedback_kind=req.feedback_kind,
                score=req.score,
                comment=req.comment,
                pack_id=req.pack_id,
            )
        raise ValueError("Provide either `ratings` map or both `feedback_kind` and `score`.")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/governance/role")
def api_set_workspace_role(
    req: WorkspaceRoleRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    try:
        res = set_workspace_role(
            user_id=auth["user_id"],
            tenant_id=auth["tenant_id"],
            role=req.role,
            enabled=req.enabled,
        )
        invalidate_user_auth_cache(auth["user_id"])
        return res
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc



@app.get("/api/cohorts")
def api_list_cohorts(
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    try:
        return {"cohorts": list_cohorts(user_id=auth["user_id"], tenant_id=auth["tenant_id"])}
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@app.post("/api/cohorts")
def api_create_cohort(
    req: CohortCreateRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    try:
        return create_cohort(user_id=auth["user_id"], tenant_id=auth["tenant_id"], name=req.name)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc



@app.post("/api/cohorts/{cohort_id}/members")
def api_enroll_cohort_member(
    cohort_id: str,
    req: CohortMemberEnrollRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    try:
        return enroll_cohort_member(
            user_id=auth["user_id"],
            tenant_id=auth["tenant_id"],
            cohort_id=cohort_id,
            member_email=req.email,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc



@app.get("/api/coach/dashboard")
def api_get_coach_dashboard(
    cohort_id: Optional[str] = Query(default=None),
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    try:
        return get_coach_dashboard(user_id=auth["user_id"], tenant_id=auth["tenant_id"], cohort_id=cohort_id)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@app.get("/api/coach/export.csv")
def api_export_coach_csv(
    cohort_id: Optional[str] = Query(default=None),
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    try:
        csv_body = export_coach_csv(user_id=auth["user_id"], tenant_id=auth["tenant_id"], cohort_id=cohort_id)
        return Response(
            content=csv_body,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="cohort_readiness_report.csv"'},
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@app.get("/api/admin/usage")
def api_get_admin_usage(
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_admin(x_user_id, x_user_sha_key, allow_teacher=False)
    try:
        return get_admin_usage_console(user_id=auth["user_id"], tenant_id=auth["tenant_id"])
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@app.post("/api/admin/usage")
def api_update_admin_config(
    req: AdminConfigUpdateRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_admin(x_user_id, x_user_sha_key, allow_teacher=False)
    try:
        return update_tenant_config(
            user_id=auth["user_id"],
            tenant_id=auth["tenant_id"],
            monthly_ai_budget=req.monthly_ai_budget,
            pack_id=req.pack_id,
            enabled=req.enabled,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# ---------------------------------------------------------------------------
# Standalone Tutor Engine Microservice Proxy (/api/tutor/*)
# ---------------------------------------------------------------------------
def _tutor_proxy(fn, *args, **kwargs):
    try:
        return fn(*args, **kwargs)
    except TutorEngineError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc


async def _tutor_proxy_async(fn, *args, **kwargs):
    try:
        return await asyncio.to_thread(fn, *args, **kwargs)
    except TutorEngineError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc


@app.get("/api/tutor/health")
def api_tutor_health():
    return get_tutor_engine_health()


@app.get("/api/tutor/providers")
def api_tutor_providers():
    try:
        return list_tutor_providers()
    except TutorEngineError:
        model_name = get_settings().active_llm.model_name
        return {
            "default_provider": "direct_gateway",
            "providers": [
                {
                    "id": "direct_gateway",
                    "label": f"Direct Gateway ({model_name})",
                    "available": True,
                }
            ],
        }


@app.get("/api/tutor/speech/health")
def api_tutor_speech_health():
    return _tutor_proxy(get_tutor_speech_health)


@app.post("/api/tutor/speech/transcribe")
async def api_tutor_speech_transcribe(
    audio: UploadFile = File(...),
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    _optional_auth(x_user_id, x_user_sha_key)
    raw_bytes = await audio.read()
    return await _tutor_proxy_async(
        tutor_engine_transcribe,
        raw_bytes,
        audio.filename or "speech.wav",
        audio.content_type or "audio/wav",
    )


@app.post("/api/tutor/speech/synthesize")
def api_tutor_speech_synthesize(
    req: TutorSynthesizeRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    _optional_auth(x_user_id, x_user_sha_key)
    return _tutor_proxy(tutor_engine_synthesize, req.text, req.speed)


@app.get("/api/tutor/audio/{audio_id}")
def api_tutor_audio(audio_id: str):
    content, media_type = _tutor_proxy(tutor_engine_fetch_audio, audio_id)
    return Response(content=content, media_type=media_type)


@app.get("/api/tutor/speaking/lessons")
def api_tutor_speaking_lessons(mode: Optional[str] = Query(default=None)):
    return _tutor_proxy(te_list_speaking_lessons, mode=mode)


@app.get("/api/tutor/speaking/lessons/{lesson_id}")
def api_tutor_speaking_lesson(lesson_id: str):
    return _tutor_proxy(te_get_speaking_lesson, lesson_id)


@app.post("/api/tutor/speaking/sessions", status_code=201)
def api_tutor_speaking_create_session(
    req: TutorSpeakingSessionCreateRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    _require_pack_if_auth(x_user_id, x_user_sha_key, ("adult_english",))
    return _tutor_proxy(te_create_speaking_session, req.lesson_id, req.ai_provider)


@app.get("/api/tutor/speaking/sessions/{session_id}")
def api_tutor_speaking_get_session(session_id: str):
    return _tutor_proxy(te_get_speaking_session, session_id)


@app.patch("/api/tutor/speaking/sessions/{session_id}")
def api_tutor_speaking_update_session(session_id: str, req: TutorSpeakingSessionUpdateRequest):
    payload: dict[str, Any] = {}
    if req.sentence_index is not None:
        payload["sentence_index"] = req.sentence_index
    if req.action is not None:
        payload["action"] = req.action
    return _tutor_proxy(te_update_speaking_session, session_id, payload)


@app.post("/api/tutor/speaking/sessions/{session_id}/repeat")
async def api_tutor_speaking_repeat(
    session_id: str,
    audio: UploadFile = File(...),
    sentence_id: Optional[str] = Form(default=None),
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    _require_pack_if_auth(x_user_id, x_user_sha_key, ("adult_english",))
    raw_bytes = await audio.read()
    return await _tutor_proxy_async(
        te_speaking_repeat,
        session_id,
        raw_bytes,
        audio.filename or "recording.wav",
        audio.content_type or "audio/wav",
        sentence_id,
    )


@app.post("/api/tutor/speaking/sessions/{session_id}/conversation")
async def api_tutor_speaking_conversation(
    session_id: str,
    message: Optional[str] = Form(default=None),
    audio: Optional[UploadFile] = File(default=None),
    hint: bool = Form(default=False),
    synthesize_reply: bool = Form(default=True),
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    _require_pack_if_auth(x_user_id, x_user_sha_key, ("adult_english",))
    raw_bytes = await audio.read() if audio is not None else None
    if raw_bytes == b"":
        raw_bytes = None
    return await _tutor_proxy_async(
        te_speaking_conversation,
        session_id,
        message=message,
        audio_bytes=raw_bytes,
        filename=audio.filename if audio else None,
        content_type=audio.content_type if audio else None,
        hint=hint,
        synthesize_reply=synthesize_reply,
    )


@app.post("/api/tutor/speaking/sessions/{session_id}/assess")
async def api_tutor_speaking_assess(
    session_id: str,
    message: Optional[str] = Form(default=None),
    audio: Optional[UploadFile] = File(default=None),
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    _require_pack_if_auth(x_user_id, x_user_sha_key, ("adult_english",))
    raw_bytes = await audio.read() if audio is not None else None
    if raw_bytes == b"":
        raw_bytes = None
    return await _tutor_proxy_async(
        te_assess_speaking,
        session_id,
        message=message,
        audio_bytes=raw_bytes,
        filename=audio.filename if audio else None,
        content_type=audio.content_type if audio else None,
    )


@app.delete("/api/tutor/speaking/sessions/{session_id}", status_code=204)
def api_tutor_speaking_delete_session(session_id: str):
    _tutor_proxy(te_delete_speaking_session, session_id)
    return Response(status_code=204)


# ---------------------------------------------------------------------------
# DB-Backed Coding Tutor, Interview Prep & General Coach Chatbots (Tutor Engine)
# ---------------------------------------------------------------------------
async def _tutor_chat_call(fn, *args, **kwargs):
    try:
        return await asyncio.to_thread(fn, *args, **kwargs)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except TutorItemNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except RateLimitExceededError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except TutorEngineError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc


@app.post("/api/tutor/coding/sessions", status_code=201)
async def api_tutor_coding_create_session(
    req: TutorCodingSessionCreateRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_pack_if_auth(x_user_id, x_user_sha_key, ("placement_engineering",))
    return await _tutor_chat_call(
        start_coding_tutor_session,
        problem_id=req.problem_id,
        user_id=auth["user_id"] if auth else None,
        ai_provider=req.ai_provider,
    )


@app.post("/api/tutor/coding/sessions/{session_id}/chat")
async def api_tutor_coding_chat(
    session_id: str,
    req: TutorCodingChatRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_pack_if_auth(x_user_id, x_user_sha_key, ("placement_engineering",))
    return await _tutor_chat_call(
        send_coding_tutor_message,
        session_id=session_id,
        problem_id=req.problem_id,
        message=req.message,
        language=req.language,
        user_code=req.user_code,
        include_code=req.include_code,
        user_id=auth["user_id"] if auth else None,
        tenant_id=auth["tenant_id"] if auth else DEFAULT_TENANT_ID,
        ai_provider=req.ai_provider,
    )


@app.post("/api/tutor/coding/sessions/{session_id}/clear")
async def api_tutor_coding_clear(
    session_id: str,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    _optional_auth(x_user_id, x_user_sha_key)
    return await _tutor_chat_call(clear_tutor_chat_session, session_id)


@app.delete("/api/tutor/coding/sessions/{session_id}", status_code=204)
async def api_tutor_coding_delete(
    session_id: str,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    _optional_auth(x_user_id, x_user_sha_key)
    await _tutor_chat_call(delete_tutor_chat_session, session_id)
    return Response(status_code=204)


@app.post("/api/tutor/interview/sessions", status_code=201)
async def api_tutor_interview_create_session(
    req: TutorInterviewSessionCreateRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    _require_pack_if_auth(x_user_id, x_user_sha_key, ("placement_engineering",))
    return await _tutor_chat_call(
        start_interview_tutor_session,
        question_id=req.question_id,
        ai_provider=req.ai_provider,
    )


@app.patch("/api/tutor/interview/sessions/{session_id}/question")
async def api_tutor_interview_switch_question(
    session_id: str,
    req: TutorInterviewSwitchQuestionRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    _require_pack_if_auth(x_user_id, x_user_sha_key, ("placement_engineering",))
    return await _tutor_chat_call(
        switch_interview_tutor_question,
        session_id=session_id,
        question_id=req.question_id,
    )


@app.post("/api/tutor/interview/sessions/{session_id}/chat")
async def api_tutor_interview_chat(
    session_id: str,
    req: TutorInterviewChatRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_pack_if_auth(x_user_id, x_user_sha_key, ("placement_engineering",))
    return await _tutor_chat_call(
        send_interview_tutor_message,
        session_id=session_id,
        question_id=req.question_id,
        message=req.message,
        user_id=auth["user_id"] if auth else None,
        tenant_id=auth["tenant_id"] if auth else DEFAULT_TENANT_ID,
        ai_provider=req.ai_provider,
    )


@app.post("/api/tutor/interview/sessions/{session_id}/clear")
async def api_tutor_interview_clear(
    session_id: str,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    _optional_auth(x_user_id, x_user_sha_key)
    return await _tutor_chat_call(clear_tutor_chat_session, session_id)


@app.delete("/api/tutor/interview/sessions/{session_id}", status_code=204)
async def api_tutor_interview_delete(
    session_id: str,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    _optional_auth(x_user_id, x_user_sha_key)
    await _tutor_chat_call(delete_tutor_chat_session, session_id)
    return Response(status_code=204)


@app.post("/api/tutor/coach/sessions", status_code=201)
async def api_tutor_coach_create_session(
    req: TutorCoachSessionCreateRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _optional_auth(x_user_id, x_user_sha_key)
    target_pack = normalize_pack_id(req.pack_id) if req.pack_id else (auth["active_pack"] if auth else "placement_engineering")
    if auth and auth.get("active_pack") != target_pack:
        raise HTTPException(
            status_code=403,
            detail=f"Current active package '{auth.get('active_pack')}' does not permit starting a session for '{target_pack}'.",
        )
    return await _tutor_chat_call(
        start_general_coach_session,
        pack_id=req.pack_id or target_pack,
        user_id=auth["user_id"] if auth else None,
        ai_provider=req.ai_provider,
    )


@app.patch("/api/tutor/coach/sessions/{session_id}/pack")
async def api_tutor_coach_switch_pack(
    session_id: str,
    req: TutorCoachPackSwitchRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _optional_auth(x_user_id, x_user_sha_key)
    clean_req_pack = normalize_pack_id(req.pack_id)
    if auth and auth.get("active_pack") != clean_req_pack:
        raise HTTPException(
            status_code=403,
            detail=f"Current active package '{auth.get('active_pack')}' does not permit switching to '{req.pack_id}'.",
        )
    return await _tutor_chat_call(
        switch_general_coach_pack,
        session_id=session_id,
        pack_id=req.pack_id,
        user_id=auth["user_id"] if auth else None,
    )


@app.post("/api/tutor/coach/sessions/{session_id}/chat")
async def api_tutor_coach_chat(
    session_id: str,
    req: TutorCoachChatRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _optional_auth(x_user_id, x_user_sha_key)
    target_pack = req.pack_id or (auth["active_pack"] if auth else None)
    if auth and req.pack_id and normalize_pack_id(req.pack_id) != auth.get("active_pack"):
        raise HTTPException(
            status_code=403,
            detail=f"Current active package '{auth.get('active_pack')}' does not match '{req.pack_id}'.",
        )
    return await _tutor_chat_call(
        send_general_coach_message,
        session_id=session_id,
        pack_id=target_pack,
        message=req.message,
        user_id=auth["user_id"] if auth else None,
        tenant_id=auth["tenant_id"] if auth else DEFAULT_TENANT_ID,
        extra_context=req.extra_context,
        ai_provider=req.ai_provider,
    )


@app.post("/api/tutor/coach/sessions/{session_id}/clear")
async def api_tutor_coach_clear(
    session_id: str,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    _optional_auth(x_user_id, x_user_sha_key)
    return await _tutor_chat_call(clear_tutor_chat_session, session_id)


@app.delete("/api/tutor/coach/sessions/{session_id}", status_code=204)
async def api_tutor_coach_delete(
    session_id: str,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    _optional_auth(x_user_id, x_user_sha_key)
    await _tutor_chat_call(delete_tutor_chat_session, session_id)
    return Response(status_code=204)
