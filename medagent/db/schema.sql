-- MED_Agent v2 schema (Postgres 16+)
-- Owner: Person C (asfandyarsaeed1)
-- Lives in airflow_meta DB under the `medagent` schema.
-- Apply: Get-Content medagent\db\schema.sql | docker exec -i ls_postgres psql -U airflow -d airflow_meta
--
-- Tables (5):
--   patients              — profile DB, keyed by phone
--   doctors               — Islamabad sectors only (area column)
--   doctor_schedules      — weekly availability windows
--   first_aid_protocols   — DB-driven instructions per emergency_type
--   cases                 — replaces activity_logs; staff fills status_of_visit + remarks

DROP SCHEMA IF EXISTS medagent CASCADE;
CREATE SCHEMA medagent;

-- ── 1. patients ──────────────────────────────────────────────────────
CREATE TABLE medagent.patients (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    phone       TEXT UNIQUE NOT NULL,
    name        TEXT,
    cnic        TEXT,
    age         INTEGER,
    location    TEXT,                 -- Islamabad sector / area, e.g. F-7
    is_member   BOOLEAN NOT NULL DEFAULT FALSE,
    notes       TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_patients_phone ON medagent.patients(phone);

-- ── 2. doctors ───────────────────────────────────────────────────────
CREATE TABLE medagent.doctors (
    id                UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name              TEXT NOT NULL,
    specialty         TEXT NOT NULL CHECK (specialty IN ('cardiology','trauma','neuro','general')),
    city              TEXT NOT NULL DEFAULT 'Islamabad',
    area              TEXT NOT NULL,
    phone             TEXT NOT NULL,
    whatsapp_id       TEXT NOT NULL,
    -- v3 additions for the doctor portal:
    email             TEXT UNIQUE,                 -- doctor login id
    password_hash     TEXT,                        -- argon2 hash; verified by auth_doctor()
    discord_user_id   TEXT,                        -- Discord user id; bot DMs the doctor (Telegram blocked in PK)
    -- existing:
    is_available      BOOLEAN NOT NULL DEFAULT TRUE,
    rating            NUMERIC(2,1) DEFAULT 4.5,
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_doctors_specialty_area ON medagent.doctors(specialty, area) WHERE is_available;
CREATE INDEX idx_doctors_email          ON medagent.doctors(email);

-- ── 3. doctor_schedules ──────────────────────────────────────────────
CREATE TABLE medagent.doctor_schedules (
    id           UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    doctor_id    UUID NOT NULL REFERENCES medagent.doctors(id) ON DELETE CASCADE,
    day_of_week  SMALLINT NOT NULL CHECK (day_of_week BETWEEN 0 AND 6),  -- 0=Sun..6=Sat
    start_time   TIME NOT NULL,
    end_time     TIME NOT NULL,
    CHECK (start_time < end_time)
);
CREATE INDEX idx_schedules_doctor_day ON medagent.doctor_schedules(doctor_id, day_of_week);

-- ── 4. first_aid_protocols ───────────────────────────────────────────
CREATE TABLE medagent.first_aid_protocols (
    emergency_type TEXT PRIMARY KEY
        CHECK (emergency_type IN ('cardiac','trauma','neuro','general')),
    instructions   TEXT NOT NULL
);

-- ── 5. cases ─────────────────────────────────────────────────────────
CREATE TABLE medagent.cases (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    patient_id      UUID NOT NULL REFERENCES medagent.patients(id),
    message         TEXT NOT NULL,
    emergency_type  TEXT NOT NULL,
    urgency         TEXT NOT NULL,
    agent_advice    TEXT NOT NULL,
    doctor_id       UUID REFERENCES medagent.doctors(id),
    status_of_visit TEXT NOT NULL DEFAULT 'pending'
        CHECK (status_of_visit IN ('pending','in_progress','done','cancelled')),
    remarks         TEXT,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_cases_created       ON medagent.cases(created_at DESC);
CREATE INDEX idx_cases_doctor_status ON medagent.cases(doctor_id, status_of_visit);
CREATE INDEX idx_cases_patient       ON medagent.cases(patient_id);
