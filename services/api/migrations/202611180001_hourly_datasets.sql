-- P0.2: immutable, locally stored hourly datasets. Originals preserved verbatim.
CREATE TABLE IF NOT EXISTS hourly_datasets (
  id TEXT PRIMARY KEY,
  study_id TEXT NOT NULL REFERENCES studies(id) ON DELETE CASCADE,
  name TEXT NOT NULL CHECK (length(name) BETWEEN 1 AND 120),
  kind TEXT NOT NULL CHECK (kind IN ('synthetic', 'user_import_unverified')),
  source_note TEXT NOT NULL DEFAULT '',
  original_filename TEXT NOT NULL,
  year INTEGER,
  seed TEXT,
  generator_version TEXT,
  sample_count INTEGER NOT NULL CHECK (sample_count BETWEEN 2 AND 9000),
  gap_hours INTEGER NOT NULL CHECK (gap_hours >= 0),
  outlier_count INTEGER NOT NULL CHECK (outlier_count >= 0),
  start_utc TEXT NOT NULL,
  end_utc TEXT NOT NULL,
  sha256 TEXT NOT NULL,
  original_csv TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE INDEX IF NOT EXISTS idx_hourly_datasets_study ON hourly_datasets(study_id,created_at);
CREATE TABLE IF NOT EXISTS hourly_samples (
  dataset_id TEXT NOT NULL REFERENCES hourly_datasets(id) ON DELETE CASCADE,
  timestamp_utc TEXT NOT NULL,
  demand_mwth REAL NOT NULL CHECK(demand_mwth >= 0),
  production_mwth REAL NOT NULL CHECK(production_mwth >= 0),
  temperature_c REAL NOT NULL CHECK(temperature_c BETWEEN -100 AND 80),
  price_per_mwhth REAL NOT NULL CHECK(price_per_mwhth >= 0),
  flags TEXT NOT NULL DEFAULT '',
  PRIMARY KEY (dataset_id,timestamp_utc)
);
CREATE INDEX IF NOT EXISTS idx_hourly_samples_time ON hourly_samples(dataset_id,timestamp_utc);
