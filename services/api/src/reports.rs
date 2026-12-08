//! P0.6 read-only, offline exports from immutable P0.5 scenario snapshots.
//! Never recomputes plant decisions, invents ROI, or modifies saved runs.
use super::{internal, missing, AppState, Study};
use axum::{
    extract::{Path, State},
    http::{header, HeaderMap, HeaderName, HeaderValue, StatusCode},
    response::{IntoResponse, Response},
};
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use sqlx::{Row, SqlitePool};
use std::{env, path::PathBuf};

async fn bundle(
    db: &SqlitePool,
    study_id: &str,
    run_id: &str,
) -> Result<Option<Value>, sqlx::Error> {
    let study = sqlx::query_as::<_, Study>("SELECT * FROM studies WHERE id=?")
        .bind(study_id)
        .fetch_optional(db)
        .await?;
    let Some(study) = study else { return Ok(None) };
    let row = sqlx::query(
        "SELECT id,study_id,dataset_id,dataset_sha256,input_sha256,engine_sha256,model_version,scenario_kind,status,sample_count,created_at,input_json,result_json FROM scenario_runs WHERE study_id=? AND id=?",
    )
    .bind(study_id)
    .bind(run_id)
    .fetch_optional(db)
    .await?;
    let Some(row) = row else { return Ok(None) };
    let original_input: String = row.try_get("input_json")?;
    let stored_input_sha: String = row.try_get("input_sha256")?;
    if format!("{:x}", Sha256::digest(original_input.as_bytes())) != stored_input_sha {
        return Err(sqlx::Error::Decode(Box::new(std::io::Error::new(
            std::io::ErrorKind::InvalidData,
            "Stored scenario input integrity check failed",
        ))));
    }
    let input: Value = serde_json::from_str(&original_input).map_err(|_| {
        sqlx::Error::Decode(Box::new(std::io::Error::new(
            std::io::ErrorKind::InvalidData,
            "Invalid stored input JSON",
        )))
    })?;
    let result: Value = serde_json::from_str(row.try_get("result_json")?).map_err(|_| {
        sqlx::Error::Decode(Box::new(std::io::Error::new(
            std::io::ErrorKind::InvalidData,
            "Invalid stored result JSON",
        )))
    })?;
    Ok(Some(json!({
        "schema_version": "p0.6.0",
        "study": {"id": study.id, "name": study.name, "currency": study.currency, "timezone": study.timezone},
        "run": {
            "id": row.try_get::<String, _>("id")?,
            "study_id": row.try_get::<String, _>("study_id")?,
            "dataset_id": row.try_get::<String, _>("dataset_id")?,
            "dataset_sha256": row.try_get::<String, _>("dataset_sha256")?,
            "input_sha256": row.try_get::<String, _>("input_sha256")?,
            "engine_sha256": row.try_get::<String, _>("engine_sha256")?,
            "model_version": row.try_get::<String, _>("model_version")?,
            "scenario_kind": row.try_get::<String, _>("scenario_kind")?,
            "status": row.try_get::<String, _>("status")?,
            "sample_count": row.try_get::<i64, _>("sample_count")?,
            "created_at": row.try_get::<String, _>("created_at")?,
            "input": input, "result": result
        }
    })))
}

fn renderer_path() -> PathBuf {
    env::var_os("ENERGYTWIN_REPORT_PATH")
        .map(PathBuf::from)
        .unwrap_or_else(|| {
            PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("../../services/reports/render.py")
        })
}

async fn run_renderer(input: Vec<u8>, mode: &'static str) -> Result<Vec<u8>, Response> {
    let worker = renderer_path();
    let output =
        super::worker::run(&input, &worker, &["--format", mode], 30, 12 * 1024 * 1024).await?;
    let valid = match mode {
        "pdf" => output.starts_with(b"%PDF-"),
        "html" => output.starts_with(b"<!doctype html>"),
        "csv" => output.starts_with(b"timestamp_utc,"),
        "manifest" => {
            serde_json::from_slice::<Value>(&output)
                .ok()
                .and_then(|v| v.get("schema_version").cloned())
                == Some(Value::from("p0.6.0"))
        }
        _ => false,
    };
    if !valid {
        return Err(internal());
    }
    Ok(output)
}

async fn deliver(
    state: AppState,
    study_id: String,
    run_id: String,
    mode: &'static str,
) -> Response {
    let _permit = match super::worker::permit(&state.worker_limit) {
        Ok(v) => v,
        Err(response) => return response,
    };
    let value = match bundle(&state.db, &study_id, &run_id).await {
        Ok(Some(v)) => v,
        Ok(None) => return missing(),
        Err(_) => return internal(),
    };
    let input = match serde_json::to_vec(&value) {
        Ok(v) => v,
        Err(_) => return internal(),
    };
    if input.len() > 24 * 1024 * 1024 {
        return super::error(
            StatusCode::PAYLOAD_TOO_LARGE,
            "report_limit",
            "Report snapshot too large",
        );
    }
    let bytes = match run_renderer(input, mode).await {
        Ok(v) => v,
        Err(response) => return response,
    };
    let (mime, extension) = match mode {
        "html" => ("text/html; charset=utf-8", "html"),
        "pdf" => ("application/pdf", "pdf"),
        "csv" => ("text/csv; charset=utf-8", "csv"),
        "manifest" => ("application/json", "json"),
        _ => return internal(),
    };
    let mut headers = HeaderMap::new();
    headers.insert(header::CONTENT_TYPE, HeaderValue::from_static(mime));
    headers.insert(header::CACHE_CONTROL, HeaderValue::from_static("no-store"));
    headers.insert(
        HeaderName::from_static("x-content-type-options"),
        HeaderValue::from_static("nosniff"),
    );
    headers.insert(
        HeaderName::from_static("referrer-policy"),
        HeaderValue::from_static("no-referrer"),
    );
    if mode == "html" {
        // Even if the worker ever outputs unsafe HTML, the browser cannot execute it.
        headers.insert(
            HeaderName::from_static("content-security-policy"),
            HeaderValue::from_static("sandbox; default-src 'none'; style-src 'unsafe-inline'"),
        );
    } else {
        headers.insert(
            header::CONTENT_DISPOSITION,
            HeaderValue::from_str(&format!(
                "attachment; filename=energytwin-report-{run_id}.{extension}"
            ))
            .unwrap_or(HeaderValue::from_static("attachment")),
        );
    }
    (headers, bytes).into_response()
}

pub async fn html(
    State(state): State<AppState>,
    Path((study_id, run_id)): Path<(String, String)>,
) -> Response {
    deliver(state, study_id, run_id, "html").await
}
pub async fn pdf(
    State(state): State<AppState>,
    Path((study_id, run_id)): Path<(String, String)>,
) -> Response {
    deliver(state, study_id, run_id, "pdf").await
}
pub async fn csv(
    State(state): State<AppState>,
    Path((study_id, run_id)): Path<(String, String)>,
) -> Response {
    deliver(state, study_id, run_id, "csv").await
}
pub async fn manifest(
    State(state): State<AppState>,
    Path((study_id, run_id)): Path<(String, String)>,
) -> Response {
    deliver(state, study_id, run_id, "manifest").await
}
