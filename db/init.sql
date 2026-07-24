-- Schema for persisting comparison runs (US-006). Applied automatically by
-- the postgres image on first start via docker-entrypoint-initdb.d.

CREATE TABLE IF NOT EXISTS runs (
    id SERIAL PRIMARY KEY,
    ts TIMESTAMPTZ NOT NULL DEFAULT now(),
    backend TEXT NOT NULL,
    quantization TEXT NOT NULL,
    task TEXT NOT NULL,
    prompt TEXT NOT NULL,
    response_time_seconds DOUBLE PRECISION NOT NULL,
    output TEXT
);
