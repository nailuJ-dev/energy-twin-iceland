-- Separate P0.4 run table: strict optimum and infeasible diagnostic are never conflated.
-- Immutable input/output snapshots remain after source dataset deletion.
CREATE TABLE optimization_runs (
  id TEXT PRIMARY KEY,
  study_id TEXT NOT NULL REFERENCES studies(id) ON DELETE CASCADE,
  dataset_id TEXT NOT NULL,
  dataset_sha256 TEXT NOT NULL,
  input_sha256 TEXT NOT NULL,
  engine_sha256 TEXT NOT NULL,
  model_version TEXT NOT NULL CHECK(model_version='p0.4.0'),
  status TEXT NOT NULL CHECK(status IN ('optimal','infeasible')),
  sample_count INTEGER NOT NULL CHECK(sample_count BETWEEN 1 AND 8784),
  optimal_cost REAL CHECK(optimal_cost>=0),
  diagnostic_unserved_mwhth REAL CHECK(diagnostic_unserved_mwhth>=0),
  cost_saving REAL,
  input_json TEXT NOT NULL,
  result_json TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
  CHECK ((status='optimal' AND optimal_cost IS NOT NULL AND diagnostic_unserved_mwhth IS NULL) OR
         (status='infeasible' AND optimal_cost IS NULL AND diagnostic_unserved_mwhth IS NOT NULL)),
  UNIQUE(study_id,input_sha256,engine_sha256)
);
CREATE INDEX idx_opt_runs_study ON optimization_runs(study_id,created_at);
