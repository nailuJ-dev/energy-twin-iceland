// Comprehensive P0.1 HTTP integration tests live in this module, running the actual
// Axum router and actual SQLite database (not database mocks).
use super::*;
use axum::{
    body::{to_bytes, Body},
    http::Request,
};
use tower::ServiceExt;

async fn app() -> (Router, tempfile::TempDir) {
    let dir = tempfile::tempdir().unwrap();
    let db = database(dir.path().join("test.sqlite").to_str().unwrap())
        .await
        .unwrap();
    (router(AppState::new(db), dir.path().to_str().unwrap()), dir)
}
async fn request(
    app: &Router,
    method: &str,
    url: &str,
    payload: Option<serde_json::Value>,
) -> (StatusCode, serde_json::Value) {
    let body = payload
        .map(|p| Body::from(serde_json::to_vec(&p).unwrap()))
        .unwrap_or_else(Body::empty);
    let req = Request::builder()
        .method(method)
        .uri(url)
        .header(header::HOST, "localhost:8080")
        .header(header::CONTENT_TYPE, "application/json")
        .body(body)
        .unwrap();
    let response = app.clone().oneshot(req).await.unwrap();
    let status = response.status();
    let bytes = to_bytes(response.into_body(), 1024 * 1024).await.unwrap();
    let value = serde_json::from_slice(&bytes).unwrap_or(serde_json::Value::Null);
    (status, value)
}
fn study() -> serde_json::Value {
    serde_json::json!({"name":"Reykjavik reference","currency":"ISK","timezone":"Atlantic/Reykjavik"})
}
fn source() -> serde_json::Value {
    serde_json::json!({"name":"Geothermal","kind":"geothermal","min_mwth":1.0,"max_mwth":8.0,"variable_cost_per_mwhth":120.0})
}

