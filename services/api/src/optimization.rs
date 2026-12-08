//! P0.4 bounded local HiGHS dispatch optimization. Never a plant controller.
use super::{bad_request, internal, missing, AppState};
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

const VERSION: &str = "p0.4.0";

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct OptimizationRequest {
    dataset_id: String,
    max_hours: usize,
    #[serde(default)]
    allow_flagged_data: bool,
    #[serde(default = "true_value")]
    use_storage: bool,
    #[serde(default = "default_terminal")]
    terminal_soc_policy: String,
}
fn true_value() -> bool {
    true
}
fn default_terminal() -> String {
    "free".to_string()
}

#[derive(Serialize, FromRow)]
pub struct OptimizationMeta {
    id: String,
    study_id: String,
    dataset_id: String,
    dataset_sha256: String,
    input_sha256: String,
    engine_sha256: String,
    model_version: String,
    status: String,
    sample_count: i64,
    optimal_cost: Option<f64>,
    diagnostic_unserved_mwhth: Option<f64>,
    cost_saving: Option<f64>,
    created_at: String,
}
#[derive(Serialize)]
struct RunDetail {
    #[serde(flatten)]
    meta: OptimizationMeta,
    input: serde_json::Value,
    result: serde_json::Value,
}
const META: &str = "SELECT id,study_id,dataset_id,dataset_sha256,input_sha256,engine_sha256,model_version,status,sample_count,optimal_cost,diagnostic_unserved_mwhth,cost_saving,created_at FROM optimization_runs";

