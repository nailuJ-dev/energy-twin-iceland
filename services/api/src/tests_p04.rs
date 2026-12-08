// P0.4 real Axum + SQLite + SciPy/HiGHS worker HTTP integration tests.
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
    let contents = to_bytes(resp.into_body(), 16 * 1024 * 1024).await.unwrap();
    let decoded = serde_json::from_slice(&contents).unwrap_or(serde_json::Value::Null);
    (status, decoded)
}

#[tokio::test]
async fn optimize_snapshot_idempotence_infeasibility_and_study_scope() {
    let temp = tempfile::tempdir().unwrap();
    let db = database(temp.path().join("db.sqlite").to_str().unwrap())
        .await
        .unwrap();
    let router = router(AppState::new(db), temp.path().to_str().unwrap());
    let (status, study) = request(&router, "POST", "/api/v1/studies",
        Some(serde_json::json!({"name":"Optimization fixture", "currency":"ISK", "timezone":"Atlantic/Reykjavik"}))).await;
    assert_eq!(status, StatusCode::CREATED);
    let sid = study["id"].as_str().unwrap();
    let src = serde_json::json!({"name":"Geothermal", "kind":"geothermal", "min_mwth":0., "max_mwth":10., "variable_cost_per_mwhth":3.});
    assert_eq!(
        request(
            &router,
            "POST",
            &format!("/api/v1/studies/{sid}/sources"),
            Some(src)
        )
        .await
        .0,
        StatusCode::CREATED
    );
    let (status, dataset) = request(
        &router,
        "POST",
        &format!("/api/v1/studies/{sid}/datasets/synthetic"),
        Some(serde_json::json!({"name":"2025 synthetic", "year":2025, "seed":7})),
    )
    .await;
    assert_eq!(status, StatusCode::CREATED);
    let did = dataset["id"].as_str().unwrap();
    let prefix = format!("/api/v1/studies/{sid}/optimizations");
    let payload = serde_json::json!({"dataset_id":did,"max_hours":24,"use_storage":false});
    let (status, optimum) = request(&router, "POST", &prefix, Some(payload.clone())).await;
    assert_eq!(status, StatusCode::CREATED, "{optimum}");
    assert_eq!(optimum["status"], "optimal");
    assert_eq!(optimum["result"]["model_version"], "p0.4.0");
    assert_eq!(optimum["result"]["hours"].as_array().unwrap().len(), 24);
    assert!(
        optimum["result"]["totals"]["unserved_mwhth"]
            .as_f64()
            .unwrap()
            .abs()
            < 1e-5
    );
    let (status, duplicate) = request(&router, "POST", &prefix, Some(payload)).await;
    assert_eq!(status, StatusCode::OK);
    assert_eq!(duplicate["id"], optimum["id"]);
    let rid = optimum["id"].as_str().unwrap();
    let (status, exported) = request(&router, "GET", &format!("{prefix}/{rid}/export"), None).await;
    assert_eq!(status, StatusCode::OK);
    assert_eq!(exported["input_sha256"], optimum["input_sha256"]);
    assert_eq!(
        request(
            &router,
            "GET",
            &format!("/api/v1/studies/another/optimizations/{rid}"),
            None
        )
        .await
        .0,
        StatusCode::NOT_FOUND
    );

    // Strict service is infeasible for the SAME dataset with a low nameplate.
    // Create a second study to avoid changing the proven optimal snapshot.
    let (_, another) = request(&router,"POST","/api/v1/studies",Some(serde_json::json!({"name":"Constraint diagnostic","currency":"ISK","timezone":"Atlantic/Reykjavik"}))).await;
    let bid = another["id"].as_str().unwrap();
    let s = serde_json::json!({"name":"Small source","kind":"boiler","min_mwth":0.,"max_mwth":0.1,"variable_cost_per_mwhth":3.});
    assert_eq!(
        request(
            &router,
            "POST",
            &format!("/api/v1/studies/{bid}/sources"),
            Some(s)
        )
        .await
        .0,
        StatusCode::CREATED
    );
    let (_, low_dataset) = request(
        &router,
        "POST",
        &format!("/api/v1/studies/{bid}/datasets/synthetic"),
        Some(serde_json::json!({"name":"2025 synthetic", "year":2025, "seed":8})),
    )
    .await;
    let low_payload =
        serde_json::json!({"dataset_id":low_dataset["id"],"max_hours":24,"use_storage":false});
    let (status, diagnostic) = request(
        &router,
        "POST",
        &format!("/api/v1/studies/{bid}/optimizations"),
        Some(low_payload),
    )
    .await;
    assert_eq!(status, StatusCode::CREATED, "{diagnostic}");
    assert_eq!(diagnostic["status"], "infeasible");
    assert!(diagnostic["optimal_cost"].is_null());
    assert!(diagnostic["diagnostic_unserved_mwhth"].as_f64().unwrap() > 0.);
    assert_eq!(diagnostic["result"]["hours"], serde_json::json!([]));
}
