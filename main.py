"""FastAPI Test & Coaching Engine API."""
from __future__ import annotations

from contextlib import asynccontextmanager
import os
import sys
from pathlib import Path
from typing import Optional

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
    login_user,
    register_user,
    resend_otp,
    update_user_preferences,
    verify_otp,
    verify_user_sha_access,
)
from services.coaching_service import (
    request_coding_hint,
    review_coding_submission,
    start_interview_session,
    submit_interview_answer,
    unlock_coding_solution,
)
from services.db import get_db_connection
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

@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Auto-initialize schema and seed packs if database is fresh."""
    try:
        with get_db_connection() as conn:
            cur = conn.cursor()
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
        if (not has_school or pack_count < 3 or cs_count < 400) or os.getenv("AUTO_SEED_ON_STARTUP", "").lower() == "true":
            from seed import run_migration_and_seed
            run_migration_and_seed()
    except Exception as exc:
        print(f"[startup] DB auto-seed skipped/deferred: {exc}", flush=True)
    yield


app = FastAPI(title="Vidhwan Multi-Purpose AI Coaching API", version="2.0.0", lifespan=lifespan)

_extra_origins = [
    o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_extra_origins,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$",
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
    scenario_id: str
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


class PreferencesUpdateRequest(BaseModel):
    state: Optional[str] = None
    language: str = "en-IN"
    learning_mode: str = "direct_english"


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


class PlanItemStatusRequest(BaseModel):
    status: str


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


# ---------------------------------------------------------------------------
# Health & Stats
# ---------------------------------------------------------------------------
@app.get("/api/health")
def health():
    settings = get_settings()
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
                counts[tbl] = 0
    return {
        "status": "ok",
        "sandbox_provider": settings.sandbox.provider,
        "compilers": settings.sandbox.compilers,
        "llm": check_llm_health(),
        "sarvam": sarvam_status(),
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
):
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
    return {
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


@app.post("/api/aptitude/check")
def check_aptitude_answer(req: AptitudeCheckRequest):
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
def list_coding_problems():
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
    return {"problems": out}


@app.post("/api/coding/run")
def run_coding_submission(
    req: CodingRunRequest,
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _optional_auth(x_user_id, x_user_sha_key)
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
def list_interview_questions(subject: Optional[str] = Query(default=None)):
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
def get_english_overview():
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
        with get_db_connection() as conn:
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO audio_assets (text_hash, language, storage_path)
                VALUES (%s, %s, %s)
                ON CONFLICT (text_hash) DO UPDATE SET storage_path = EXCLUDED.storage_path;
                """,
                (res["text_hash"], res["language"], res["storage_path"]),
            )
            conn.commit()
        audio_url = "/" + res["storage_path"].replace("audio_cache/", "audio/")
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
        return sarvam_stt_audio(
            audio_bytes=audio_bytes,
            filename=file.filename or "speech.wav",
            language_code=language_code,
            translate_to_english=translate_to_english,
            tenant_id=auth["tenant_id"] if auth else DEFAULT_TENANT_ID,
            user_id=auth["user_id"] if auth else None,
            pack_id="adult_english",
        )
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
    auth = _optional_auth(x_user_id, x_user_sha_key)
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
def api_school_check(req: AptitudeCheckRequest):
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
    auth = _optional_auth(x_user_id, x_user_sha_key)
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
    daily_minutes: int = Query(default=30, ge=15, le=90),
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _require_auth(x_user_id, x_user_sha_key)
    return get_school_revision_plan(
        user_id=auth["user_id"],
        tenant_id=auth["tenant_id"],
        daily_minutes=daily_minutes,
    )


@app.get("/api/school/teacher-dashboard")
def api_school_teacher_dashboard(
    threshold: float = Query(default=60.0, ge=10.0, le=95.0),
    x_user_id: Optional[str] = Header(default=None),
    x_user_sha_key: Optional[str] = Header(default=None),
):
    auth = _optional_auth(x_user_id, x_user_sha_key)
    return get_school_teacher_dashboard(
        tenant_id=auth["tenant_id"] if auth else DEFAULT_TENANT_ID,
        threshold=threshold,
    )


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
):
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
    return {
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


@app.post("/api/cs/check")
def check_cs_answer(req: AptitudeCheckRequest):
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
    daily_minutes: int = Query(default=60, ge=20, le=180),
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