#[tokio::test]
async fn create_study_add_source_storage_and_export() {
    let (api, _tmp) = app().await;
    let (status, created) = request(&api, "POST", "/api/v1/studies", Some(study())).await;
    assert_eq!(status, StatusCode::CREATED);
    let id = created["id"].as_str().unwrap();
    let (status, src) = request(
        &api,
        "POST",
        &format!("/api/v1/studies/{id}/sources"),
        Some(source()),
    )
    .await;
    assert_eq!(status, StatusCode::CREATED);
    assert_eq!(src["max_mwth"], 8.0);
    let st = serde_json::json!({"capacity_mwhth":15.0,"charge_mwth":3.0,"discharge_mwth":3.0,"charge_efficiency":0.95,"discharge_efficiency":0.9,"initial_soc_mwhth":5.0});
    let (status, result) = request(
        &api,
        "PUT",
        &format!("/api/v1/studies/{id}/storage"),
        Some(st),
    )
    .await;
    assert_eq!(status, StatusCode::OK);
    assert_eq!(result["installed_capacity_mwth"], 8.0);
    assert_eq!(result["storage"]["initial_soc_mwhth"], 5.0);
    assert_eq!(result["simulation_status"], "heuristic_p03_available");
    let (status, export) =
        request(&api, "GET", &format!("/api/v1/studies/{id}/export"), None).await;
    assert_eq!(status, StatusCode::OK);
    assert_eq!(export["sources"].as_array().unwrap().len(), 1);
    let (status, _) = request(
        &api,
        "DELETE",
        &format!(
            "/api/v1/studies/{id}/sources/{}",
            src["id"].as_str().unwrap()
        ),
        None,
    )
    .await;
    assert_eq!(status, StatusCode::NO_CONTENT);
}
#[tokio::test]
async fn reject_unsafe_values_and_unknown_study() {
    let (api, _tmp) = app().await;
    let (_, created) = request(&api, "POST", "/api/v1/studies", Some(study())).await;
    let id = created["id"].as_str().unwrap();
    let mut bad = source();
    bad["max_mwth"] = serde_json::json!(-1.0);
    assert_eq!(
        request(
            &api,
            "POST",
            &format!("/api/v1/studies/{id}/sources"),
            Some(bad)
        )
        .await
        .0,
        StatusCode::UNPROCESSABLE_ENTITY
    );
    let mut bad = source();
    bad["min_mwth"] = serde_json::json!(9.0);
    assert_eq!(
        request(
            &api,
            "POST",
            &format!("/api/v1/studies/{id}/sources"),
            Some(bad)
        )
        .await
        .0,
        StatusCode::UNPROCESSABLE_ENTITY
    );
    let mut bad = study();
    bad["timezone"] = serde_json::json!("UTC plus one");
    assert_eq!(
        request(&api, "POST", "/api/v1/studies", Some(bad)).await.0,
        StatusCode::UNPROCESSABLE_ENTITY
    );
    assert_eq!(
        request(&api, "GET", "/api/v1/studies/missing", None)
            .await
            .0,
        StatusCode::NOT_FOUND
    );
    assert_eq!(
        request(
            &api,
            "POST",
            "/api/v1/studies/missing/sources",
            Some(source())
        )
        .await
        .0,
        StatusCode::NOT_FOUND
    );
    assert_eq!(
        request(
            &api,
            "DELETE",
            &format!("/api/v1/studies/{id}/sources/not-owned"),
            None
        )
        .await
        .0,
        StatusCode::NOT_FOUND
    );
}
#[tokio::test]
async fn reject_foreign_host_and_cross_origin() {
    let (api, _tmp) = app().await;
    let req = Request::builder()
        .method("GET")
        .uri("/api/v1/studies")
        .header(header::HOST, "bad.example")
        .body(Body::empty())
        .unwrap();
    assert_eq!(
        api.clone().oneshot(req).await.unwrap().status(),
        StatusCode::FORBIDDEN
    );
    let req = Request::builder()
        .method("POST")
        .uri("/api/v1/studies")
        .header(header::HOST, "localhost:8080")
        .header(header::ORIGIN, "http://evil.example")
        .header(header::CONTENT_TYPE, "application/json")
        .body(Body::from(study().to_string()))
        .unwrap();
    assert_eq!(
        api.oneshot(req).await.unwrap().status(),
        StatusCode::FORBIDDEN
    );
}
#[tokio::test]
async fn persists_across_pool_restart() {
    let dir = tempfile::tempdir().unwrap();
    let path = dir.path().join("restart.sqlite");
    let db = database(path.to_str().unwrap()).await.unwrap();
    let api = router(AppState::new(db.clone()), dir.path().to_str().unwrap());
    let (status, created) = request(&api, "POST", "/api/v1/studies", Some(study())).await;
    assert_eq!(status, StatusCode::CREATED);
    let id = created["id"].as_str().unwrap().to_owned();
    drop(api);
    db.close().await;
    let reopened = database(path.to_str().unwrap()).await.unwrap();
    let reopened_api = router(AppState::new(reopened), dir.path().to_str().unwrap());
    let (status, detail) =
        request(&reopened_api, "GET", &format!("/api/v1/studies/{id}"), None).await;
    assert_eq!(status, StatusCode::OK);
    assert_eq!(detail["study"]["name"], "Reykjavik reference");
}

