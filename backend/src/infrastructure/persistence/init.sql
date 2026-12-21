CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- Users & Multi-Tenant Accounts (ready for Phase 2 JWT)
CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    full_name VARCHAR(255),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Projects per User
CREATE TABLE IF NOT EXISTS projects (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    description TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Sprint Runs (with JSONB for flexible agent outputs + optimistic locking version)
CREATE TABLE IF NOT EXISTS sprint_runs (
    id VARCHAR(32) PRIMARY KEY,
    user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    project_id UUID REFERENCES projects(id) ON DELETE SET NULL,
    prd_text TEXT NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'initialized',
    debate_round INT NOT NULL DEFAULT 0,
    needs_spike_ids JSONB NOT NULL DEFAULT '[]'::jsonb,
    stories JSONB NOT NULL DEFAULT '[]'::jsonb,
    exported_keys JSONB NOT NULL DEFAULT '[]'::jsonb,
    error_message TEXT,
    version INT NOT NULL DEFAULT 1,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Idempotency Keys (prevents duplicate runs, token burns, and double exports)
CREATE TABLE IF NOT EXISTS idempotency_keys (
    idempotency_key VARCHAR(255) NOT NULL,
    endpoint VARCHAR(255) NOT NULL,
    response_status INT NOT NULL,
    response_body JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (idempotency_key, endpoint)
);

CREATE INDEX IF NOT EXISTS idx_idempotency_expires_at
    ON idempotency_keys (expires_at);

-- Lightweight Execution Logs (for observability + TTL retention)
CREATE TABLE IF NOT EXISTS execution_logs (
    id BIGSERIAL PRIMARY KEY,
    run_id VARCHAR(32) NOT NULL,
    node_name VARCHAR(100) NOT NULL,
    status VARCHAR(32) NOT NULL,
    latency_ms INT,
    tokens_used INT,
    error_detail TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_execution_logs_run_id
    ON execution_logs (run_id);