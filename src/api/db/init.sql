-- Sanatma Chatbot — PostgreSQL schema
-- Fully idempotent: safe to run multiple times.

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ── Conversations ─────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS conversations (
    id          UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    session_id  VARCHAR(255) NOT NULL,
    title       VARCHAR(500),
    language    VARCHAR(10)  NOT NULL DEFAULT 'en',
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_conversations_session
    ON conversations(session_id, created_at DESC);

-- ── Messages ──────────────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS messages (
    id               UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id  UUID         NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
    role             VARCHAR(20)  NOT NULL CHECK (role IN ('user', 'assistant')),
    content          TEXT         NOT NULL,
    sources          JSONB        NOT NULL DEFAULT '[]',
    intent           VARCHAR(50),
    search_query     TEXT,
    created_at       TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_messages_conversation
    ON messages(conversation_id, created_at ASC);

-- ── Knowledge-base chunk registry (S3 + Pinecone references) ─────────────
CREATE TABLE IF NOT EXISTS chunks (
    id              UUID         PRIMARY KEY DEFAULT gen_random_uuid(),
    chunk_id        VARCHAR(255) NOT NULL UNIQUE,
    pinecone_id     VARCHAR(255) NOT NULL,
    s3_key          VARCHAR(1024) NOT NULL,
    namespace       VARCHAR(100) NOT NULL,
    scripture       VARCHAR(100) NOT NULL,
    category        VARCHAR(100),
    sub_category    VARCHAR(100),
    chapter         INTEGER,
    verse           INTEGER,
    chunk_type      VARCHAR(50),
    metadata        JSONB        NOT NULL DEFAULT '{}',
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_chunks_namespace
    ON chunks(namespace);

CREATE INDEX IF NOT EXISTS idx_chunks_scripture
    ON chunks(scripture);

-- Migrate existing DBs: remove hybrid FTS column/index (idempotent).
DROP INDEX IF EXISTS idx_chunks_search_fts;
ALTER TABLE chunks DROP COLUMN IF EXISTS search_text;

-- ── Functions (CREATE OR REPLACE = always safe) ───────────────────────────
CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$;

CREATE OR REPLACE FUNCTION bump_conversation_updated_at()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    UPDATE conversations SET updated_at = NOW() WHERE id = NEW.conversation_id;
    RETURN NEW;
END;
$$;

-- ── Triggers (drop-and-recreate pattern for idempotency) ─────────────────
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_trigger WHERE tgname = 'trg_conversations_updated_at'
    ) THEN
        CREATE TRIGGER trg_conversations_updated_at
            BEFORE UPDATE ON conversations
            FOR EACH ROW EXECUTE FUNCTION update_updated_at();
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_trigger WHERE tgname = 'trg_messages_bump_conversation'
    ) THEN
        CREATE TRIGGER trg_messages_bump_conversation
            AFTER INSERT ON messages
            FOR EACH ROW EXECUTE FUNCTION bump_conversation_updated_at();
    END IF;
END;
$$;