#[tokio::test]
async fn p02_synthetic_persists_annual_series_and_is_scoped() {
    let (api, _temp) = app().await;
    let (_, created) = request(&api, "POST", "/api/v1/studies", Some(study())).await;
    let id = created["id"].as_str().unwrap();
    let path = format!("/api/v1/studies/{id}/datasets/synthetic");
    let (status, dataset) = request(
        &api,
        "POST",
        &path,
        Some(serde_json::json!({"name":"Reference 2024","year":2024,"seed":42})),
    )
    .await;
    assert_eq!(status, StatusCode::CREATED);
    assert_eq!(dataset["sample_count"], 8784);
    assert_eq!(dataset["gap_hours"], 0);
    assert_eq!(dataset["kind"], "synthetic");
    let did = dataset["id"].as_str().unwrap();
    let (status, series) = request(
        &api,
        "GET",
        &format!("/api/v1/studies/{id}/datasets/{did}/series?offset=8782&limit=2"),
        None,
    )
    .await;
    assert_eq!(status, StatusCode::OK);
    assert_eq!(series["samples"].as_array().unwrap().len(), 2);
    let (status, overview) = request(
        &api,
        "GET",
        &format!("/api/v1/studies/{id}/datasets/{did}/overview"),
        None,
    )
    .await;
    assert_eq!(status, StatusCode::OK);
    assert_eq!(overview["days"].as_array().unwrap().len(), 366);
    assert_eq!(
        request(
            &api,
            "GET",
            &format!("/api/v1/studies/not-this-study/datasets/{did}/overview"),
            None
        )
        .await
        .0,
        StatusCode::NOT_FOUND
    );
    assert_eq!(
        request(
            &api,
            "DELETE",
            &format!("/api/v1/studies/foreign-study/datasets/{did}"),
            None
        )
        .await
        .0,
        StatusCode::NOT_FOUND
    );
    assert_eq!(
        request(
            &api,
            "GET",
            &format!("/api/v1/studies/{id}/datasets/{did}/series?limit=10000"),
            None
        )
        .await
        .0,
        StatusCode::UNPROCESSABLE_ENTITY
    );
    assert_eq!(
        request(
            &api,
            "DELETE",
            &format!("/api/v1/studies/{id}/datasets/{did}"),
            None
        )
        .await
        .0,
        StatusCode::NO_CONTENT
    );
    assert_eq!(
        request(
            &api,
            "GET",
            &format!("/api/v1/studies/{id}/datasets/{did}/overview"),
            None
        )
        .await
        .0,
        StatusCode::NOT_FOUND
    );
}
#[tokio::test]
async fn p02_import_detects_gaps_preserves_user_source_as_unverified() {
    let (api, _temp) = app().await;
    let (_, created) = request(&api, "POST", "/api/v1/studies", Some(study())).await;
    let id = created["id"].as_str().unwrap();
    let csv="timestamp,demand_mwth,production_mwth,temperature_c,price_per_mwhth\n2025-01-01T01:00:00+01:00,5,4,1,10\n2025-01-01T04:00:00+01:00,6,4,60,10\n";
    let input = serde_json::json!({"name":"External example","filename":"input.csv","source_note":"Client supplied, unverified","csv":csv});
    let (status, dataset) = request(
        &api,
        "POST",
        &format!("/api/v1/studies/{id}/datasets/import"),
        Some(input),
    )
    .await;
    assert_eq!(status, StatusCode::CREATED);
    assert_eq!(dataset["sample_count"], 2);
    assert_eq!(dataset["gap_hours"], 2);
    assert_eq!(dataset["outlier_count"], 1);
    assert_eq!(dataset["kind"], "user_import_unverified");
    let did = dataset["id"].as_str().unwrap();
    let (status, series) = request(
        &api,
        "GET",
        &format!("/api/v1/studies/{id}/datasets/{did}/series"),
        None,
    )
    .await;
    assert_eq!(status, StatusCode::OK);
    assert_eq!(
        series["samples"][0]["timestamp_utc"],
        "2025-01-01T00:00:00Z"
    );
    assert_eq!(series["samples"][1]["flags"], "temperature_outlier");
}
#[tokio::test]
async fn p02_rejects_wrong_header_unzoned_and_duplicate_hours() {
    let (api, _temp) = app().await;
    let (_, created) = request(&api, "POST", "/api/v1/studies", Some(study())).await;
    let id = created["id"].as_str().unwrap();
    for csv in [
        "timestamp,demand_mwth\n2025-01-01T00:00:00Z,1\n2025-01-01T01:00:00Z,1\n",
        "timestamp,demand_mwth,production_mwth,temperature_c,price_per_mwhth\n2025-01-01T00:00:00,1,1,1,1\n2025-01-01T01:00:00Z,1,1,1,1\n",
        "timestamp,demand_mwth,production_mwth,temperature_c,price_per_mwhth\n2025-01-01T00:00:00Z,1,1,1,1\n2025-01-01T00:00:00Z,1,1,1,1\n",
    ] {
        let payload=serde_json::json!({"name":"Invalid","filename":"bad.csv","source_note":"","csv":csv});
        assert_eq!(request(&api,"POST",&format!("/api/v1/studies/{id}/datasets/import"),Some(payload)).await.0,StatusCode::UNPROCESSABLE_ENTITY);
    }
    let (_, listing) = request(&api, "GET", &format!("/api/v1/studies/{id}/datasets"), None).await;
    assert_eq!(listing.as_array().unwrap().len(), 0);
}

