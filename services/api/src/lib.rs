//! Local-only P0.1–P0.5 thermal study, ingestion, reference dispatch and HiGHS optimization API.
//! Not calibrated for industrial control, and intentionally not remotely exposed.
use axum::{
    extract::{DefaultBodyLimit, Path, State},
    http::{header, HeaderMap, HeaderValue, Request, StatusCode},
    middleware::{self, Next},
    response::{IntoResponse, Response},
    routing::{get, post, put},
    Json, Router,
};
use serde::{Deserialize, Serialize};
use sqlx::{
    sqlite::{SqliteConnectOptions, SqlitePoolOptions},
    SqlitePool,
};
use std::{path::Path as FsPath, time::Duration};
use tower_http::services::ServeDir;
use uuid::Uuid;
mod data;
mod optimization;
mod reports;
mod scenarios;
mod simulation;
mod snapshot;
mod worker;

#[derive(Clone)]
pub struct AppState {
    pub db: SqlitePool,
    worker_limit: std::sync::Arc<tokio::sync::Semaphore>,
}
impl AppState {
    pub fn new(db: SqlitePool) -> Self {
        Self {
            db,
            worker_limit: std::sync::Arc::new(tokio::sync::Semaphore::new(1)),
        }
    }
}

#[derive(Debug, Serialize)]
struct ApiError {
    code: &'static str,
    message: &'static str,
}

fn error(status: StatusCode, code: &'static str, message: &'static str) -> Response {
    (status, Json(ApiError { code, message })).into_response()
}
fn bad_request(message: &'static str) -> Response {
    error(
        StatusCode::UNPROCESSABLE_ENTITY,
        "validation_error",
        message,
    )
}
fn internal() -> Response {
    error(
        StatusCode::INTERNAL_SERVER_ERROR,
        "database_error",
        "Operation failed",
    )
}
fn missing() -> Response {
    error(
        StatusCode::NOT_FOUND,
        "not_found",
        "Study or source not found",
    )
}
fn text_valid(s: &str) -> bool {
    !s.trim().is_empty() && s.len() <= 120 && !s.chars().any(|c| c.is_control())
}
fn nonneg(n: f64) -> bool {
    n.is_finite() && n >= 0. && n <= 1_000_000.
}
fn positive(n: f64) -> bool {
    nonneg(n) && n > 0.
}

#[derive(Debug, Serialize, Deserialize, sqlx::FromRow)]
pub struct Study {
    pub id: String,
    pub name: String,
    pub currency: String,
    pub timezone: String,
    pub created_at: String,
}
#[derive(Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct NewStudy {
    pub name: String,
    pub currency: String,
    pub timezone: String,
}
#[derive(Debug, Serialize, Deserialize, sqlx::FromRow)]
pub struct Source {
    pub id: String,
    pub study_id: String,
    pub name: String,
    pub kind: String,
    pub min_mwth: f64,
    pub max_mwth: f64,
    pub variable_cost_per_mwhth: f64,
    pub created_at: String,
}
#[derive(Debug, Deserialize, Serialize)]
#[serde(deny_unknown_fields)]
pub struct NewSource {
    pub name: String,
    pub kind: String,
    pub min_mwth: f64,
    pub max_mwth: f64,
    pub variable_cost_per_mwhth: f64,
}
#[derive(Debug, Serialize, Deserialize, sqlx::FromRow)]
pub struct Storage {
    pub study_id: String,
    pub capacity_mwhth: f64,
    pub charge_mwth: f64,
    pub discharge_mwth: f64,
    pub charge_efficiency: f64,
    pub discharge_efficiency: f64,
    pub initial_soc_mwhth: f64,
}
#[derive(Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct NewStorage {
    pub capacity_mwhth: f64,
    pub charge_mwth: f64,
    pub discharge_mwth: f64,
    pub charge_efficiency: f64,
    pub discharge_efficiency: f64,
    pub initial_soc_mwhth: f64,
}
#[derive(Debug, Serialize)]
pub struct StudyDetail {
    pub schema_version: u8,
    pub study: Study,
    pub sources: Vec<Source>,
    pub storage: Option<Storage>,
    pub installed_capacity_mwth: f64,
    pub simulation_status: &'static str,
    pub data_origin: &'static str,
}

