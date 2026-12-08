//! P0.5 paired reference/variant comparison, strict cost-delta semantics.
//! User-supplied perturbations only; never plant-control recommendations.
use super::{bad_request, internal, missing, AppState, Source, Storage};
use axum::{
    extract::{Path, State},
    http::{header, HeaderMap, HeaderValue, StatusCode},
    response::{IntoResponse, Response},
    Json,
};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use sqlx::{FromRow, SqlitePool};
use std::{env, path::PathBuf};
use uuid::Uuid;

const VERSION: &str = "p0.5.0";

#[derive(Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct AddedStorage {
    capacity_mwhth: f64,
    charge_mwth: f64,
    discharge_mwth: f64,
    charge_efficiency: f64,
    discharge_efficiency: f64,
    initial_soc_mwhth: f64,
}

#[derive(Debug, Deserialize, Serialize)]
#[serde(tag = "kind", rename_all = "snake_case", deny_unknown_fields)]
pub enum Variant {
    ColdSnap {
        demand_multiplier: f64,
        #[serde(default)]
        start_hour: Option<usize>,
        #[serde(default)]
        duration_hours: Option<usize>,
    },
    DemandChange {
        demand_multiplier: f64,
    },
    PartialOutage {
        source_id: String,
        availability_fraction: f64,
        #[serde(default)]
        start_hour: Option<usize>,
        #[serde(default)]
        duration_hours: Option<usize>,
    },
    AddStorage {
        storage: AddedStorage,
    },
}

#[derive(Debug, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct ScenarioRequest {
    dataset_id: String,
    max_hours: usize,
    #[serde(default)]
    allow_flagged_data: bool,
    #[serde(default = "default_true")]
    baseline_use_storage: bool,
    #[serde(default = "default_terminal")]
    terminal_soc_policy: String,
    variant: Variant,
}
fn default_true() -> bool {
    true
}
fn default_terminal() -> String {
    "free".to_owned()
}

impl ScenarioRequest {
    fn validate(&self, sources: &[Source], storage: Option<&Storage>) -> bool {
        if self.dataset_id.trim().is_empty()
            || self.dataset_id.len() > 128
            || ![24, 168, 8784].contains(&self.max_hours)
            || !["free", "at_least_initial"].contains(&self.terminal_soc_policy.as_str())
        {
            return false;
        }
        let baseline_storage = self.baseline_use_storage && storage.is_some();
        if self.terminal_soc_policy == "at_least_initial" && !baseline_storage {
            return false;
        }
        let window_valid = |start: &Option<usize>, len: &Option<usize>| {
            let from = start.unwrap_or(0);
            from < self.max_hours && len.is_none_or(|n| n > 0 && n <= self.max_hours - from)
        };
        match &self.variant {
            Variant::ColdSnap {
                demand_multiplier,
                start_hour,
                duration_hours,
            } => {
                demand_multiplier.is_finite()
                    && *demand_multiplier > 1.
                    && *demand_multiplier <= 3.
                    && window_valid(start_hour, duration_hours)
            }
            Variant::DemandChange { demand_multiplier } => {
                demand_multiplier.is_finite()
                    && *demand_multiplier >= 0.25
                    && *demand_multiplier <= 2.5
            }
            Variant::PartialOutage {
                source_id,
                availability_fraction,
                start_hour,
                duration_hours,
            } => {
                sources.iter().any(|source| &source.id == source_id)
                    && availability_fraction.is_finite()
                    && *availability_fraction >= 0.
                    && *availability_fraction <= 1.
                    && window_valid(start_hour, duration_hours)
            }
            Variant::AddStorage { storage: proposal } => {
                !baseline_storage
                    && [
                        proposal.capacity_mwhth,
                        proposal.charge_mwth,
                        proposal.discharge_mwth,
                    ]
                    .into_iter()
                    .all(|v| v.is_finite() && v > 0. && v <= 1_000_000.)
                    && [proposal.charge_efficiency, proposal.discharge_efficiency]
                        .into_iter()
                        .all(|v| v.is_finite() && v >= 0.0001 && v <= 1.)
                    && proposal.initial_soc_mwhth.is_finite()
                    && proposal.initial_soc_mwhth == 0.
            }
        }
    }
    fn kind(&self) -> &'static str {
        match &self.variant {
            Variant::ColdSnap { .. } => "cold_snap",
            Variant::DemandChange { .. } => "demand_change",
            Variant::PartialOutage { .. } => "partial_outage",
            Variant::AddStorage { .. } => "add_storage",
        }
    }
}

#[derive(Serialize, FromRow)]
pub struct ScenarioMeta {
    id: String,
    study_id: String,
    dataset_id: String,
    dataset_sha256: String,
    input_sha256: String,
    engine_sha256: String,
    model_version: String,
    scenario_kind: String,
    status: String,
    reference_status: String,
    variant_status: String,
    sample_count: i64,
    reference_cost: Option<f64>,
    variant_cost: Option<f64>,
    variable_cost_delta: Option<f64>,
    created_at: String,
}
#[derive(Serialize)]
struct ScenarioDetail {
    #[serde(flatten)]
    meta: ScenarioMeta,
    input: serde_json::Value,
    result: serde_json::Value,
}
const META: &str = "SELECT id,study_id,dataset_id,dataset_sha256,input_sha256,engine_sha256,model_version,scenario_kind,status,reference_status,variant_status,sample_count,reference_cost,variant_cost,variable_cost_delta,created_at FROM scenario_runs";

