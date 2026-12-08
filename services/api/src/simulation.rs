//! Canonical Python thermal reference simulator: not an optimizer.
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
const VERSION: &str = "p0.3.0";
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct RequestBody {
    dataset_id: String,
    max_hours: usize,
    #[serde(default)]
    allow_flagged_data: bool,
    #[serde(default = "yes")]
    use_storage: bool,
}
fn yes() -> bool {
    true
}
#[derive(Serialize, FromRow)]
pub struct RunMeta {
    id: String,
    study_id: String,
    dataset_id: String,
    dataset_sha256: String,
    input_sha256: String,
    engine_sha256: String,
    model_version: String,
    status: String,
    sample_count: i64,
    unserved_mwhth: f64,
    variable_cost: f64,
    created_at: String,
}
#[derive(Serialize)]
struct RunDetail {
    #[serde(flatten)]
    meta: RunMeta,
    input: serde_json::Value,
    result: serde_json::Value,
}
const META:&str="SELECT id,study_id,dataset_id,dataset_sha256,input_sha256,engine_sha256,model_version,status,sample_count,unserved_mwhth,variable_cost,created_at FROM simulation_runs";
fn worker_path() -> PathBuf {
    env::var_os("ENERGYTWIN_SOLVER_PATH")
        .map(PathBuf::from)
        .unwrap_or_else(|| {
            PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../services/solver/thermal.py")
        })
}
async fn fetch_detail(
    db: &SqlitePool,
    study: &str,
    id: &str,
) -> Result<Option<RunDetail>, sqlx::Error> {
    let meta = sqlx::query_as::<_, RunMeta>(&format!("{META} WHERE study_id=? AND id=?"))
        .bind(study)
        .bind(id)
        .fetch_optional(db)
        .await?;
    let Some(meta) = meta else { return Ok(None) };
    let (input_json, result_json): (String, String) = sqlx::query_as(
        "SELECT input_json,result_json FROM simulation_runs WHERE study_id=? AND id=?",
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
pub async fn list(State(state): State<AppState>, Path(study): Path<String>) -> Response {
    let known: Result<Option<(String,)>, _> = sqlx::query_as("SELECT id FROM studies WHERE id=?")
        .bind(&study)
        .fetch_optional(&state.db)
        .await;
    match known {
        Ok(None) => return missing(),
        Err(_) => return internal(),
        _ => {}
    }
    match sqlx::query_as::<_, RunMeta>(&format!(
        "{META} WHERE study_id=? ORDER BY created_at DESC,id DESC LIMIT 25"
    ))
    .bind(study)
    .fetch_all(&state.db)
    .await
    {
        Ok(rows) => Json(rows).into_response(),
        Err(_) => internal(),
    }
}
pub async fn read(
    State(state): State<AppState>,
    Path((study, id)): Path<(String, String)>,
) -> Response {
    match fetch_detail(&state.db, &study, &id).await {
        Ok(Some(run)) => Json(run).into_response(),
        Ok(None) => missing(),
        Err(_) => internal(),
    }
}
pub async fn export(
    State(state): State<AppState>,
    Path((study, id)): Path<(String, String)>,
) -> Response {
    match fetch_detail(&state.db, &study, &id).await {
        Ok(Some(run)) => {
            let mut headers = HeaderMap::new();
            headers.insert(
                header::CONTENT_DISPOSITION,
                HeaderValue::from_str(&format!("attachment; filename=energytwin-run-{id}.json"))
                    .unwrap_or(HeaderValue::from_static("attachment")),
            );
            headers.insert(header::CACHE_CONTROL, HeaderValue::from_static("no-store"));
            (headers, Json(run)).into_response()
        }
        Ok(None) => missing(),
        Err(_) => internal(),
    }
}
async fn invoke(input: &[u8], worker: &PathBuf) -> Result<serde_json::Value, Response> {
    let output = super::worker::run(input, worker, &[], 30, 48 * 1024 * 1024).await?;
    let value: serde_json::Value = serde_json::from_slice(&output).map_err(|_| internal())?;
    if value["model_version"] != VERSION
        || !matches!(value["status"].as_str(), Some("feasible" | "infeasible"))
    {
        return Err(internal());
    }
    Ok(value)
}
pub async fn create(
    State(state): State<AppState>,
    Path(study_id): Path<String>,
    Json(request): Json<RequestBody>,
) -> Response {
    if request.dataset_id.is_empty() || ![24, 168, 8784].contains(&request.max_hours) {
        return bad_request("Dataset ID and horizon 24,168 or 8784 hours required");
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
    let input = serde_json::json!({"model_version":VERSION,"study_id":study.id,"dataset_id":request.dataset_id,"dataset_sha256":quality.sha256,"dataset_kind":quality.kind,"currency":study.currency,"allow_flagged_data":request.allow_flagged_data,"use_storage":request.use_storage,"sources":sources,"storage":storage,"hours":hours});
    let bytes = match serde_json::to_vec(&input) {
        Ok(v) => v,
        Err(_) => return internal(),
    };
    let digest = format!("{:x}", Sha256::digest(&bytes));
    let worker = worker_path();
    let source = match tokio::fs::read(&worker).await {
        Ok(v) => v,
        Err(_) => {
            return super::error(
                StatusCode::SERVICE_UNAVAILABLE,
                "worker_unavailable",
                "Worker source missing",
            )
        }
    };
    let engine = format!("{:x}", Sha256::digest(&source));
    match sqlx::query_as::<_, (String,)>(
        "SELECT id FROM simulation_runs WHERE study_id=? AND input_sha256=? AND engine_sha256=?",
    )
    .bind(&study_id)
    .bind(&digest)
    .bind(&engine)
    .fetch_optional(&state.db)
    .await
    {
        Ok(Some((id,))) => {
            return match fetch_detail(&state.db, &study_id, &id).await {
                Ok(Some(r)) => Json(r).into_response(),
                _ => internal(),
            }
        }
        Err(_) => return internal(),
        _ => {}
    }
    let count: Result<(i64,), _> =
        sqlx::query_as("SELECT COUNT(*) FROM simulation_runs WHERE study_id=?")
            .bind(&study_id)
            .fetch_one(&state.db)
            .await;
    match count {
        Ok((n,)) if n >= 25 => return bad_request("Maximum 25 saved runs per study"),
        Err(_) => return internal(),
        _ => {}
    }
    let result = match invoke(&bytes, &worker).await {
        Ok(v) => v,
        Err(resp) => return resp,
    };
    let status = result["status"].as_str().unwrap_or("infeasible");
    let unmet = result["totals"]["unserved_mwhth"].as_f64().unwrap_or(-1.);
    let cost = result["totals"]["variable_cost"].as_f64().unwrap_or(-1.);
    if !unmet.is_finite() || !cost.is_finite() || unmet < 0. || cost < 0. {
        return internal();
    }
    let output = match serde_json::to_string(&result) {
        Ok(v) => v,
        Err(_) => return internal(),
    };
    let id = Uuid::new_v4().to_string();
    let save=sqlx::query("INSERT OR IGNORE INTO simulation_runs(id,study_id,dataset_id,dataset_sha256,input_sha256,engine_sha256,model_version,status,sample_count,unserved_mwhth,variable_cost,input_json,result_json) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)")
  .bind(&id).bind(&study_id).bind(&request.dataset_id).bind(&quality.sha256).bind(&digest).bind(&engine).bind(VERSION).bind(status).bind(hours.len() as i64).bind(unmet).bind(cost).bind(String::from_utf8_lossy(&bytes).as_ref()).bind(output).execute(&state.db).await;
    if save.is_err() {
        return internal();
    }
    match sqlx::query_as::<_, (String,)>(
        "SELECT id FROM simulation_runs WHERE study_id=? AND input_sha256=? AND engine_sha256=?",
    )
    .bind(&study_id)
    .bind(&digest)
    .bind(&engine)
    .fetch_one(&state.db)
    .await
    {
        Ok((actual,)) => match fetch_detail(&state.db, &study_id, &actual).await {
            Ok(Some(r)) => (StatusCode::CREATED, Json(r)).into_response(),
            _ => internal(),
        },
        Err(_) => internal(),
    }
}