fn worker_path() -> PathBuf {
    env::var_os("ENERGYTWIN_OPTIMIZER_PATH")
        .map(PathBuf::from)
        .unwrap_or_else(|| {
            PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../services/solver/optimise.py")
        })
}
async fn detail(db: &SqlitePool, study: &str, id: &str) -> Result<Option<RunDetail>, sqlx::Error> {
    let meta = sqlx::query_as::<_, OptimizationMeta>(&format!("{META} WHERE study_id=? AND id=?"))
        .bind(study)
        .bind(id)
        .fetch_optional(db)
        .await?;
    let Some(meta) = meta else { return Ok(None) };
    let (input_json, result_json): (String, String) = sqlx::query_as(
        "SELECT input_json,result_json FROM optimization_runs WHERE study_id=? AND id=?",
    )
    .bind(study)
    .bind(id)
    .fetch_one(db)
    .await?;
    let (input, result) = super::snapshot::decode(&input_json, &result_json, &meta.input_sha256)?;
    Ok(Some(RunDetail {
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
    match sqlx::query_as::<_, OptimizationMeta>(&format!(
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
        Ok(Some(row)) => Json(row).into_response(),
        Ok(None) => missing(),
        Err(_) => internal(),
    }
}

pub async fn export(
    State(state): State<AppState>,
    Path((study_id, run_id)): Path<(String, String)>,
) -> Response {
    match detail(&state.db, &study_id, &run_id).await {
        Ok(Some(run)) => {
            let mut headers = HeaderMap::new();
            let filename = format!("attachment; filename=energytwin-optimization-{run_id}.json");
            headers.insert(
                header::CONTENT_DISPOSITION,
                HeaderValue::from_str(&filename).unwrap_or(HeaderValue::from_static("attachment")),
            );
            headers.insert(header::CACHE_CONTROL, HeaderValue::from_static("no-store"));
            (headers, Json(run)).into_response()
        }
        Ok(None) => missing(),
        Err(_) => internal(),
    }
}

async fn invoke(input: &[u8], worker: &PathBuf) -> Result<serde_json::Value, Response> {
    let output = super::worker::run(input, worker, &[], 60, 48 * 1024 * 1024).await?;
    let result: serde_json::Value = serde_json::from_slice(&output).map_err(|_| internal())?;
    if result["model_version"] != VERSION
        || !matches!(result["status"].as_str(), Some("optimal" | "infeasible"))
        || result["solver"]["feasible_solution_independently_checked"] != true
    {
        return Err(internal());
    }
    Ok(result)
}

pub async fn create(
    State(state): State<AppState>,
    Path(study_id): Path<String>,
    Json(request): Json<OptimizationRequest>,
) -> Response {
    if request.dataset_id.is_empty()
        || ![24, 168, 8784].contains(&request.max_hours)
        || !["free", "at_least_initial"].contains(&request.terminal_soc_policy.as_str())
    {
        return bad_request("Dataset, horizon 24/168/8784 and valid terminal SOC policy required");
    }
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
    let storage = if request.use_storage { storage } else { None };
    if request.terminal_soc_policy == "at_least_initial" && storage.is_none() {
        return bad_request("Terminal SOC policy requires configured storage");
    }
    if (sources.len() + 6) * hours.len() > 150_000 {
        return bad_request("Low-resource model-size cap exceeded");
    }
    let input = serde_json::json!({
        "model_version":VERSION,"study_id":study.id,"dataset_id":request.dataset_id,
        "dataset_sha256":quality.sha256,"dataset_kind":quality.kind,
        "currency":study.currency,"allow_flagged_data":request.allow_flagged_data,
        "use_storage":request.use_storage,"terminal_soc_policy":request.terminal_soc_policy,
        "sources":sources,"storage":storage,"hours":hours
    });
    let bytes = match serde_json::to_vec(&input) {
        Ok(v) => v,
        Err(_) => return internal(),
    };
    let input_sha = format!("{:x}", Sha256::digest(&bytes));
    let worker = worker_path();
    let worker_source = match tokio::fs::read(&worker).await {
        Ok(v) => v,
        Err(_) => {
            return super::error(
                StatusCode::SERVICE_UNAVAILABLE,
                "worker_unavailable",
                "Optimizer source missing",
            )
        }
    };
    let base_source = match tokio::fs::read(worker.with_file_name("thermal.py")).await {
        Ok(v) => v,
        Err(_) => {
            return super::error(
                StatusCode::SERVICE_UNAVAILABLE,
                "worker_unavailable",
                "Reference source missing",
            )
        }
    };
    let mut engine = Sha256::new();
    engine.update((worker_source.len() as u64).to_le_bytes());
    engine.update(worker_source);
    engine.update((base_source.len() as u64).to_le_bytes());
    engine.update(base_source);
    let engine_sha = format!("{:x}", engine.finalize());
    match sqlx::query_as::<_, (String,)>(
        "SELECT id FROM optimization_runs WHERE study_id=? AND input_sha256=? AND engine_sha256=?",
    )
    .bind(&study_id)
    .bind(&input_sha)
    .bind(&engine_sha)
    .fetch_optional(&state.db)
    .await
    {
        Ok(Some((run_id,))) => {
            return match detail(&state.db, &study_id, &run_id).await {
                Ok(Some(r)) => Json(r).into_response(),
                _ => internal(),
            }
        }
        Err(_) => return internal(),
        _ => {}
    }
    let count: Result<(i64,), _> =
        sqlx::query_as("SELECT COUNT(*) FROM optimization_runs WHERE study_id=?")
            .bind(&study_id)
            .fetch_one(&state.db)
            .await;
    match count {
        Ok((n,)) if n >= 25 => return bad_request("Maximum 25 optimization runs per study"),
        Err(_) => return internal(),
        _ => {}
    }
    let result = match invoke(&bytes, &worker).await {
        Ok(v) => v,
        Err(r) => return r,
    };
    let status = match result["status"].as_str() {
        Some("optimal") => "optimal",
        _ => "infeasible",
    };
    let cost = if status == "optimal" {
        result["totals"]["variable_cost"].as_f64()
    } else {
        None
    };
    let unserved = if status == "infeasible" {
        result["diagnostic"]["totals"]["unserved_mwhth"].as_f64()
    } else {
        None
    };
    let saving = result["reference"]["cost_saving"].as_f64();
    if cost.is_some_and(|v| !v.is_finite() || v < 0.)
        || unserved.is_some_and(|v| !v.is_finite() || v < 0.)
        || cost.is_none() && status == "optimal"
        || unserved.is_none() && status == "infeasible"
    {
        return internal();
    }
    let output = match serde_json::to_string(&result) {
        Ok(v) => v,
        Err(_) => return internal(),
    };
    let id = Uuid::new_v4().to_string();
    let saved = sqlx::query("INSERT OR IGNORE INTO optimization_runs(id,study_id,dataset_id,dataset_sha256,input_sha256,engine_sha256,model_version,status,sample_count,optimal_cost,diagnostic_unserved_mwhth,cost_saving,input_json,result_json) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)")
        .bind(&id).bind(&study_id).bind(&request.dataset_id).bind(&quality.sha256)
        .bind(&input_sha).bind(&engine_sha).bind(VERSION).bind(status).bind(hours.len() as i64)
        .bind(cost).bind(unserved).bind(saving)
        .bind(String::from_utf8_lossy(&bytes).as_ref()).bind(output)
        .execute(&state.db).await;
    if saved.is_err() {
        return internal();
    }
    match sqlx::query_as::<_, (String,)>(
        "SELECT id FROM optimization_runs WHERE study_id=? AND input_sha256=? AND engine_sha256=?",
    )
    .bind(&study_id)
    .bind(&input_sha)
    .bind(&engine_sha)
    .fetch_one(&state.db)
    .await
    {
        Ok((actual,)) => match detail(&state.db, &study_id, &actual).await {
            Ok(Some(run)) => (StatusCode::CREATED, Json(run)).into_response(),
            _ => internal(),
        },
        Err(_) => internal(),
    }
}
