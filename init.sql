-- autowafr Database Schema
-- PostgreSQL initialization script

-- Users table
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    full_name VARCHAR(255),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT TRUE
);

CREATE INDEX idx_users_email ON users(email);

-- Transcripts table
CREATE TABLE transcripts (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    source_file VARCHAR(255) NOT NULL,
    source_type VARCHAR(50) NOT NULL,  -- 'gong', 'gemini', 'unknown', 'merged'
    raw_text TEXT NOT NULL,
    word_count INTEGER NOT NULL,
    speakers TEXT[],  -- Array of speaker names
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_transcripts_user_id ON transcripts(user_id);
CREATE INDEX idx_transcripts_created_at ON transcripts(created_at);

-- Transcript segments table
CREATE TABLE transcript_segments (
    id SERIAL PRIMARY KEY,
    transcript_id INTEGER NOT NULL REFERENCES transcripts(id) ON DELETE CASCADE,
    speaker VARCHAR(255),
    content TEXT NOT NULL,
    timestamp VARCHAR(50),
    segment_order INTEGER NOT NULL
);

CREATE INDEX idx_transcript_segments_transcript_id ON transcript_segments(transcript_id);

-- Analysis results table
CREATE TABLE analysis_results (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    transcript_id INTEGER REFERENCES transcripts(id) ON DELETE SET NULL,
    workload_name VARCHAR(255) NOT NULL,
    total_questions INTEGER NOT NULL,
    questions_answered INTEGER NOT NULL,
    executive_summary TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_analysis_results_user_id ON analysis_results(user_id);
CREATE INDEX idx_analysis_results_created_at ON analysis_results(created_at);

-- Coverage reports table
CREATE TABLE coverage_reports (
    id SERIAL PRIMARY KEY,
    analysis_result_id INTEGER NOT NULL REFERENCES analysis_results(id) ON DELETE CASCADE,
    has_sufficient_coverage BOOLEAN NOT NULL,
    overall_coverage_score FLOAT NOT NULL,
    pillars_with_coverage TEXT[],
    pillars_without_coverage TEXT[],
    missing_topics TEXT[],
    recommendation VARCHAR(255)
);

CREATE INDEX idx_coverage_reports_analysis_id ON coverage_reports(analysis_result_id);

-- Pillar analyses table
CREATE TABLE pillar_analyses (
    id SERIAL PRIMARY KEY,
    analysis_result_id INTEGER NOT NULL REFERENCES analysis_results(id) ON DELETE CASCADE,
    pillar_id VARCHAR(50) NOT NULL,
    pillar_name VARCHAR(255) NOT NULL,
    pillar_code VARCHAR(10) NOT NULL,
    coverage_score FLOAT NOT NULL,
    questions_answered INTEGER NOT NULL,
    questions_total INTEGER NOT NULL,
    questions_insufficient INTEGER NOT NULL DEFAULT 0,
    questions_not_applicable INTEGER NOT NULL DEFAULT 0,
    high_risk_count INTEGER NOT NULL DEFAULT 0,
    medium_risk_count INTEGER NOT NULL DEFAULT 0,
    coverage_gaps TEXT[]
);

CREATE INDEX idx_pillar_analyses_analysis_id ON pillar_analyses(analysis_result_id);

-- Question answers table
CREATE TABLE question_answers (
    id SERIAL PRIMARY KEY,
    pillar_analysis_id INTEGER NOT NULL REFERENCES pillar_analyses(id) ON DELETE CASCADE,
    question_id VARCHAR(50) NOT NULL,
    question_text TEXT NOT NULL,
    pillar VARCHAR(255) NOT NULL,
    answer VARCHAR(50) NOT NULL,  -- 'none', 'some', 'most', 'all', 'not_applicable', 'insufficient_info'
    risk_level VARCHAR(50) NOT NULL,  -- 'high', 'medium', 'low', 'not_applicable', 'unknown'
    confidence FLOAT NOT NULL,
    justification TEXT,
    notes TEXT,
    best_practices_met TEXT[],
    best_practices_gaps TEXT[]
);

CREATE INDEX idx_question_answers_pillar_analysis_id ON question_answers(pillar_analysis_id);
CREATE INDEX idx_question_answers_risk_level ON question_answers(risk_level);

-- Evidence table
CREATE TABLE evidence (
    id SERIAL PRIMARY KEY,
    question_answer_id INTEGER NOT NULL REFERENCES question_answers(id) ON DELETE CASCADE,
    quote TEXT NOT NULL,
    speaker VARCHAR(255),
    relevance TEXT
);

CREATE INDEX idx_evidence_question_answer_id ON evidence(question_answer_id);

-- AWS Well-Architected Tool workloads table
CREATE TABLE wat_workloads (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    analysis_result_id INTEGER REFERENCES analysis_results(id) ON DELETE SET NULL,
    workload_id VARCHAR(64) NOT NULL,
    workload_arn TEXT NOT NULL,
    workload_name VARCHAR(255) NOT NULL,
    aws_region VARCHAR(50) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    last_pushed_at TIMESTAMP WITH TIME ZONE
);

CREATE INDEX idx_wat_workloads_user ON wat_workloads(user_id);
CREATE INDEX idx_wat_workloads_workload_id ON wat_workloads(workload_id);
