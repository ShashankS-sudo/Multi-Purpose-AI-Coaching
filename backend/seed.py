import os
import json
import re
import uuid
from pathlib import Path
import psycopg
from psycopg.types.json import Jsonb
import dns.resolver
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"
SCHEMA_PATH = BASE_DIR / "schema.sql"
SEED_DATA_DIR = BASE_DIR / "seed_data"
AUDIO_CACHE_DIR = BASE_DIR / "audio_cache"
TEST_UUID_NS = uuid.UUID("c3d4e5f6-a7b8-4901-cdef-3456789012cd")

load_dotenv(ENV_PATH)
raw_db_url = os.getenv("DATABASE_URL") or os.getenv("DATABASE_URL_DIRECT")

if not raw_db_url:
    raise ValueError("DATABASE_URL or DATABASE_URL_DIRECT must be provided in backend/.env")

def get_connection():
    """Establish connection to Neon DB with DNS resolution fallback."""
    from services.db import open_direct_connection
    return open_direct_connection(tenant_id="__system__")


def ingest_pack_and_taxonomy(cur, default_tenant_id: str, pack_json_name: str):
    with open(SEED_DATA_DIR / pack_json_name, "r", encoding="utf-8") as f:
        pack_data = json.load(f)

    pack = pack_data["pack"]
    cur.execute("""
        INSERT INTO packs (pack_id, display_name)
        VALUES (%s, %s)
        ON CONFLICT (pack_id) DO UPDATE SET display_name = EXCLUDED.display_name;
    """, (pack["pack_id"], pack["display_name"]))

    pv = pack_data["pack_version"]
    cur.execute("""
        INSERT INTO pack_versions (pack_id, version, manifest, status)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (pack_id, version) DO UPDATE SET manifest = EXCLUDED.manifest;
    """, (pack["pack_id"], pv["version"], Jsonb(pv["manifest"]), pv["status"]))

    cur.execute("""
        INSERT INTO tenant_packs (tenant_id, pack_id, pinned_version, enabled)
        VALUES (%s, %s, %s, %s)
        ON CONFLICT (tenant_id, pack_id) DO NOTHING;
    """, (default_tenant_id, pack["pack_id"], pv["version"], True))

    node_rows = [
        (n["id"], pack["pack_id"], n["parent_id"], n["name"], Jsonb(n["translations"]))
        for n in pack_data["taxonomy_nodes"]
    ]
    cur.executemany("""
        INSERT INTO taxonomy_nodes (id, pack_id, parent_id, name, translations)
        VALUES (%s, %s, %s, %s, %s)
        ON CONFLICT (id) DO UPDATE SET
            name = EXCLUDED.name,
            translations = EXCLUDED.translations;
    """, node_rows)