pub async fn database(path: &str) -> Result<SqlitePool, Box<dyn std::error::Error + Send + Sync>> {
    if path != ":memory:" {
        if let Some(parent) = FsPath::new(path).parent() {
            if !parent.as_os_str().is_empty() {
                std::fs::create_dir_all(parent)?;
            }
        }
    }
    let options = SqliteConnectOptions::new()
        .filename(path)
        .create_if_missing(true)
        .foreign_keys(true)
        .busy_timeout(Duration::from_secs(5))
        .journal_mode(if path == ":memory:" {
            sqlx::sqlite::SqliteJournalMode::Memory
        } else {
            sqlx::sqlite::SqliteJournalMode::Wal
        });
    let pool = SqlitePoolOptions::new()
        .max_connections(1)
        .connect_with(options)
        .await?;
    sqlx::migrate!("./migrations").run(&pool).await?;
    Ok(pool)
}

pub fn router(state: AppState, static_dir: &str) -> Router {
    let static_root = FsPath::new(static_dir);
    Router::new()
        .route("/health", get(|| async { StatusCode::OK }))
        .route("/ready", get(ready))
        .route("/api/v1/studies", get(list_studies).post(create_study))
        .route("/api/v1/studies/{study_id}", get(read_study))
        .route("/api/v1/studies/{study_id}/sources", post(create_source))
        .route(
            "/api/v1/studies/{study_id}/sources/{source_id}",
            axum::routing::delete(delete_source),
        )
        .route("/api/v1/studies/{study_id}/storage", put(upsert_storage))
        .route("/api/v1/studies/{study_id}/export", get(export_study))
        .route(
            "/api/v1/studies/{study_id}/simulations",
            get(simulation::list).post(simulation::create),
        )
        .route(
            "/api/v1/studies/{study_id}/simulations/{run_id}",
            get(simulation::read),
        )
        .route(
            "/api/v1/studies/{study_id}/simulations/{run_id}/export",
            get(simulation::export),
        )
        .route(
            "/api/v1/studies/{study_id}/optimizations",
            get(optimization::list).post(optimization::create),
        )
        .route(
            "/api/v1/studies/{study_id}/optimizations/{run_id}",
            get(optimization::read),
        )
        .route(
            "/api/v1/studies/{study_id}/optimizations/{run_id}/export",
            get(optimization::export),
        )
        .route(
            "/api/v1/studies/{study_id}/scenarios",
            get(scenarios::list).post(scenarios::create),
        )
        .route(
            "/api/v1/studies/{study_id}/scenarios/{run_id}",
            get(scenarios::read),
        )
        .route(
            "/api/v1/studies/{study_id}/scenarios/{run_id}/export",
            get(scenarios::export),
        )
        .route(
            "/api/v1/studies/{study_id}/scenarios/{run_id}/report.html",
            get(reports::html),
        )
        .route(
            "/api/v1/studies/{study_id}/scenarios/{run_id}/report.pdf",
            get(reports::pdf),
        )
        .route(
            "/api/v1/studies/{study_id}/scenarios/{run_id}/report.csv",
            get(reports::csv),
        )
        .route(
            "/api/v1/studies/{study_id}/scenarios/{run_id}/report-manifest.json",
            get(reports::manifest),
        )
        .route("/api/v1/studies/{study_id}/datasets", get(data::list))
        .route(
            "/api/v1/studies/{study_id}/datasets/synthetic",
            post(data::generate),
        )
        .route(
            "/api/v1/studies/{study_id}/datasets/import",
            post(data::import_csv),
        )
        .route(
            "/api/v1/studies/{study_id}/datasets/{dataset_id}",
            axum::routing::delete(data::delete_dataset),
        )
        .route(
            "/api/v1/studies/{study_id}/datasets/{dataset_id}/series",
            get(data::series),
        )
        .route(
            "/api/v1/studies/{study_id}/datasets/{dataset_id}/overview",
            get(data::overview),
        )
        .route(
            "/api/v1/studies/{study_id}/datasets/{dataset_id}/raw",
            get(data::raw_csv),
        )
        .fallback_service(ServeDir::new(static_root))
        .layer(DefaultBodyLimit::max(2 * 1024 * 1024))
        .layer(middleware::from_fn(restrict_browser_origin))
        .with_state(state)
}

