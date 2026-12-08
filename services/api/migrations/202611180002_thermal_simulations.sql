CREATE TABLE IF NOT EXISTS simulation_runs (
 id TEXT PRIMARY KEY,
 study_id TEXT NOT NULL REFERENCES studies(id) ON DELETE CASCADE,
 dataset_id TEXT NOT NULL,
 dataset_sha256 TEXT NOT NULL,
 input_sha256 TEXT NOT NULL,
 engine_sha256 TEXT NOT NULL,
 model_version TEXT NOT NULL CHECK (model_version='p0.3.0'),
 status TEXT NOT NULL CHECK(status IN ('feasible','infeasible')),
 sample_count INTEGER NOT NULL CHECK(sample_count BETWEEN 1 AND 8784),
 unserved_mwhth REAL NOT NULL CHECK(unserved_mwhth>=0),
 variable_cost REAL NOT NULL CHECK(variable_cost>=0),
 input_json TEXT NOT NULL,
 result_json TEXT NOT NULL,
 created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
 UNIQUE(study_id,input_sha256,engine_sha256)
);
CREATE INDEX idx_runs_study ON simulation_runs(study_id,created_at);