def run_migration_and_seed():
    print("Connecting to Neon PostgreSQL...", flush=True)
    conn = get_connection()
    with conn:
        cur = conn.cursor()

        # 1. Execute schema.sql and ensure columns
        print("Executing schema.sql...", flush=True)
        with open(SCHEMA_PATH, "r", encoding="utf-8") as f:
            cur.execute(f.read())
        cur.execute("ALTER TABLE coding_problems ADD COLUMN IF NOT EXISTS solution_code JSONB DEFAULT '{}';")
        cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS user_sha_key VARCHAR(128) NOT NULL DEFAULT '';")
        cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS is_verified BOOLEAN DEFAULT FALSE;")
        cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS otp_hash VARCHAR(128);")
        cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS otp_expires_at TIMESTAMPTZ;")
        cur.execute("ALTER TABLE lessons ADD COLUMN IF NOT EXISTS title TEXT;")
        cur.execute("ALTER TABLE lessons ADD COLUMN IF NOT EXISTS try_it_code JSONB DEFAULT '{}';")
        cur.execute("ALTER TABLE lessons ADD COLUMN IF NOT EXISTS check_questions JSONB DEFAULT '[]';")
        cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS state VARCHAR(100);")
        cur.execute("ALTER TABLE users ADD COLUMN IF NOT EXISTS learning_mode VARCHAR(30) DEFAULT 'direct_english';")
        cur.execute("ALTER TABLE users ALTER COLUMN language TYPE VARCHAR(20);")
        cur.execute("ALTER TABLE audio_assets ALTER COLUMN language TYPE VARCHAR(20);")
        cur.execute("ALTER TABLE conversation_turns ALTER COLUMN language TYPE VARCHAR(20);")
        cur.execute("ALTER TABLE cs_fundamentals_questions DROP CONSTRAINT IF EXISTS cs_fundamentals_questions_subject_check;")
        cur.execute("ALTER TABLE cs_fundamentals_questions ALTER COLUMN subject TYPE VARCHAR(80);")

        # 2. Default Initial Tenant
        default_tenant_id = "00000000-0000-0000-0000-000000000001"
        cur.execute("""
            INSERT INTO tenants (id, name, type, settings)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (id) DO NOTHING;
        """, (
            default_tenant_id,
            "Vidhwan Labs Demonstration Workspace",
            "college",
            Jsonb({"monthly_ai_budget": 50.0, "languages": ["en", "hi", "kn"]})
        ))

        # 3. Packs & Taxonomy Nodes (Placement + School Revision + Adult English)
        ingest_pack_and_taxonomy(cur, default_tenant_id, "placement_pack.json")
        if (SEED_DATA_DIR / "school_pack.json").exists():
            ingest_pack_and_taxonomy(cur, default_tenant_id, "school_pack.json")
        if (SEED_DATA_DIR / "english_pack.json").exists():
            ingest_pack_and_taxonomy(cur, default_tenant_id, "english_pack.json")

        # 4. Batch Ingest Exact 300 Verified Placement Aptitude MCQs ONLY into questions
        cur.execute("DELETE FROM questions WHERE id::text LIKE '11111111-0000-0000-0000-%' OR node_id LIKE 'eng_%';")
        q_rows, k_rows = [], []

        with open(SEED_DATA_DIR / "aptitude_300.json", "r", encoding="utf-8") as f:
            for item in json.load(f):
                q_rows.append((
                    item["id"], item["node_id"], item["difficulty"], item["language"],
                    item["stem"], Jsonb(item["options"]), item["verified_by"]
                ))
                k_rows.append((item["id"], item["correct_option"], item["explanation"]))

        english_bundle_path = SEED_DATA_DIR / "english_bundle.json"
        english_bundle = None
        if english_bundle_path.exists():
            with open(english_bundle_path, "r", encoding="utf-8") as f:
                english_bundle = json.load(f)

        cur.executemany("""
            INSERT INTO questions (id, node_id, difficulty, language, stem, options, verified_by)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (id) DO UPDATE SET
                node_id = EXCLUDED.node_id,
                difficulty = EXCLUDED.difficulty,
                stem = EXCLUDED.stem,
                options = EXCLUDED.options,
                verified_by = EXCLUDED.verified_by;
        """, q_rows)

        cur.executemany("""
            INSERT INTO question_answer_keys (question_id, correct_option, explanation)
            VALUES (%s, %s, %s)
            ON CONFLICT (question_id) DO UPDATE SET
                correct_option = EXCLUDED.correct_option,
                explanation = EXCLUDED.explanation;
        """, k_rows)
        print(f"Batched {len(q_rows)} verified aptitude MCQs and answer keys into questions.", flush=True)

        # 4b. Batch Ingest 200 CS Fundamentals MCQs into dedicated tables
        cs_path = SEED_DATA_DIR / "cs_fundamentals_200.json"
        if cs_path.exists():
            with open(cs_path, "r", encoding="utf-8") as f:
                cs_items = json.load(f)
            cs_rows, cs_k_rows = [], []
            for item in cs_items:
                cs_rows.append((
                    item["id"], item["node_id"], item["subject"], item["difficulty"],
                    item["language"], item["stem"], Jsonb(item["options"]), item["verified_by"],
                ))
                cs_k_rows.append((item["id"], item["correct_option"], item["explanation"]))

            cur.executemany("""
                INSERT INTO cs_fundamentals_questions (id, node_id, subject, difficulty, language, stem, options, verified_by)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET
                    node_id = EXCLUDED.node_id,
                    subject = EXCLUDED.subject,
                    difficulty = EXCLUDED.difficulty,
                    stem = EXCLUDED.stem,
                    options = EXCLUDED.options,
                    verified_by = EXCLUDED.verified_by;
            """, cs_rows)

            cur.executemany("""
                INSERT INTO cs_fundamentals_answer_keys (question_id, correct_option, explanation)
                VALUES (%s, %s, %s)
                ON CONFLICT (question_id) DO UPDATE SET
                    correct_option = EXCLUDED.correct_option,
                    explanation = EXCLUDED.explanation;
            """, cs_k_rows)
            print(f"Batched {len(cs_rows)} verified CS Fundamentals MCQs and answer keys.", flush=True)

        # 5. Batch Ingest 60 Coding Problems & Verified Test Cases
        with open(SEED_DATA_DIR / "coding_60.json", "r", encoding="utf-8") as f:
            coding_items = json.load(f)

        prob_ids = [p["id"] for p in coding_items]
        cur.execute("DELETE FROM coding_tests WHERE problem_id = ANY(%s::uuid[]);", (prob_ids,))

        prob_rows, test_rows = [], []
        for prob in coding_items:
            prob_rows.append((
                prob["id"], prob["node_id"], prob["difficulty"], prob["statement"], prob["constraints"],
                prob["time_limit_ms"], prob["memory_limit_mb"], Jsonb(prob["starter_code"]),
                Jsonb(prob.get("solution_code", {})), prob["comparison_rule"]
            ))
            for test in prob["tests"]:
                test_id = str(uuid.uuid5(TEST_UUID_NS, f"{prob['id']}-test-{test['test_order']}"))
                test_rows.append((test_id, prob["id"], test["kind"], test["input"], test["expected_output"], test["test_order"]))

        cur.executemany("""
            INSERT INTO coding_problems (
                id, node_id, difficulty, statement, constraints,
                time_limit_ms, memory_limit_mb, starter_code, solution_code, comparison_rule
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (id) DO UPDATE SET
                node_id = EXCLUDED.node_id,
                difficulty = EXCLUDED.difficulty,
                statement = EXCLUDED.statement,
                constraints = EXCLUDED.constraints,
                starter_code = EXCLUDED.starter_code,
                solution_code = EXCLUDED.solution_code;
        """, prob_rows)

        cur.executemany("""
            INSERT INTO coding_tests (id, problem_id, kind, input, expected_output, test_order)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (id) DO UPDATE SET
                kind = EXCLUDED.kind,
                input = EXCLUDED.input,
                expected_output = EXCLUDED.expected_output,
                test_order = EXCLUDED.test_order;
        """, test_rows)
        print(f"Batched {len(prob_rows)} coding problems and {len(test_rows)} test cases.", flush=True)

        # 6. Batch Ingest 8 Interview Subject Sets
        with open(SEED_DATA_DIR / "interview_8_subjects.json", "r", encoding="utf-8") as f:
            interview_items = json.load(f)

        int_rows = [
            (
                q["id"], q["subject"], q["difficulty"], q["question_text"],
                Jsonb(q["key_points"]), Jsonb(q["common_mistakes"]), Jsonb(q["rubric"])
            )
            for q in interview_items
        ]
        cur.executemany("""
            INSERT INTO interview_questions (id, subject, difficulty, question_text, key_points, common_mistakes, rubric)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (id) DO UPDATE SET
                subject = EXCLUDED.subject,
                difficulty = EXCLUDED.difficulty,
                question_text = EXCLUDED.question_text,
                key_points = EXCLUDED.key_points,
                common_mistakes = EXCLUDED.common_mistakes,
                rubric = EXCLUDED.rubric;
        """, int_rows)
        print(f"Batched {len(int_rows)} technical interview questions.", flush=True)

        # 6b. Batch Ingest Placement Pack Lesson Cards into lessons (Learn Hub)
        placement_lessons_path = SEED_DATA_DIR / "placement_lessons.json"
        if placement_lessons_path.exists():
            with open(placement_lessons_path, "r", encoding="utf-8") as f:
                pl_items = json.load(f)
            pl_rows = [
                (
                    l["id"], l["node_id"], l["level"], l["language"], l["title"],
                    l["content"], Jsonb(l.get("try_it_code", {})), Jsonb(l.get("check_questions", [])),
                )
                for l in pl_items
            ]
            cur.executemany("""
                INSERT INTO lessons (id, node_id, level, language, title, content, try_it_code, check_questions)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET
                    node_id = EXCLUDED.node_id,
                    level = EXCLUDED.level,
                    title = EXCLUDED.title,
                    content = EXCLUDED.content,
                    try_it_code = EXCLUDED.try_it_code,
                    check_questions = EXCLUDED.check_questions;
            """, pl_rows)
            print(f"Batched {len(pl_rows)} Placement Lesson Cards.", flush=True)

        # 7. Batch Ingest Adult English Pack (Lessons, Vocabulary, Listening, Role-Play, Audio Assets)
        if english_bundle:
            lesson_rows = [
                (l["id"], l["node_id"], l["level"], l["language"], l["content"])
                for l in english_bundle["lessons"]
            ]
            cur.executemany("""
                INSERT INTO lessons (id, node_id, level, language, content)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET
                    node_id = EXCLUDED.node_id,
                    level = EXCLUDED.level,
                    content = EXCLUDED.content;
            """, lesson_rows)

            vocab_rows = [
                (v["id"], v["word"], v["level"], v["node_id"], Jsonb(v["meanings"]), v["audio_path"])
                for v in english_bundle["vocabulary_items"]
            ]
            cur.executemany("""
                INSERT INTO vocabulary_items (id, word, level, node_id, meanings, audio_path)
                VALUES (%s, %s, %s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET
                    word = EXCLUDED.word,
                    level = EXCLUDED.level,
                    meanings = EXCLUDED.meanings,
                    audio_path = EXCLUDED.audio_path;
            """, vocab_rows)

            listen_rows = [
                (x["id"], x["level"], x["audio_path"], x["transcript"], Jsonb(x["check_questions"]))
                for x in english_bundle["listening_items"]
            ]
            cur.executemany("""
                INSERT INTO listening_items (id, level, audio_path, transcript, check_questions)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET
                    level = EXCLUDED.level,
                    audio_path = EXCLUDED.audio_path,
                    transcript = EXCLUDED.transcript,
                    check_questions = EXCLUDED.check_questions;
            """, listen_rows)

            rp_rows = [
                (r["id"], r["level"], r["scenario_title"], r["persona_and_scope_rules"], r["turn_limit"])
                for r in english_bundle["role_play_scenarios"]
            ]
            cur.executemany("""
                INSERT INTO role_play_scenarios (id, level, scenario_title, persona_and_scope_rules, turn_limit)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET
                    level = EXCLUDED.level,
                    scenario_title = EXCLUDED.scenario_title,
                    persona_and_scope_rules = EXCLUDED.persona_and_scope_rules,
                    turn_limit = EXCLUDED.turn_limit;
            """, rp_rows)

            audio_rows = []
            if AUDIO_CACHE_DIR.exists():
                for mp3 in AUDIO_CACHE_DIR.glob("*.mp3"):
                    audio_rows.append((mp3.stem, "en", f"audio_cache/{mp3.name}"))
            if audio_rows:
                cur.executemany("""
                    INSERT INTO audio_assets (text_hash, language, storage_path)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (text_hash) DO UPDATE SET storage_path = EXCLUDED.storage_path;
                """, audio_rows)

            diff_to_cefr = {"easy": "A1", "medium": "A2", "hard": "B1"}
            eq_rows, ek_rows = [], []
            for item in english_bundle["questions"]:
                q_kind = "proficiency_check" if item["node_id"] == "eng_proficiency" else "practice_quiz"
                cefr = diff_to_cefr.get(item["difficulty"], "A1")
                eq_rows.append((
                    item["id"], item["node_id"], cefr, q_kind,
                    item["difficulty"], item["language"], item["stem"],
                    Jsonb(item["options"]), item["verified_by"]
                ))
                ek_rows.append((item["id"], item["correct_option"], item["explanation"]))

            cur.executemany("""
                INSERT INTO english_questions (id, node_id, level, question_kind, difficulty, language, stem, options, verified_by)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET
                    node_id = EXCLUDED.node_id,
                    level = EXCLUDED.level,
                    question_kind = EXCLUDED.question_kind,
                    difficulty = EXCLUDED.difficulty,
                    stem = EXCLUDED.stem,
                    options = EXCLUDED.options,
                    verified_by = EXCLUDED.verified_by;
            """, eq_rows)

            cur.executemany("""
                INSERT INTO english_question_answer_keys (question_id, correct_option, explanation)
                VALUES (%s, %s, %s)
                ON CONFLICT (question_id) DO UPDATE SET
                    correct_option = EXCLUDED.correct_option,
                    explanation = EXCLUDED.explanation;
            """, ek_rows)

            print(
                f"Batched Adult English pack: {len(lesson_rows)} lessons, {len(vocab_rows)} vocab, "
                f"{len(listen_rows)} listening, {len(rp_rows)} role-plays, {len(eq_rows)} english_questions, {len(audio_rows)} audio assets.",
                flush=True
            )

        # 7b. Batch Ingest School Revision Pack (Pack 2: 12 Lessons + 60 Verified Questions)
        school_bundle_path = SEED_DATA_DIR / "school_bundle.json"
        if school_bundle_path.exists():
            with open(school_bundle_path, "r", encoding="utf-8") as f:
                school_bundle = json.load(f)

            s_lesson_rows = [
                (l["id"], l["node_id"], l["level"], l["language"], l["content"])
                for l in school_bundle["lessons"]
            ]
            cur.executemany("""
                INSERT INTO lessons (id, node_id, level, language, content)
                VALUES (%s, %s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET
                    node_id = EXCLUDED.node_id,
                    level = EXCLUDED.level,
                    content = EXCLUDED.content;
            """, s_lesson_rows)

            sq_rows, sk_rows = [], []
            for item in school_bundle["questions"]:
                sq_rows.append((
                    item["id"], item["node_id"], item["chapter"], item["class_level"],
                    item["board"], item["difficulty"], item["language"], item["stem"],
                    Jsonb(item["options"]), item["verified_by"]
                ))
                sk_rows.append((item["id"], item["correct_option"], item["explanation"]))

            cur.executemany("""
                INSERT INTO school_questions (id, node_id, chapter, class_level, board, difficulty, language, stem, options, verified_by)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (id) DO UPDATE SET
                    node_id = EXCLUDED.node_id,
                    chapter = EXCLUDED.chapter,
                    difficulty = EXCLUDED.difficulty,
                    stem = EXCLUDED.stem,
                    options = EXCLUDED.options,
                    verified_by = EXCLUDED.verified_by;
            """, sq_rows)

            cur.executemany("""
                INSERT INTO school_question_answer_keys (question_id, correct_option, explanation)
                VALUES (%s, %s, %s)
                ON CONFLICT (question_id) DO UPDATE SET
                    correct_option = EXCLUDED.correct_option,
                    explanation = EXCLUDED.explanation;
            """, sk_rows)
            print(f"Batched School Revision pack: {len(s_lesson_rows)} lessons, {len(sq_rows)} verified questions.", flush=True)

        # 8. Final Verification Queries
        print("\n--- Neon Database Verification ---", flush=True)
        for tbl in [
            "questions", "question_answer_keys",
            "school_questions", "school_question_answer_keys",
            "english_questions", "english_question_answer_keys",
            "lessons", "vocabulary_items", "listening_items", "role_play_scenarios", "audio_assets",
            "coding_problems", "coding_tests", "interview_questions"
        ]:
            cur.execute(f"SELECT COUNT(*) FROM {tbl};")
            print(f"  {tbl}: {cur.fetchone()[0]}")

    conn.close()
    print("\nAll data pushed and verified successfully!", flush=True)

if __name__ == "__main__":
    run_migration_and_seed()