#[tokio::test]
async fn p03_real_python_simulation_and_idempotence() {
    let (api, _temp) = app().await;
    let (_, created) = request(&api, "POST", "/api/v1/studies", Some(study())).await;
    let id = created["id"].as_str().unwrap();
    let (status, _) = request(
        &api,
        "POST",
        &format!("/api/v1/studies/{id}/sources"),
        Some(source()),
    )
    .await;
    assert_eq!(status, StatusCode::CREATED);
    let (_, dataset) = request(
        &api,
        "POST",
        &format!("/api/v1/studies/{id}/datasets/synthetic"),
        Some(serde_json::json!({"name":"Annual", "year":2025,"seed":7})),
    )
    .await;
    let endpoint = format!("/api/v1/studies/{id}/simulations");
    let input = serde_json::json!({"dataset_id":dataset["id"],"max_hours":24,"use_storage":false});
    let (status, run) = request(&api, "POST", &endpoint, Some(input.clone())).await;
    assert_eq!(status, StatusCode::CREATED, "{run}");
    assert_eq!(run["result"]["hours"].as_array().unwrap().len(), 24);
    assert_eq!(
        run["result"]["assumptions"]["optimisation"],
        "not_performed"
    );
    let (status, replay) = request(&api, "POST", &endpoint, Some(input)).await;
    assert_eq!(status, StatusCode::OK);
    assert_eq!(run["id"], replay["id"]);
    let run_id = run["id"].as_str().unwrap();
    assert_eq!(
        request(&api, "GET", &format!("{endpoint}/{run_id}"), None)
            .await
            .0,
        StatusCode::OK
    );
    assert_eq!(
        request(
            &api,
            "GET",
            &format!("/api/v1/studies/foreign/simulations/{run_id}"),
            None
        )
        .await
        .0,
        StatusCode::NOT_FOUND
    );
}

#[tokio::test]
async fn rejects_cross_site_get_and_sets_security_headers() {
    let (api, _tmp) = app().await;
    let req = Request::builder()
        .method("GET")
        .uri("/api/v1/studies")
        .header(header::HOST, "localhost:8080")
        .header("sec-fetch-site", "cross-site")
        .body(Body::empty())
        .unwrap();
    assert_eq!(
        api.clone().oneshot(req).await.unwrap().status(),
        StatusCode::FORBIDDEN
    );
    let req = Request::builder()
        .method("GET")
        .uri("/api/v1/studies")
        .header(header::HOST, "localhost:8080")
        .body(Body::empty())
        .unwrap();
    let response = api.oneshot(req).await.unwrap();
    assert_eq!(response.status(), StatusCode::OK);
    assert_eq!(
        response.headers().get(header::CACHE_CONTROL).unwrap(),
        "no-store"
    );
    assert_eq!(
        response.headers().get("x-content-type-options").unwrap(),
        "nosniff"
    );
}

#[tokio::test]
async fn readiness_checks_live_database() {
    let dir = tempfile::tempdir().unwrap();
    let db = database(dir.path().join("test.sqlite").to_str().unwrap())
        .await
        .unwrap();
    let api = router(AppState::new(db.clone()), dir.path().to_str().unwrap());
    assert_eq!(request(&api, "GET", "/ready", None).await.0, StatusCode::OK);
    db.close().await;
    assert_eq!(
        request(&api, "GET", "/ready", None).await.0,
        StatusCode::SERVICE_UNAVAILABLE
    );
}

#[test]
fn rejects_corrupt_snapshots_and_limits_workers_per_instance() {
    use sha2::{Digest, Sha256};
    let input = "{\"a\":1}";
    let digest = format!("{:x}", Sha256::digest(input.as_bytes()));
    assert!(snapshot::decode(input, "{}", &digest).is_ok());
    assert!(snapshot::decode("{}", "{}", &digest).is_err());
    assert!(snapshot::decode(input, "not-json", &digest).is_err());
    let limit = tokio::sync::Semaphore::new(1);
    let p = worker::permit(&limit).unwrap();
    assert!(worker::permit(&limit).is_err());
    drop(p);
    assert!(worker::permit(&limit).is_ok());
}

#[tokio::test]
async fn unknown_api_and_missing_assets_are_not_successful_html() {
    let (api, temp) = app().await;
    std::fs::write(temp.path().join("index.html"), "<html>index</html>").unwrap();
    assert_eq!(request(&api, "GET", "/", None).await.0, StatusCode::OK);
    assert_eq!(
        request(&api, "GET", "/api/v1/nonexistent", None).await.0,
        StatusCode::NOT_FOUND
    );
    assert_eq!(
        request(&api, "GET", "/assets/missing.js", None).await.0,
        StatusCode::NOT_FOUND
    );
}
