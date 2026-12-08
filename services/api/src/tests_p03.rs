// Additional P0.3 HTTP tests against real local SQLite and the real Python worker.
use super::*;
use axum::{
    body::{to_bytes, Body},
    http::Request,
};
use tower::ServiceExt;
async fn call(
    router: &Router,
    method: &str,
    url: &str,
    payload: Option<serde_json::Value>,
) -> (StatusCode, serde_json::Value) {
    let data = payload
        .map(|p| Body::from(p.to_string()))
        .unwrap_or_else(Body::empty);
    let req = Request::builder()
        .method(method)
        .uri(url)
        .header(header::HOST, "localhost:8080")
        .header(header::CONTENT_TYPE, "application/json")
        .body(data)
        .unwrap();
    let response = router.clone().oneshot(req).await.unwrap();
    let status = response.status();
    let body = to_bytes(response.into_body(), 16 * 1024 * 1024)
        .await
        .unwrap();
    (
        status,
        serde_json::from_slice(&body).unwrap_or(serde_json::Value::Null),
    )
}
#[tokio::test]
async fn run_idempotence_read_export_and_scope() {
    let dir = tempfile::tempdir().unwrap();
    let db = database(dir.path().join("test.sqlite").to_str().unwrap())
        .await
        .unwrap();
    let router = router(AppState::new(db), dir.path().to_str().unwrap());
    let (_, study) = call(
        &router,
        "POST",
        "/api/v1/studies",
        Some(serde_json::json!({"name":"Test","currency":"ISK","timezone":"Atlantic/Reykjavik"})),
    )
    .await;
    let sid = study["id"].as_str().unwrap();
    let (status,_)=call(&router,"POST",&format!("/api/v1/studies/{sid}/sources"),Some(serde_json::json!({"name":"Test thermal","kind":"geothermal","min_mwth":2.,"max_mwth":10.,"variable_cost_per_mwhth":20.}))).await;
    assert_eq!(status, StatusCode::CREATED);
    let (_, dataset) = call(
        &router,
        "POST",
        &format!("/api/v1/studies/{sid}/datasets/synthetic"),
        Some(serde_json::json!({"name":"Synthetic 2025","year":2025,"seed":7})),
    )
    .await;
    let base = format!("/api/v1/studies/{sid}/simulations");
    let request =
        serde_json::json!({"dataset_id":dataset["id"],"max_hours":24,"use_storage":false});
    let (status, run) = call(&router, "POST", &base, Some(request.clone())).await;
    assert_eq!(status, StatusCode::CREATED, "{run}");
    assert_eq!(run["result"]["hours"].as_array().unwrap().len(), 24);
    assert_eq!(
        run["result"]["assumptions"]["optimisation"],
        "not_performed"
    );
    let (status, replay) = call(&router, "POST", &base, Some(request)).await;
    assert_eq!(status, StatusCode::OK);
    assert_eq!(run["id"], replay["id"]);
    let rid = run["id"].as_str().unwrap();
    assert_eq!(
        call(&router, "GET", &format!("{base}/{rid}"), None).await.0,
        StatusCode::OK
    );
    assert_eq!(
        call(&router, "GET", &format!("{base}/{rid}/export"), None)
            .await
            .0,
        StatusCode::OK
    );
    assert_eq!(
        call(
            &router,
            "GET",
            &format!("/api/v1/studies/foreign/simulations/{rid}"),
            None
        )
        .await
        .0,
        StatusCode::NOT_FOUND
    );
}
