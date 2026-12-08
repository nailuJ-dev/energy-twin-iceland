// P0.5 real HTTP+SQLite+Python worker integration tests; run only in Cargo CI.
use super::*;
use axum::{
    body::{to_bytes, Body},
    http::Request,
};
use tower::ServiceExt;

async fn request(
    router: &Router,
    method: &str,
    uri: &str,
    payload: Option<serde_json::Value>,
) -> (StatusCode, serde_json::Value) {
    let body = payload
        .map(|v| Body::from(v.to_string()))
        .unwrap_or_else(Body::empty);
    let req = Request::builder()
        .method(method)
        .uri(uri)
        .header(header::HOST, "localhost:8080")
        .header(header::CONTENT_TYPE, "application/json")
        .body(body)
        .unwrap();
    let resp = router.clone().oneshot(req).await.unwrap();
    let status = resp.status();
    let bytes = to_bytes(resp.into_body(), 16 * 1024 * 1024).await.unwrap();
    (
        status,
        serde_json::from_slice(&bytes).unwrap_or(serde_json::Value::Null),
    )
}

#[tokio::test]
async fn paired_scenario_persistence_idempotence_scope_and_infeasible_variant() {
    let temp = tempfile::tempdir().unwrap();
    let db = database(temp.path().join("p05.sqlite").to_str().unwrap())
        .await
        .unwrap();
    let app = router(AppState::new(db), temp.path().to_str().unwrap());
    let (_, study) = request(
        &app,
        "POST",
        "/api/v1/studies",
        Some(serde_json::json!({
        "name":"Scenario test","currency":"ISK","timezone":"Atlantic/Reykjavik"})),
    )
    .await;
    let sid = study["id"].as_str().unwrap();
    let (_, source) = request(
        &app,
        "POST",
        &format!("/api/v1/studies/{sid}/sources"),
        Some(
            serde_json::json!({"name":"Flexible heat","kind":"geothermal","min_mwth":0.,
            "max_mwth":1000.,"variable_cost_per_mwhth":5.}),
        ),
    )
    .await;
    let src = source["id"].as_str().unwrap();
    let (code, dataset) = request(
        &app,
        "POST",
        &format!("/api/v1/studies/{sid}/datasets/synthetic"),
        Some(serde_json::json!({"name":"Scenario year","year":2025,"seed":7})),
    )
    .await;
    assert_eq!(code, StatusCode::CREATED);
    let did = dataset["id"].as_str().unwrap();
    let prefix = format!("/api/v1/studies/{sid}/scenarios");
    let payload = serde_json::json!({"dataset_id":did,"max_hours":24,"baseline_use_storage":false,
        "variant":{"kind":"demand_change","demand_multiplier":1.15}});
    let (code, first) = request(&app, "POST", &prefix, Some(payload.clone())).await;
    assert_eq!(code, StatusCode::CREATED, "{first}");
    assert_eq!(first["status"], "compared");
    assert_eq!(first["result"]["model_version"], "p0.5.0");
    assert_eq!(
        first["result"]["reference"]["hours"]
            .as_array()
            .unwrap()
            .len(),
        24
    );
    assert!(first["variable_cost_delta"].is_number());
    let (code, duplicate) = request(&app, "POST", &prefix, Some(payload)).await;
    assert_eq!(code, StatusCode::OK);
    assert_eq!(duplicate["id"], first["id"]);
    let rid = first["id"].as_str().unwrap();
    let (code, export) = request(&app, "GET", &format!("{prefix}/{rid}/export"), None).await;
    assert_eq!(code, StatusCode::OK);
    assert_eq!(export["input_sha256"], first["input_sha256"]);
    assert_eq!(
        request(
            &app,
            "GET",
            &format!("/api/v1/studies/another/scenarios/{rid}"),
            None
        )
        .await
        .0,
        StatusCode::NOT_FOUND
    );

    let outage = serde_json::json!({"dataset_id":did,"max_hours":24,"baseline_use_storage":false,
        "variant":{"kind":"partial_outage","source_id":src,"availability_fraction":0.,
            "start_hour":0,"duration_hours":24}});
    let (code, bad) = request(&app, "POST", &prefix, Some(outage)).await;
    assert_eq!(code, StatusCode::CREATED, "{bad}");
    assert_eq!(bad["status"], "not_strictly_comparable");
    assert_eq!(bad["variant_status"], "infeasible");
    assert!(bad["variable_cost_delta"].is_null());
    assert!(
        bad["result"]["variant"]["diagnostic"]["totals"]["unserved_mwhth"]
            .as_f64()
            .unwrap()
            > 0.
    );

    let invalid = serde_json::json!({"dataset_id":did,"max_hours":24,
        "variant":{"kind":"partial_outage","source_id":"other-study-source","availability_fraction":0.}});
    assert_eq!(
        request(&app, "POST", &prefix, Some(invalid)).await.0,
        StatusCode::UNPROCESSABLE_ENTITY
    );
}
