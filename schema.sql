-- =============================================================================
-- Multi-Purpose AI Coaching Platform - PostgreSQL Schema
-- Supports multi-tenancy (T) and platform-level shared packs/content (P)
-- =============================================================================

-- gen_random_uuid() is built into PostgreSQL 13+; pgcrypto is optional (skip if contrib is not installed).
DO $$
BEGIN
    CREATE EXTENSION IF NOT EXISTS "pgcrypto";
EXCEPTION WHEN OTHERS THEN
    RAISE NOTICE 'pgcrypto extension unavailable, continuing with built-in gen_random_uuid()';
END $$;

-- =============================================================================
-- A. ACCOUNTS AND ORGANISATIONS
-- =============================================================================

CREATE TABLE IF NOT EXISTS tenants (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    type VARCHAR(50) NOT NULL CHECK (type IN ('college', 'school', 'ngo', 'company', 'personal')),
    settings JSONB DEFAULT '{"monthly_ai_budget": 50.0, "languages": ["en"]}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    name TEXT NOT NULL,
    language VARCHAR(20) DEFAULT 'en-IN',
    state VARCHAR(100),
    learning_mode VARCHAR(30) DEFAULT 'direct_english',
    age_band VARCHAR(20),
    pin_hash TEXT,
    user_sha_key VARCHAR(128) NOT NULL,
    is_verified BOOLEAN DEFAULT FALSE,
    otp_hash VARCHAR(128),
    otp_expires_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS memberships (
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    role VARCHAR(50) NOT NULL CHECK (role IN ('learner', 'coach', 'tenant_admin', 'platform_admin')),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (user_id, tenant_id, role)
);

CREATE TABLE IF NOT EXISTS cohorts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS cohort_members (
    cohort_id UUID NOT NULL REFERENCES cohorts(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    joined_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (cohort_id, user_id)
);

CREATE TABLE IF NOT EXISTS cohort_coaches (
    cohort_id UUID NOT NULL REFERENCES cohorts(id) ON DELETE CASCADE,
    coach_user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    assigned_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (cohort_id, coach_user_id)
);

CREATE TABLE IF NOT EXISTS consents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    pack_id VARCHAR(100) NOT NULL,
    consent_type VARCHAR(100) NOT NULL,
    version VARCHAR(50) NOT NULL,
    granted_at TIMESTAMPTZ DEFAULT NOW(),
    granted_by_guardian BOOLEAN DEFAULT FALSE,
    revoked_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS deletion_requests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    requested_at TIMESTAMPTZ DEFAULT NOW(),
    completed_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID REFERENCES tenants(id) ON DELETE SET NULL,
    actor_id UUID,
    action TEXT NOT NULL,
    target TEXT,
    details JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- =============================================================================
-- B. PACKS AND SHARED CONTENT (Platform-level P, with tenant_packs T)
-- =============================================================================

CREATE TABLE IF NOT EXISTS packs (
    pack_id VARCHAR(100) PRIMARY KEY,
    display_name TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS pack_versions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    pack_id VARCHAR(100) NOT NULL REFERENCES packs(pack_id) ON DELETE CASCADE,
    version VARCHAR(50) NOT NULL,
    manifest JSONB NOT NULL,
    content_hash VARCHAR(128),
    status VARCHAR(20) DEFAULT 'published' CHECK (status IN ('draft', 'published', 'archived')),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (pack_id, version)
);

CREATE TABLE IF NOT EXISTS tenant_packs (
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    pack_id VARCHAR(100) NOT NULL REFERENCES packs(pack_id) ON DELETE CASCADE,
    pinned_version VARCHAR(50) NOT NULL,
    enabled BOOLEAN DEFAULT TRUE,
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (tenant_id, pack_id)
);

CREATE TABLE IF NOT EXISTS taxonomy_nodes (
    id VARCHAR(100) PRIMARY KEY,
    pack_id VARCHAR(100) NOT NULL REFERENCES packs(pack_id) ON DELETE CASCADE,
    parent_id VARCHAR(100) REFERENCES taxonomy_nodes(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    translations JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS translations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    pack_id VARCHAR(100) NOT NULL,
    pack_version VARCHAR(50) NOT NULL,
    key TEXT NOT NULL,
    language VARCHAR(10) NOT NULL,
    text TEXT NOT NULL,
    UNIQUE (pack_id, pack_version, key, language)
);

CREATE TABLE IF NOT EXISTS prompt_templates (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    pack_id VARCHAR(100) NOT NULL,
    pack_version VARCHAR(50) NOT NULL,
    task VARCHAR(100) NOT NULL,
    prompt_version VARCHAR(50) NOT NULL,
    template_text TEXT NOT NULL,
    UNIQUE (pack_id, pack_version, task, prompt_version)
);

-- Aptitude & Objective Questions
CREATE TABLE IF NOT EXISTS questions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    node_id VARCHAR(100) NOT NULL REFERENCES taxonomy_nodes(id) ON DELETE CASCADE,
    difficulty VARCHAR(20) NOT NULL CHECK (difficulty IN ('easy', 'medium', 'hard')),
    language VARCHAR(10) DEFAULT 'en',
    stem TEXT NOT NULL,
    options JSONB NOT NULL,
    verified_by TEXT,
    verified_at TIMESTAMPTZ DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Backend-only Answer Keys & Explanations (Never served directly to student client)
CREATE TABLE IF NOT EXISTS question_answer_keys (
    question_id UUID PRIMARY KEY REFERENCES questions(id) ON DELETE CASCADE,
    correct_option VARCHAR(10) NOT NULL,
    explanation TEXT NOT NULL
);

-- Coding Problems & Judge0 Test Cases
CREATE TABLE IF NOT EXISTS coding_problems (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    node_id VARCHAR(100) NOT NULL REFERENCES taxonomy_nodes(id) ON DELETE CASCADE,
    difficulty VARCHAR(20) NOT NULL CHECK (difficulty IN ('easy', 'medium', 'hard')),
    statement TEXT NOT NULL,
    constraints TEXT,
    time_limit_ms INTEGER DEFAULT 1000,
    memory_limit_mb INTEGER DEFAULT 256,
    starter_code JSONB DEFAULT '{}',
    solution_code JSONB DEFAULT '{}',
    comparison_rule VARCHAR(50) DEFAULT 'exact_match',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS coding_tests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    problem_id UUID NOT NULL REFERENCES coding_problems(id) ON DELETE CASCADE,
    kind VARCHAR(20) NOT NULL CHECK (kind IN ('sample', 'hidden')),
    input TEXT NOT NULL,
    expected_output TEXT NOT NULL,
    test_order INTEGER DEFAULT 1
);

-- Technical Interview Coach
CREATE TABLE IF NOT EXISTS interview_questions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    subject VARCHAR(100) NOT NULL,
    difficulty VARCHAR(20) NOT NULL CHECK (difficulty IN ('easy', 'medium', 'hard')),
    question_text TEXT NOT NULL,
    key_points JSONB DEFAULT '[]',
    common_mistakes JSONB DEFAULT '[]',
    rubric JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Lessons, Vocabulary & Role-play
CREATE TABLE IF NOT EXISTS lessons (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    node_id VARCHAR(100) REFERENCES taxonomy_nodes(id) ON DELETE CASCADE,
    level VARCHAR(20),
    language VARCHAR(10) DEFAULT 'en',
    title TEXT,
    content TEXT NOT NULL,
    try_it_code JSONB DEFAULT '{}',
    check_questions JSONB DEFAULT '[]',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Idempotent upgrades for databases created before Learn Hub columns existed
ALTER TABLE lessons ADD COLUMN IF NOT EXISTS title TEXT;
ALTER TABLE lessons ADD COLUMN IF NOT EXISTS try_it_code JSONB DEFAULT '{}';
ALTER TABLE lessons ADD COLUMN IF NOT EXISTS check_questions JSONB DEFAULT '[]';

CREATE TABLE IF NOT EXISTS vocabulary_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    word VARCHAR(100) NOT NULL,
    level VARCHAR(20),
    node_id VARCHAR(100) REFERENCES taxonomy_nodes(id) ON DELETE CASCADE,
    meanings JSONB DEFAULT '{}',
    audio_path TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS listening_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    level VARCHAR(20),
    audio_path TEXT,
    transcript TEXT,
    check_questions JSONB DEFAULT '[]',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS role_play_scenarios (
    id VARCHAR(100) PRIMARY KEY,
    level VARCHAR(20),
    scenario_title TEXT NOT NULL,
    persona_and_scope_rules TEXT NOT NULL,
    turn_limit INTEGER DEFAULT 10,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- English Proficiency Placement Check & Practice Quiz Questions (Isolated from Aptitude questions)
CREATE TABLE IF NOT EXISTS english_questions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    node_id VARCHAR(100) NOT NULL REFERENCES taxonomy_nodes(id) ON DELETE CASCADE,
    level VARCHAR(10) NOT NULL CHECK (level IN ('A1', 'A2', 'B1')),
    question_kind VARCHAR(30) NOT NULL CHECK (question_kind IN ('proficiency_check', 'practice_quiz')),
    difficulty VARCHAR(20) NOT NULL CHECK (difficulty IN ('easy', 'medium', 'hard')),
    language VARCHAR(10) DEFAULT 'en',
    stem TEXT NOT NULL,
    options JSONB NOT NULL,
    verified_by TEXT,
    verified_at TIMESTAMPTZ DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS english_question_answer_keys (
    question_id UUID PRIMARY KEY REFERENCES english_questions(id) ON DELETE CASCADE,
    correct_option VARCHAR(10) NOT NULL,
    explanation TEXT NOT NULL
);

-- Computer Science Fundamentals Questions (Separate from Aptitude questions)
CREATE TABLE IF NOT EXISTS cs_fundamentals_questions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    node_id VARCHAR(100) NOT NULL REFERENCES taxonomy_nodes(id) ON DELETE CASCADE,
    subject VARCHAR(80) NOT NULL,
    difficulty VARCHAR(20) NOT NULL CHECK (difficulty IN ('easy', 'medium', 'hard')),
    language VARCHAR(10) DEFAULT 'en',
    stem TEXT NOT NULL,
    options JSONB NOT NULL,
    verified_by TEXT,
    verified_at TIMESTAMPTZ DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS cs_fundamentals_answer_keys (
    question_id UUID PRIMARY KEY REFERENCES cs_fundamentals_questions(id) ON DELETE CASCADE,
    correct_option VARCHAR(10) NOT NULL,
    explanation TEXT NOT NULL
);

-- School Revision Pack Questions (Pack 2: Minor-Safe CBSE Class 9-10)
CREATE TABLE IF NOT EXISTS school_questions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    node_id VARCHAR(100) NOT NULL REFERENCES taxonomy_nodes(id) ON DELETE CASCADE,
    chapter VARCHAR(120) NOT NULL,
    class_level VARCHAR(20) DEFAULT 'Class 10',
    board VARCHAR(30) DEFAULT 'CBSE',
    difficulty VARCHAR(20) NOT NULL CHECK (difficulty IN ('easy', 'medium', 'hard')),
    language VARCHAR(20) DEFAULT 'en',
    stem TEXT NOT NULL,
    options JSONB NOT NULL,
    verified_by TEXT,
    verified_at TIMESTAMPTZ DEFAULT NOW(),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS school_question_answer_keys (
    question_id UUID PRIMARY KEY REFERENCES school_questions(id) ON DELETE CASCADE,
    correct_option VARCHAR(10) NOT NULL,
    explanation TEXT NOT NULL
);

-- =============================================================================
-- C. LEARNER PROFILE AND PROGRESS (All T)
-- =============================================================================

CREATE TABLE IF NOT EXISTS learner_profiles (
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    pack_id VARCHAR(100) NOT NULL REFERENCES packs(pack_id) ON DELETE CASCADE,
    pinned_version VARCHAR(50) NOT NULL,
    goal VARCHAR(100),
    daily_minutes INTEGER DEFAULT 30,
    language VARCHAR(10) DEFAULT 'en',
    pack_specific_extras JSONB DEFAULT '{}',
    starting_level VARCHAR(20),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (user_id, pack_id)
);

CREATE TABLE IF NOT EXISTS practice_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    pack_id VARCHAR(100) NOT NULL REFERENCES packs(pack_id) ON DELETE CASCADE,
    mode VARCHAR(50) NOT NULL CHECK (mode IN ('practice', 'mock_test', 'placement_check')),
    node_id VARCHAR(100) REFERENCES taxonomy_nodes(id) ON DELETE SET NULL,
    started_at TIMESTAMPTZ DEFAULT NOW(),
    deadline TIMESTAMPTZ,
    finished_at TIMESTAMPTZ,
    status VARCHAR(20) DEFAULT 'in_progress' CHECK (status IN ('in_progress', 'completed', 'abandoned')),
    question_order JSONB DEFAULT '[]',
    shuffle_seed INTEGER
);

CREATE TABLE IF NOT EXISTS attempts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    session_id UUID REFERENCES practice_sessions(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    question_id UUID NOT NULL REFERENCES questions(id) ON DELETE CASCADE,
    node_id VARCHAR(100) REFERENCES taxonomy_nodes(id) ON DELETE CASCADE,
    chosen_option VARCHAR(10),
    is_correct BOOLEAN NOT NULL,
    difficulty VARCHAR(20),
    time_taken_seconds NUMERIC(8,2),
    idempotency_key VARCHAR(100) UNIQUE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS cs_attempts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    session_id UUID REFERENCES practice_sessions(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    question_id UUID NOT NULL REFERENCES cs_fundamentals_questions(id) ON DELETE CASCADE,
    node_id VARCHAR(100) REFERENCES taxonomy_nodes(id) ON DELETE CASCADE,
    chosen_option VARCHAR(10),
    is_correct BOOLEAN NOT NULL,
    difficulty VARCHAR(20),
    time_taken_seconds NUMERIC(8,2),
    idempotency_key VARCHAR(100) UNIQUE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS school_attempts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    session_id UUID REFERENCES practice_sessions(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    question_id UUID NOT NULL REFERENCES school_questions(id) ON DELETE CASCADE,
    node_id VARCHAR(100) REFERENCES taxonomy_nodes(id) ON DELETE CASCADE,
    chosen_option VARCHAR(10),
    is_correct BOOLEAN NOT NULL,
    difficulty VARCHAR(20),
    time_taken_seconds NUMERIC(8,2),
    idempotency_key VARCHAR(100) UNIQUE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS mastery (
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    pack_id VARCHAR(100) NOT NULL REFERENCES packs(pack_id) ON DELETE CASCADE,
    node_id VARCHAR(100) NOT NULL REFERENCES taxonomy_nodes(id) ON DELETE CASCADE,
    mastery NUMERIC(5,2) DEFAULT 0.0,
    confidence VARCHAR(20) DEFAULT 'low' CHECK (confidence IN ('low', 'medium', 'high')),
    attempts INTEGER DEFAULT 0,
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (user_id, node_id)
);

CREATE TABLE IF NOT EXISTS mastery_snapshots (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    node_id VARCHAR(100) NOT NULL REFERENCES taxonomy_nodes(id) ON DELETE CASCADE,
    snapshot_date DATE NOT NULL,
    mastery NUMERIC(5,2) NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS score_snapshots (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    pack_id VARCHAR(100) NOT NULL REFERENCES packs(pack_id) ON DELETE CASCADE,
    snapshot_date DATE NOT NULL,
    readiness_score NUMERIC(5,2),
    explanation TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS assessment_reports (
    session_id UUID PRIMARY KEY REFERENCES practice_sessions(id) ON DELETE CASCADE,
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    strong_areas JSONB DEFAULT '[]',
    weak_areas JSONB DEFAULT '[]',
    evidence_json JSONB DEFAULT '{}',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS plans (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    plan_date DATE NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (user_id, plan_date)
);

CREATE TABLE IF NOT EXISTS plan_items (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    plan_id UUID NOT NULL REFERENCES plans(id) ON DELETE CASCADE,
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    activity_type VARCHAR(50) NOT NULL,
    node_id VARCHAR(100) REFERENCES taxonomy_nodes(id) ON DELETE SET NULL,
    estimated_minutes INTEGER NOT NULL,
    status VARCHAR(20) DEFAULT 'pending' CHECK (status IN ('pending', 'completed', 'skipped', 'failed')),
    reason TEXT,
    carried_from UUID REFERENCES plan_items(id) ON DELETE SET NULL,
    completed_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS srs_cards (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    vocabulary_item_id UUID NOT NULL REFERENCES vocabulary_items(id) ON DELETE CASCADE,
    interval_days INTEGER DEFAULT 1,
    due_date DATE NOT NULL,
    repetitions INTEGER DEFAULT 0,
    ease_factor NUMERIC(4,2) DEFAULT 2.50,
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

-- =============================================================================
-- D. CODING COACH (All T)
-- =============================================================================

CREATE TABLE IF NOT EXISTS code_submissions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    problem_id UUID NOT NULL REFERENCES coding_problems(id) ON DELETE CASCADE,
    language VARCHAR(50) NOT NULL,
    code TEXT NOT NULL,
    run_type VARCHAR(20) NOT NULL CHECK (run_type IN ('sample', 'submit')),
    status VARCHAR(50) NOT NULL,
    tests_passed INTEGER DEFAULT 0,
    tests_total INTEGER DEFAULT 0,
    runtime_ms INTEGER,
    memory_kb INTEGER,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS submission_test_results (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    submission_id UUID NOT NULL REFERENCES code_submissions(id) ON DELETE CASCADE,
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    test_id UUID NOT NULL REFERENCES coding_tests(id) ON DELETE CASCADE,
    status VARCHAR(50) NOT NULL,
    runtime_ms INTEGER,
    memory_kb INTEGER
);

CREATE TABLE IF NOT EXISTS hints_given (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    problem_id UUID NOT NULL REFERENCES coding_problems(id) ON DELETE CASCADE,
    hint_level INTEGER CHECK (hint_level BETWEEN 1 AND 3),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS solution_reveals (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    problem_id UUID NOT NULL REFERENCES coding_problems(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- =============================================================================
-- E. CONVERSATIONS: INTERVIEW COACH AND ROLE PLAY (All T)
-- =============================================================================

CREATE TABLE IF NOT EXISTS conversation_sessions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    activity_type VARCHAR(50) NOT NULL CHECK (activity_type IN ('technical_interview', 'role_play', 'ai_tutor')),
    subject_or_scenario_id VARCHAR(100) NOT NULL,
    difficulty VARCHAR(20),
    state VARCHAR(50) DEFAULT 'active',
    current_index INTEGER DEFAULT 0,
    follow_up_used BOOLEAN DEFAULT FALSE,
    started_at TIMESTAMPTZ DEFAULT NOW(),
    finished_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS conversation_turns (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id UUID NOT NULL REFERENCES conversation_sessions(id) ON DELETE CASCADE,
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    turn_number INTEGER NOT NULL,
    kind VARCHAR(20) NOT NULL CHECK (kind IN ('question', 'follow_up', 'reply')),
    learner_text TEXT,
    ai_text TEXT,
    scores JSONB DEFAULT '{}',
    evaluation_status VARCHAR(20) DEFAULT 'unevaluated',
    language VARCHAR(20) DEFAULT 'en',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS session_reports (
    session_id UUID PRIMARY KEY REFERENCES conversation_sessions(id) ON DELETE CASCADE,
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    strengths JSONB DEFAULT '[]',
    gaps JSONB DEFAULT '[]',
    revision_topics JSONB DEFAULT '[]',
    summary TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- =============================================================================
-- F. RESUME REVIEW (All T)
-- =============================================================================

CREATE TABLE IF NOT EXISTS documents (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    storage_path TEXT NOT NULL,
    file_type VARCHAR(50) NOT NULL,
    file_size_bytes INTEGER NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    expires_at TIMESTAMPTZ,
    deleted_at TIMESTAMPTZ
);

CREATE TABLE IF NOT EXISTS document_reviews (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    document_id UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    analysis_json JSONB NOT NULL,
    optional_job_description TEXT,
    model VARCHAR(100),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- =============================================================================
-- G. AI GATEWAY, SPEECH AND USAGE (P & T)
-- =============================================================================

CREATE TABLE IF NOT EXISTS ai_usage_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    pack_id VARCHAR(100),
    feature VARCHAR(100) NOT NULL,
    model VARCHAR(100) NOT NULL,
    input_tokens INTEGER DEFAULT 0,
    output_tokens INTEGER DEFAULT 0,
    cost NUMERIC(10,6) DEFAULT 0,
    cached BOOLEAN DEFAULT FALSE,
    status VARCHAR(20) DEFAULT 'success',
    latency_ms INTEGER,
    pseudonymised_learner_id VARCHAR(64),
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS ai_cache (
    cache_key VARCHAR(128) PRIMARY KEY,
    task VARCHAR(100) NOT NULL,
    prompt_version VARCHAR(50) NOT NULL,
    cache_value JSONB NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    hit_count INTEGER DEFAULT 1
);

CREATE TABLE IF NOT EXISTS ai_limit_counters (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    scope VARCHAR(20) NOT NULL CHECK (scope IN ('learner', 'tenant')),
    subject_id VARCHAR(100) NOT NULL,
    feature VARCHAR(100) NOT NULL,
    period_key VARCHAR(50) NOT NULL,
    count INTEGER DEFAULT 0,
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (tenant_id, scope, subject_id, feature, period_key)
);

CREATE TABLE IF NOT EXISTS speech_usage_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    pack_id VARCHAR(100),
    speech_type VARCHAR(50) NOT NULL CHECK (speech_type IN ('tts', 'stt')),
    seconds NUMERIC(8,2) NOT NULL,
    cost NUMERIC(10,6) DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS audio_assets (
    text_hash VARCHAR(64) PRIMARY KEY,
    language VARCHAR(20) NOT NULL,
    storage_path TEXT NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- =============================================================================
-- H. PILOT MEASUREMENT AND EVALUATION (All T)
-- =============================================================================

CREATE TABLE IF NOT EXISTS feedback_responses (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    pack_id VARCHAR(100) NOT NULL,
    feedback_kind VARCHAR(50) NOT NULL CHECK (feedback_kind IN ('confidence_before', 'confidence_after', 'satisfaction', 'ai_answer_rating')),
    score INTEGER CHECK (score BETWEEN 1 AND 5),
    comment TEXT,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- =============================================================================
-- PERFORMANCE INDEXES (Tenant isolation, Node querying, Session lookup)
-- =============================================================================

CREATE INDEX IF NOT EXISTS idx_questions_node ON questions(node_id);
CREATE INDEX IF NOT EXISTS idx_english_questions_node ON english_questions(node_id);
CREATE INDEX IF NOT EXISTS idx_english_questions_kind ON english_questions(question_kind, level);
CREATE INDEX IF NOT EXISTS idx_cs_questions_node ON cs_fundamentals_questions(node_id);
CREATE INDEX IF NOT EXISTS idx_cs_attempts_tenant_user ON cs_attempts(tenant_id, user_id);
CREATE INDEX IF NOT EXISTS idx_school_questions_node ON school_questions(node_id);
CREATE INDEX IF NOT EXISTS idx_school_attempts_tenant_user ON school_attempts(tenant_id, user_id);
CREATE INDEX IF NOT EXISTS idx_coding_problems_node ON coding_problems(node_id);
CREATE INDEX IF NOT EXISTS idx_coding_tests_problem ON coding_tests(problem_id);
CREATE INDEX IF NOT EXISTS idx_attempts_tenant_user ON attempts(tenant_id, user_id);
CREATE INDEX IF NOT EXISTS idx_attempts_node ON attempts(node_id);
CREATE INDEX IF NOT EXISTS idx_mastery_user ON mastery(user_id);
CREATE INDEX IF NOT EXISTS idx_ai_usage_tenant_pack ON ai_usage_logs(tenant_id, pack_id);

-- =============================================================================
-- MULTI-TENANT ROW-LEVEL SECURITY (E1: Strict Tenant Isolation via app.current_tenant)
-- =============================================================================
-- NOTE: FORCE ROW LEVEL SECURITY ensures even the table owner (e.g. neondb_owner)
-- cannot read or mutate rows across tenants unless app.current_tenant matches
-- tenant_id::text or is explicitly set to '__system__' by trusted auth/seed paths.

DO $$
DECLARE
    tbl TEXT;
    tenant_tables TEXT[] := ARRAY[
        'tenant_packs',
        'cohorts',
        'cohort_members',
        'cohort_coaches',
        'consents',
        'deletion_requests',
        'learner_profiles',
        'practice_sessions',
        'attempts',
        'cs_attempts',
        'school_attempts',
        'mastery',
        'mastery_snapshots',
        'score_snapshots',
        'assessment_reports',
        'plans',
        'plan_items',
        'srs_cards',
        'code_submissions',
        'submission_test_results',
        'hints_given',
        'solution_reveals',
        'conversation_sessions',
        'conversation_turns',
        'session_reports',
        'documents',
        'document_reviews',
        'ai_usage_logs',
        'ai_limit_counters',
        'speech_usage_logs',
        'feedback_responses'
    ];
BEGIN
    FOREACH tbl IN ARRAY tenant_tables LOOP
        EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', tbl);
        EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', tbl);
        EXECUTE format('DROP POLICY IF EXISTS tenant_isolation ON %I', tbl);
        EXECUTE format(
            'CREATE POLICY tenant_isolation ON %I '
            'USING (current_setting(''app.current_tenant'', true) = ''__system__'' '
            'OR tenant_id::text = current_setting(''app.current_tenant'', true)) '
            'WITH CHECK (current_setting(''app.current_tenant'', true) = ''__system__'' '
            'OR tenant_id::text = current_setting(''app.current_tenant'', true))',
            tbl
        );
    END LOOP;
END $$;

-- Non-BYPASSRLS runtime role used by tenant-scoped DB connections so PostgreSQL
-- strictly enforces tenant_isolation RLS policies even when connecting as neondb_owner.
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'vidwan_app') THEN
        CREATE ROLE vidwan_app NOLOGIN NOBYPASSRLS NOSUPERUSER NOCREATEDB NOCREATEROLE;
    ELSE
        ALTER ROLE vidwan_app NOLOGIN NOBYPASSRLS;
    END IF;
    EXECUTE format('GRANT vidwan_app TO %I', current_user);
END $$;

GRANT USAGE ON SCHEMA public TO vidwan_app;
GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public TO vidwan_app;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO vidwan_app;