// An explicit local-only HTTP Host allowlist prevents DNS-rebinding access.
// A non-loopback deployment must add authenticated sessions, TLS and a separate threat review.
async fn restrict_browser_origin(req: Request<axum::body::Body>, next: Next) -> Response {
    let host = req
        .headers()
        .get(header::HOST)
        .and_then(|v| v.to_str().ok())
        .unwrap_or("");
    let allowed = ["localhost", "127.0.0.1", "[::1]"].iter().any(|name| {
        host == *name
            || host
                .strip_prefix(&format!("{name}:"))
                .and_then(|p| p.parse::<u16>().ok())
                .is_some()
    });
    if !allowed {
        return error(StatusCode::FORBIDDEN, "invalid_host", "Localhost required");
    }
    // Reject cross-site subresource requests, including expensive GET reports.
    if req
        .headers()
        .get("sec-fetch-site")
        .is_some_and(|v| v == "cross-site")
    {
        return error(
            StatusCode::FORBIDDEN,
            "cross_site",
            "Cross-site request forbidden",
        );
    }
    {
        if let Some(origin) = req.headers().get(header::ORIGIN) {
            let expected = format!("http://{host}");
            if origin.to_str().ok() != Some(expected.as_str()) {
                return error(
                    StatusCode::FORBIDDEN,
                    "invalid_origin",
                    "Same-origin request required",
                );
            }
        }
    }
    let mut response = next.run(req).await;
    let headers = response.headers_mut();
    headers.insert(header::CACHE_CONTROL, HeaderValue::from_static("no-store"));
    headers.insert(
        header::HeaderName::from_static("x-content-type-options"),
        HeaderValue::from_static("nosniff"),
    );
    headers.insert(
        header::HeaderName::from_static("x-frame-options"),
        HeaderValue::from_static("DENY"),
    );
    headers.insert(
        header::HeaderName::from_static("referrer-policy"),
        HeaderValue::from_static("no-referrer"),
    );
    // Respect stricter per-format policies (especially sandboxed report HTML).
    if !headers.contains_key("content-security-policy") {
        headers.insert(header::HeaderName::from_static("content-security-policy"), HeaderValue::from_static("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"));
    }
    response
}

async fn ready(State(state): State<AppState>) -> StatusCode {
    match tokio::time::timeout(
        Duration::from_secs(2),
        sqlx::query_scalar::<_, i64>("SELECT 1").fetch_one(&state.db),
    )
    .await
    {
        Ok(Ok(1)) => StatusCode::OK,
        _ => StatusCode::SERVICE_UNAVAILABLE,
    }
}

