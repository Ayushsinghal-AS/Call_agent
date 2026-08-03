-- Batch Calling Webhook System — PostgreSQL schema
-- Source of truth for table structure. Mirrors app/models/*.py exactly.
-- Run with: psql -U <user> -d <database> -f schema.sql

BEGIN;

-- ============================================================
-- leads — one row per phone number, deduped and upserted on
-- every batch upload and every webhook that carries dynamic_variables
-- ============================================================
CREATE TABLE IF NOT EXISTS leads (
    id                  SERIAL PRIMARY KEY,
    phone_number        VARCHAR(32) NOT NULL,
    full_name           VARCHAR(255),
    first_name          VARCHAR(100),
    email               VARCHAR(255),
    title               VARCHAR(255),
    company_name        VARCHAR(255),
    industry            VARCHAR(255),
    linkedin            VARCHAR(500),
    last_email_sent     DATE,
    email_subject       VARCHAR(500),
    status              VARCHAR(100),
    sales_owner         VARCHAR(255),
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT uq_leads_phone_number UNIQUE (phone_number)
);

CREATE INDEX IF NOT EXISTS ix_leads_phone_number ON leads (phone_number);

-- ============================================================
-- batches — one row per ElevenLabs batch-calling submission
-- ============================================================
CREATE TABLE IF NOT EXISTS batches (
    id                  SERIAL PRIMARY KEY,
    batch_call_id       VARCHAR(64) NOT NULL,
    call_name           VARCHAR(255),
    agent_id            VARCHAR(64),
    phone_number_id     VARCHAR(64),
    recipient_count     INTEGER,
    source_filename     VARCHAR(500),
    scheduled_time_unix BIGINT,
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT uq_batches_batch_call_id UNIQUE (batch_call_id)
);

CREATE INDEX IF NOT EXISTS ix_batches_batch_call_id ON batches (batch_call_id);

-- ============================================================
-- calls — one row per conversation_id (the webhook's idempotency key).
-- Stores both the extracted/processed fields AND the full raw payload.
-- ============================================================
CREATE TABLE IF NOT EXISTS calls (
    id                      SERIAL PRIMARY KEY,
    conversation_id         VARCHAR(64) NOT NULL,

    lead_id                 INTEGER REFERENCES leads(id) ON DELETE SET NULL,
    batch_id                INTEGER REFERENCES batches(id) ON DELETE SET NULL,

    -- Event identity
    event_type              VARCHAR(50) NOT NULL,          -- post_call_transcription | call_initiation_failure
    call_connected          BOOLEAN NOT NULL,

    -- Call identity / routing
    agent_id                VARCHAR(64),
    agent_name              VARCHAR(255),
    phone_number            VARCHAR(32),
    direction               VARCHAR(20),
    call_sid                VARCHAR(64),

    -- Status / outcome
    status                  VARCHAR(50),
    call_successful         VARCHAR(20),
    outcome                 VARCHAR(50),                   -- normalized: voicemail, booked, declined, busy, no_answer, ...
    voicemail_detected      BOOLEAN NOT NULL DEFAULT FALSE,

    -- Timing / cost
    call_duration_secs      INTEGER,
    start_time              TIMESTAMPTZ,
    end_time                TIMESTAMPTZ,
    cost_credits            INTEGER,
    cost_fiat               DOUBLE PRECISION,
    termination_reason      TEXT,

    -- Data collection results (connected calls only)
    meeting_booked          BOOLEAN,
    meeting_date            VARCHAR(100),
    meeting_time            VARCHAR(100),
    email_confirmed         BOOLEAN,
    corrected_email         VARCHAR(255),
    reschedule_requested    BOOLEAN,
    reschedule_time         VARCHAR(100),
    lead_intent             VARCHAR(50),
    call_summary            TEXT,
    transcript_summary      TEXT,
    call_summary_title      VARCHAR(255),

    -- Failure-only fields
    failure_reason          VARCHAR(100),
    sip_response_code       VARCHAR(10),
    twilio_error_code       VARCHAR(20),
    error_message           TEXT,

    -- Full untouched webhook body — nothing is ever lost
    raw_payload              JSONB NOT NULL,

    created_at              TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at               TIMESTAMPTZ NOT NULL DEFAULT now(),

    CONSTRAINT uq_calls_conversation_id UNIQUE (conversation_id)
);

CREATE INDEX IF NOT EXISTS ix_calls_conversation_id ON calls (conversation_id);
CREATE INDEX IF NOT EXISTS ix_calls_phone_number ON calls (phone_number);
CREATE INDEX IF NOT EXISTS ix_calls_lead_id ON calls (lead_id);
CREATE INDEX IF NOT EXISTS ix_calls_batch_id ON calls (batch_id);
CREATE INDEX IF NOT EXISTS ix_calls_outcome ON calls (outcome);
CREATE INDEX IF NOT EXISTS ix_calls_created_at ON calls (created_at);
CREATE INDEX IF NOT EXISTS ix_calls_raw_payload_gin ON calls USING GIN (raw_payload);

COMMIT;