async fn detail(
    db: &SqlitePool,
    study: &str,
    id: &str,
) -> Result<Option<ScenarioDetail>, sqlx::Error> {
    let meta = sqlx::query_as::<_, ScenarioMeta>(&format!("{META} WHERE study_id=? AND id=?"))
        .bind(study)
        .bind(id)
        .fetch_optional(db)
        .await?;
    let Some(meta) = meta else {
        return Ok(None);
    };
    let (input_json, result_json): (String, String) = sqlx::query_as(
        "SELECT input_json,result_json FROM scenario_runs WHERE study_id=? AND id=?",
    )
    .bind(study)
    .bind(id)
    .fetch_one(db)
    .await?;
    let (input, result) = super::snapshot::decode(&input_json, &result_json, &meta.input_sha256)?;
    Ok(Some(ScenarioDetail {
        meta,
        input,
        result,
    }))
}

pub async fn list(State(state): State<AppState>, Path(study_id): Path<String>) -> Response {
    let exists: Result<Option<(String,)>, _> = sqlx::query_as("SELECT id FROM studies WHERE id=?")
        .bind(&study_id)
        .fetch_optional(&state.db)
        .await;
    match exists {
        Ok(None) => return missing(),
        Err(_) => return internal(),
        _ => {}
    }
    match sqlx::query_as::<_, ScenarioMeta>(&format!(
        "{META} WHERE study_id=? ORDER BY created_at DESC,id DESC LIMIT 25"
    ))
    .bind(study_id)
    .fetch_all(&state.db)
    .await
    {
        Ok(rows) => Json(rows).into_response(),
        Err(_) => internal(),
    }
}

pub async fn read(
    State(state): State<AppState>,
    Path((study_id, run_id)): Path<(String, String)>,
) -> Response {
    match detail(&state.db, &study_id, &run_id).await {
        Ok(Some(value)) => Json(value).into_response(),
        Ok(None) => missing(),
        Err(_) => internal(),
    }
}

pub async fn export(
    State(state): State<AppState>,
    Path((study_id, run_id)): Path<(String, String)>,
) -> Response {
    match detail(&state.db, &study_id, &run_id).await {
        Ok(Some(value)) => {
            let mut headers = HeaderMap::new();
            headers.insert(
                header::CONTENT_DISPOSITION,
                HeaderValue::from_str(&format!(
                    "attachment; filename=energytwin-scenario-{run_id}.json"
                ))
                .unwrap_or(HeaderValue::from_static("attachment")),
            );
            headers.insert(header::CACHE_CONTROL, HeaderValue::from_static("no-store"));
            (headers, Json(value)).into_response()
        }
        Ok(None) => missing(),
        Err(_) => internal(),
    }
}

fn worker_path() -> PathBuf {
    env::var_os("ENERGYTWIN_SCENARIOS_PATH")
        .map(PathBuf::from)
        .unwrap_or_else(|| {
            PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../services/solver/scenarios.py")
        })
}
async fn invoke(input: &[u8], worker: &PathBuf) -> Result<serde_json::Value, Response> {
    let output = super::worker::run(input, worker, &[], 150, 48 * 1024 * 1024).await?;
    let result: serde_json::Value = serde_json::from_slice(&output).map_err(|_| internal())?;
    if result["model_version"] != VERSION
        || !matches!(
            result["status"].as_str(),
            Some("compared" | "not_strictly_comparable")
        )
        || !matches!(
            result["reference"]["status"].as_str(),
            Some("optimal" | "infeasible")
        )
        || !matches!(
            result["variant"]["status"].as_str(),
            Some("optimal" | "infeasible")
        )
        || result["reference"]["solver"]["feasible_solution_independently_checked"] != true
        || result["variant"]["solver"]["feasible_solution_independently_checked"] != true
    {
        return Err(internal());
    }
    Ok(result)
}