async fn list_studies(State(state): State<AppState>) -> Response {
    match sqlx::query_as::<_, Study>("SELECT * FROM studies ORDER BY created_at DESC,id DESC")
        .fetch_all(&state.db)
        .await
    {
        Ok(s) => Json(s).into_response(),
        Err(_) => internal(),
    }
}
async fn create_study(State(state): State<AppState>, Json(input): Json<NewStudy>) -> Response {
    if !text_valid(&input.name)
        || input.currency.len() != 3
        || !input.currency.chars().all(|c| c.is_ascii_uppercase())
        || input.timezone.parse::<chrono_tz::Tz>().is_err()
    {
        return bad_request("Name, 3-letter uppercase currency and IANA timezone are required");
    }
    let id = Uuid::new_v4().to_string();
    if sqlx::query("INSERT INTO studies(id,name,currency,timezone) VALUES(?,?,?,?)")
        .bind(&id)
        .bind(input.name.trim())
        .bind(&input.currency)
        .bind(&input.timezone)
        .execute(&state.db)
        .await
        .is_err()
    {
        return internal();
    }
    match sqlx::query_as::<_, Study>("SELECT * FROM studies WHERE id=?")
        .bind(id)
        .fetch_one(&state.db)
        .await
    {
        Ok(v) => (StatusCode::CREATED, Json(v)).into_response(),
        Err(_) => internal(),
    }
}
async fn load_detail(db: &SqlitePool, id: &str) -> Result<Option<StudyDetail>, sqlx::Error> {
    let mut tx = db.begin().await?;
    let Some(study) = sqlx::query_as::<_, Study>("SELECT * FROM studies WHERE id=?")
        .bind(id)
        .fetch_optional(&mut *tx)
        .await?
    else {
        return Ok(None);
    };
    let sources = sqlx::query_as::<_, Source>(
        "SELECT * FROM sources WHERE study_id=? ORDER BY created_at,id",
    )
    .bind(id)
    .fetch_all(&mut *tx)
    .await?;
    let storage = sqlx::query_as::<_, Storage>("SELECT * FROM thermal_storage WHERE study_id=?")
        .bind(id)
        .fetch_optional(&mut *tx)
        .await?;
    tx.commit().await?;
    let installed_capacity_mwth = sources.iter().map(|s| s.max_mwth).sum();
    Ok(Some(StudyDetail {
        schema_version: 1,
        study,
        sources,
        storage,
        installed_capacity_mwth,
        simulation_status: "heuristic_p03_available",
        data_origin: "user_configuration",
    }))
}
async fn read_study(State(state): State<AppState>, Path(id): Path<String>) -> Response {
    match load_detail(&state.db, &id).await {
        Ok(Some(d)) => Json(d).into_response(),
        Ok(None) => missing(),
        Err(_) => internal(),
    }
}
async fn create_source(
    State(state): State<AppState>,
    Path(study_id): Path<String>,
    Json(input): Json<NewSource>,
) -> Response {
    if !text_valid(&input.name)
        || !["geothermal", "boiler", "heat_pump", "other"].contains(&input.kind.as_str())
        || !nonneg(input.min_mwth)
        || !positive(input.max_mwth)
        || input.min_mwth > input.max_mwth
        || !nonneg(input.variable_cost_per_mwhth)
    {
        return bad_request(
            "Invalid source: use MWth, non-negative cost per MWhth, and min <= max",
        );
    }
    let found: Option<(String,)> = match sqlx::query_as("SELECT id FROM studies WHERE id=?")
        .bind(&study_id)
        .fetch_optional(&state.db)
        .await
    {
        Ok(s) => s,
        Err(_) => return internal(),
    };
    if found.is_none() {
        return missing();
    }
    let id = Uuid::new_v4().to_string();
    let inserted = match sqlx::query("INSERT INTO sources(id,study_id,name,kind,min_mwth,max_mwth,variable_cost_per_mwhth) SELECT ?,?,?,?,?,?,? WHERE (SELECT COUNT(*) FROM sources WHERE study_id=?) < 64")
        .bind(&id).bind(&study_id).bind(input.name.trim()).bind(&input.kind)
        .bind(input.min_mwth).bind(input.max_mwth).bind(input.variable_cost_per_mwhth).bind(&study_id)
        .execute(&state.db).await { Ok(done)=>done.rows_affected(),Err(_)=>return internal() };
    if inserted == 0 {
        return bad_request("Maximum 64 sources per study");
    }
    match sqlx::query_as::<_, Source>("SELECT * FROM sources WHERE id=?")
        .bind(id)
        .fetch_one(&state.db)
        .await
    {
        Ok(v) => (StatusCode::CREATED, Json(v)).into_response(),
        Err(_) => internal(),
    }
}
async fn delete_source(
    State(state): State<AppState>,
    Path((study_id, source_id)): Path<(String, String)>,
) -> Response {
    match sqlx::query("DELETE FROM sources WHERE study_id=? AND id=?")
        .bind(study_id)
        .bind(source_id)
        .execute(&state.db)
        .await
    {
        Ok(done) if done.rows_affected() == 1 => StatusCode::NO_CONTENT.into_response(),
        Ok(_) => missing(),
        Err(_) => internal(),
    }
}
async fn upsert_storage(
    State(state): State<AppState>,
    Path(study_id): Path<String>,
    Json(input): Json<NewStorage>,
) -> Response {
    if !positive(input.capacity_mwhth)
        || !positive(input.charge_mwth)
        || !positive(input.discharge_mwth)
        || !positive(input.charge_efficiency)
        || input.charge_efficiency < 0.0001
        || input.charge_efficiency > 1.
        || !positive(input.discharge_efficiency)
        || input.discharge_efficiency < 0.0001
        || input.discharge_efficiency > 1.
        || !nonneg(input.initial_soc_mwhth)
        || input.initial_soc_mwhth > input.capacity_mwhth
    {
        return bad_request("Storage values must be finite, positive and physically consistent");
    }
    let exists: Option<(String,)> = match sqlx::query_as("SELECT id FROM studies WHERE id=?")
        .bind(&study_id)
        .fetch_optional(&state.db)
        .await
    {
        Ok(v) => v,
        Err(_) => return internal(),
    };
    if exists.is_none() {
        return missing();
    }
    let query = "INSERT INTO thermal_storage(study_id,capacity_mwhth,charge_mwth,discharge_mwth,charge_efficiency,discharge_efficiency,initial_soc_mwhth) VALUES(?,?,?,?,?,?,?) ON CONFLICT(study_id) DO UPDATE SET capacity_mwhth=excluded.capacity_mwhth,charge_mwth=excluded.charge_mwth,discharge_mwth=excluded.discharge_mwth,charge_efficiency=excluded.charge_efficiency,discharge_efficiency=excluded.discharge_efficiency,initial_soc_mwhth=excluded.initial_soc_mwhth";
    if sqlx::query(query)
        .bind(&study_id)
        .bind(input.capacity_mwhth)
        .bind(input.charge_mwth)
        .bind(input.discharge_mwth)
        .bind(input.charge_efficiency)
        .bind(input.discharge_efficiency)
        .bind(input.initial_soc_mwhth)
        .execute(&state.db)
        .await
        .is_err()
    {
        return internal();
    }
    read_study(State(state), Path(study_id)).await
}
async fn export_study(State(state): State<AppState>, Path(id): Path<String>) -> Response {
    match load_detail(&state.db, &id).await {
        Ok(Some(d)) => {
            let mut headers = HeaderMap::new();
            headers.insert(
                header::CONTENT_DISPOSITION,
                HeaderValue::from_str(&format!("attachment; filename=energytwin-{id}.json"))
                    .unwrap_or(HeaderValue::from_static("attachment")),
            );
            headers.insert(header::CACHE_CONTROL, HeaderValue::from_static("no-store"));
            (headers, Json(d)).into_response()
        }
        Ok(None) => missing(),
        Err(_) => internal(),
    }
}

#[cfg(test)]
mod tests;
#[cfg(test)]
mod tests_p03;
#[cfg(test)]
mod tests_p04;
#[cfg(test)]
mod tests_p05;
#[cfg(test)]
mod tests_p06;
