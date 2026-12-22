BEGIN;
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS evidence_source (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 title text NOT NULL,
 url text NOT NULL,
 version text NOT NULL,
 license text NOT NULL,
 retrieved_at timestamptz NOT NULL DEFAULT now(),
 sha256 text NOT NULL CHECK (sha256 ~ '^[a-f0-9]{64}$'),
 UNIQUE(url, version, sha256)
);
CREATE TABLE IF NOT EXISTS evidence_chunk (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 source_id bigint NOT NULL REFERENCES evidence_source(id),
 locator text NOT NULL,
 body text NOT NULL CHECK (length(trim(body)) > 0),
 embedding vector(384),
 embedding_model text,
 CHECK ((embedding IS NULL) = (embedding_model IS NULL)),
 UNIQUE(source_id, locator)
);
CREATE INDEX IF NOT EXISTS evidence_chunk_fts ON evidence_chunk USING gin(to_tsvector('english',body));
CREATE TABLE IF NOT EXISTS market_observation (
 id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 source_id bigint NOT NULL REFERENCES evidence_source(id),
 external_id text NOT NULL,
 indicator text NOT NULL CHECK (indicator IN ('posting','salary','internship','worker','training')),
 occupation_code text,
 occupation_title text NOT NULL,
 district_code text,
 period_start date,
 period_end date,
 value numeric,
 unit text,
 CHECK (period_end IS NULL OR period_start IS NULL OR period_end >= period_start),
 UNIQUE(source_id,indicator,external_id)
);
CREATE INDEX IF NOT EXISTS market_observation_lookup ON market_observation(indicator,district_code,occupation_code,period_start);
COMMIT;
