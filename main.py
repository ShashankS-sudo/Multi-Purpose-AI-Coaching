"""FastAPI Test & Coaching Engine API."""
from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from config.loader import get_settings
from services.auth_service import (
    login_user,
    register_user,
    verify_otp,
    verify_user_sha_access,
)
from services.db import get_db_connection
from services.sandbox_service import evaluate_problem, execute_code
from services.speech_service import (
    TTS_VOICES,
    compute_cefr_level,
    evaluate_spoken_attempt,
    synthesize_speech_async,
)

app = FastAPI(title="Vidhwan Multi-Purpose AI Coaching API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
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


class SpeakingEvalRequest(BaseModel):
    expected_text: str
    transcribed_text: str


class RegisterRequest(BaseModel):
    email: str
    password: str
    name: str
    language: str = "en"
    age_band: str = "adult"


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
            "coding_problems",
            "coding_tests",
            "interview_questions",
            "english_questions",
            "lessons",
            "vocabulary_items",
            "listening_items",
            "role_play_scenarios",
        ]:
            cur.execute(f"SELECT COUNT(*) FROM {tbl};")
            counts[tbl] = cur.fetchone()[0]
    return {
        "status": "ok",
        "sandbox_provider": settings.sandbox.provider,
        "compilers": settings.sandbox.compilers,
        "tts_voices": TTS_VOICES,
        "counts": counts,
    }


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
def run_coding_submission(req: CodingRunRequest):
    try:
        if req.custom_input is not None and not req.problem_id:
            return execute_code(language=req.language, code=req.code, stdin_input=req.custom_input)
        if not req.problem_id:
            raise HTTPException(status_code=400, detail="problem_id is required when evaluating problem tests")
        if req.custom_input is not None and req.run_type == "custom":
            return execute_code(language=req.language, code=req.code, stdin_input=req.custom_input)
        return evaluate_problem(
            problem_id=req.problem_id,
            language=req.language,
            code=req.code,
            run_type=req.run_type,
        )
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

        cur.execute("SELECT id, node_id, level, content FROM lessons ORDER BY level, id;")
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
        res = await synthesize_speech_async(text=req.text, voice_id=req.voice_id, rate=req.rate)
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


@app.post("/api/english/speaking/evaluate")
def evaluate_speaking(req: SpeakingEvalRequest):
    return evaluate_spoken_attempt(
        expected_text=req.expected_text,
        transcribed_text=req.transcribed_text,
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
    if not x_user_id or not x_user_sha_key:
        raise HTTPException(status_code=401, detail="Missing X-User-Id or X-User-Sha-Key header")
    try:
        return verify_user_sha_access(user_id=x_user_id, provided_sha_key=x_user_sha_key)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