pub async fn create(
    State(state): State<AppState>,
    Path(study_id): Path<String>,
    Json(request): Json<ScenarioRequest>,
) -> Response {
    let _permit = match super::worker::permit(&state.worker_limit) {
        Ok(v) => v,
        Err(response) => return response,
    };
    let super::snapshot::Snapshot {
        study,
        quality,
        sources,
        storage,
        hours,
    } = match super::snapshot::load(
        &state.db,
        &study_id,
        &request.dataset_id,
        request.max_hours,
        request.allow_flagged_data,
    )
    .await
    {
        Ok(value) => value,
        Err(response) => return response,
    };
    if !request.validate(&sources, storage.as_ref()) {
        return bad_request("Invalid scenario parameters, storage policy or study source (added storage must start empty)");
    }
    if (sources.len() + 6) * hours.len() > 150_000 {
        return bad_request("Low-resource model-size cap exceeded");
    }
    let input = serde_json::json!({
        "model_version":VERSION,"study_id":&study.id,"dataset_id":&request.dataset_id,
        "dataset_sha256":&quality.sha256,"dataset_kind":&quality.kind,"currency":&study.currency,
        "allow_flagged_data":request.allow_flagged_data,
        "baseline_use_storage":request.baseline_use_storage,
        "terminal_soc_policy":&request.terminal_soc_policy,
        "sources":&sources,"storage":&storage,"hours":&hours,"variant":&request.variant
    });
    let bytes = match serde_json::to_vec(&input) {
        Ok(value) => value,
        Err(_) => return internal(),
    };
    if bytes.len() > 3_000_000 {
        return bad_request("Scenario input size cap exceeded");
    }
    let input_sha = format!("{:x}", Sha256::digest(&bytes));
    let worker = worker_path();
    let mut engine = Sha256::new();
    for name in ["scenarios.py", "optimise.py", "thermal.py"] {
        let code = match tokio::fs::read(worker.with_file_name(name)).await {
            Ok(value) => value,
            Err(_) => {
                return super::error(
                    StatusCode::SERVICE_UNAVAILABLE,
                    "worker_unavailable",
                    "Scientific worker source unavailable",
                )
            }
        };
        engine.update((code.len() as u64).to_le_bytes());
        engine.update(code);
    }
    let engine_sha = format!("{:x}", engine.finalize());
    match sqlx::query_as::<_, (String,)>(
        "SELECT id FROM scenario_runs WHERE study_id=? AND input_sha256=? AND engine_sha256=?",
    )
    .bind(&study_id)
    .bind(&input_sha)
    .bind(&engine_sha)
    .fetch_optional(&state.db)
    .await
    {
        Ok(Some((id,))) => {
            return match detail(&state.db, &study_id, &id).await {
                Ok(Some(value)) => Json(value).into_response(),
                _ => internal(),
            }
        }
        Err(_) => return internal(),
        _ => {}
    }
    let count: Result<(i64,), _> =
        sqlx::query_as("SELECT COUNT(*) FROM scenario_runs WHERE study_id=?")
            .bind(&study_id)
            .fetch_one(&state.db)
            .await;
    match count {
        Ok((n,)) if n >= 25 => return bad_request("Maximum 25 comparisons per study"),
        Err(_) => return internal(),
        _ => {}
    }
    let result = match invoke(&bytes, &worker).await {
        Ok(value) => value,
        Err(response) => return response,
    };
    let status = match result["status"].as_str() {
        Some("compared") => "compared",
        _ => "not_strictly_comparable",
    };
    let ref_status = match result["reference"]["status"].as_str() {
        Some("optimal") => "optimal",
        _ => "infeasible",
    };
    let var_status = match result["variant"]["status"].as_str() {
        Some("optimal") => "optimal",
        _ => "infeasible",
    };
    let ref_cost = result["summary"]["reference"]["variable_cost"].as_f64();
    let var_cost = result["summary"]["variant"]["variable_cost"].as_f64();
    let delta = result["summary"]["variable_cost_delta"].as_f64();
    if status == "compared" && (ref_cost.is_none() || var_cost.is_none() || delta.is_none())
        || status != "compared" && delta.is_some()
        || [ref_cost, var_cost, delta]
            .into_iter()
            .flatten()
            .any(|n| !n.is_finite())
    {
        return internal();
    }
    let output = match serde_json::to_string(&result) {
        Ok(value) => value,
        Err(_) => return internal(),
    };
    let id = Uuid::new_v4().to_string();
    let saved = sqlx::query("INSERT OR IGNORE INTO scenario_runs(id,study_id,dataset_id,dataset_sha256,input_sha256,engine_sha256,model_version,scenario_kind,status,reference_status,variant_status,sample_count,reference_cost,variant_cost,variable_cost_delta,input_json,result_json) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)")
        .bind(&id).bind(&study_id).bind(&request.dataset_id).bind(&quality.sha256)
        .bind(&input_sha).bind(&engine_sha).bind(VERSION).bind(request.kind())
        .bind(status).bind(ref_status).bind(var_status).bind(hours.len() as i64)
        .bind(ref_cost).bind(var_cost).bind(delta)
        .bind(String::from_utf8_lossy(&bytes).as_ref()).bind(output)
        .execute(&state.db).await;
    if saved.is_err() {
        return internal();
    }
    match sqlx::query_as::<_, (String,)>(
        "SELECT id FROM scenario_runs WHERE study_id=? AND input_sha256=? AND engine_sha256=?",
    )
    .bind(&study_id)
    .bind(&input_sha)
    .bind(&engine_sha)
    .fetch_one(&state.db)
    .await
    {
        Ok((actual,)) => match detail(&state.db, &study_id, &actual).await {
            Ok(Some(value)) => (StatusCode::CREATED, Json(value)).into_response(),
            _ => internal(),
        },
        Err(_) => internal(),
    }
}
