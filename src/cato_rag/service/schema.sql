CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS documents (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  collection text NOT NULL,
  name text NOT NULL,
  fingerprint text NOT NULL,  -- of the last version received
  file bytea,                 -- the version that waits for conversion
  error text,                 -- why the conversion failed
  updated_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (collection, name)
);

CREATE INDEX IF NOT EXISTS documents_waiting ON documents (updated_at) WHERE file IS NOT NULL;

CREATE TABLE IF NOT EXISTS chunks (
  id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  document_id bigint NOT NULL REFERENCES documents ON DELETE CASCADE,
  number integer NOT NULL,
  content text NOT NULL,
  UNIQUE (document_id, number)
);

-- One row per embedding model. Its vectors are in a table of their own: see indexes.py.
CREATE TABLE IF NOT EXISTS indexes (
  model text PRIMARY KEY,
  active boolean NOT NULL DEFAULT false,
  created_at timestamptz NOT NULL DEFAULT now()
);

CREATE UNIQUE INDEX IF NOT EXISTS indexes_one_active ON indexes (active) WHERE active;
