-- Immutable P0.5 paired strict/diagnostic scenario comparisons.
-- Input/output snapshots remain accessible after dataset deletion.
CREATE TABLE scenario_runs (
    id TEXT PRIMARY KEY,
    study_id TEXT NOT NULL REFERENCES studies(id) ON DELETE CASCADE,
    dataset_id TEXT NOT NULL,
    dataset_sha256 TEXT NOT NULL CHECK(length(dataset_sha256)=64),
    input_sha256 TEXT NOT NULL CHECK(length(input_sha256)=64),
    engine_sha256 TEXT NOT NULL CHECK(length(engine_sha256)=64),
    model_version TEXT NOT NULL CHECK(model_version='p0.5.0'),
    scenario_kind TEXT NOT NULL CHECK(scenario_kind IN ('cold_snap','demand_change','partial_outage','add_storage')),
    status TEXT NOT NULL CHECK(status IN ('compared','not_strictly_comparable')),
    reference_status TEXT NOT NULL CHECK(reference_status IN ('optimal','infeasible')),
    variant_status TEXT NOT NULL CHECK(variant_status IN ('optimal','infeasible')),
    sample_count INTEGER NOT NULL CHECK(sample_count BETWEEN 1 AND 8784),
    reference_cost REAL CHECK(reference_cost >= 0),
    variant_cost REAL CHECK(variant_cost >= 0),
    variable_cost_delta REAL,
    input_json TEXT NOT NULL,
    result_json TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    CHECK ((status='compared' AND reference_status='optimal' AND variant_status='optimal'
             AND reference_cost IS NOT NULL AND variant_cost IS NOT NULL AND variable_cost_delta IS NOT NULL)
        OR (status='not_strictly_comparable' AND
             (reference_status='infeasible' OR variant_status='infeasible')
             AND variable_cost_delta IS NULL)),
    UNIQUE(study_id,input_sha256,engine_sha256)
);
CREATE INDEX idx_scenario_runs_study ON scenario_runs(study_id,created_at);
