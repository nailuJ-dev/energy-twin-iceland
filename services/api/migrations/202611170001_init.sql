CREATE TABLE IF NOT EXISTS studies (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL CHECK (length(name) BETWEEN 1 AND 120),
  currency TEXT NOT NULL CHECK (length(currency) = 3),
  timezone TEXT NOT NULL,
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE TABLE IF NOT EXISTS sources (
  id TEXT PRIMARY KEY,
  study_id TEXT NOT NULL REFERENCES studies(id) ON DELETE CASCADE,
  name TEXT NOT NULL CHECK (length(name) BETWEEN 1 AND 120),
  kind TEXT NOT NULL CHECK (kind IN ('geothermal','boiler','heat_pump','other')),
  min_mwth REAL NOT NULL CHECK (min_mwth >= 0),
  max_mwth REAL NOT NULL CHECK (max_mwth > 0 AND max_mwth >= min_mwth),
  variable_cost_per_mwhth REAL NOT NULL CHECK (variable_cost_per_mwhth >= 0),
  created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);
CREATE INDEX IF NOT EXISTS idx_sources_study ON sources(study_id);
CREATE TABLE IF NOT EXISTS thermal_storage (
  study_id TEXT PRIMARY KEY REFERENCES studies(id) ON DELETE CASCADE,
  capacity_mwhth REAL NOT NULL CHECK(capacity_mwhth > 0),
  charge_mwth REAL NOT NULL CHECK(charge_mwth > 0),
  discharge_mwth REAL NOT NULL CHECK(discharge_mwth > 0),
  charge_efficiency REAL NOT NULL CHECK(charge_efficiency > 0 AND charge_efficiency <= 1),
  discharge_efficiency REAL NOT NULL CHECK(discharge_efficiency > 0 AND discharge_efficiency <= 1),
  initial_soc_mwhth REAL NOT NULL CHECK(initial_soc_mwhth >= 0 AND initial_soc_mwhth <= capacity_mwhth)
);
