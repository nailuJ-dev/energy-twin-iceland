//! Real Axum + SQLite + P0.5 SciPy/HiGHS + offline PDF/HTML renderer tests.
//! These must run in Cargo CI; the local packaging environment has no Rust compiler.
use super::*;
use axum::{
    body::{to_bytes, Body},
    http::{HeaderMap, Request},
};
use tower::ServiceExt;

async fn request(
    router: &Router,
    method: &str,
    uri: &str,
    payload: Option<serde_json::Value>,
) -> (StatusCode, HeaderMap, Vec<u8>) {
    let body = payload
        .map(|v| Body::from(v.to_string()))
        .unwrap_or_else(Body::empty);
    let request = Request::builder()
        .method(method)
        .uri(uri)
        .header(header::HOST, "localhost:8080")
        .header(header::CONTENT_TYPE, "application/json")
        .body(body)
        .unwrap();
    let response = router.clone().oneshot(request).await.unwrap();
    let status = response.status();
    let headers = response.headers().clone();
    let body = to_bytes(response.into_body(), 16 * 1024 * 1024)
        .await
        .unwrap();
    (status, headers, body.to_vec())
}

fn obj(bytes: &[u8]) -> serde_json::Value {
    serde_json::from_slice(bytes).unwrap()
}

#[tokio::test]
async fn p06_exports_from_saved_run_only_and_respects_study_scope() {
    let dir = tempfile::tempdir().unwrap();
    let db = database(dir.path().join("report.sqlite").to_str().unwrap())
        .await
        .unwrap();
    let router = router(AppState::new(db), dir.path().to_str().unwrap());
    let (status, _, created) = request(
        &router,
        "POST",
        "/api/v1/studies",
        Some(serde_json::json!({
            "name":"Reykjavík test & comparison", "currency":"ISK", "timezone":"Atlantic/Reykjavik"
        })),
    )
    .await;
    assert_eq!(status, StatusCode::CREATED);
    let study_id = obj(&created)["id"].as_str().unwrap().to_owned();
    for (name, cost, capacity) in [("Geo", 5., 8.), ("Backup", 40., 10.)] {
        let (status, _, _) = request(&router, "POST", &format!("/api/v1/studies/{study_id}/sources"), Some(serde_json::json!({
            "name":name,"kind":"geothermal","min_mwth":0.,"max_mwth":capacity,"variable_cost_per_mwhth":cost
        }))).await;
        assert_eq!(status, StatusCode::CREATED);
    }
    let (status, _, dataset) = request(
        &router,
        "POST",
        &format!("/api/v1/studies/{study_id}/datasets/synthetic"),
        Some(serde_json::json!({
            "name":"Synthetic report year", "year":2025, "seed":51
        })),
    )
    .await;
    assert_eq!(status, StatusCode::CREATED);
    let dataset_id = obj(&dataset)["id"].as_str().unwrap().to_owned();
    let (status, _, scenario) = request(
        &router,
        "POST",
        &format!("/api/v1/studies/{study_id}/scenarios"),
        Some(serde_json::json!({
            "dataset_id":dataset_id, "max_hours":24,"baseline_use_storage":false,
            "variant":{"kind":"demand_change","demand_multiplier":1.1}
        })),
    )
    .await;
    assert_eq!(status, StatusCode::CREATED);
    let result = obj(&scenario);
    assert_eq!(result["status"], "compared");
    let run_id = result["id"].as_str().unwrap();
    let root = format!("/api/v1/studies/{study_id}/scenarios/{run_id}");

    let (status, html_headers, html) =
        request(&router, "GET", &format!("{root}/report.html"), None).await;
    assert_eq!(status, StatusCode::OK);
    assert_eq!(
        html_headers.get(header::CONTENT_TYPE).unwrap(),
        "text/html; charset=utf-8"
    );
    assert!(html_headers
        .get("content-security-policy")
        .unwrap()
        .to_str()
        .unwrap()
        .contains("sandbox"));
    let body = String::from_utf8(html).unwrap();
    assert!(body.contains("Reykjavík test &amp; comparison"));
    assert!(body.contains("Strictly feasible comparison"));
    assert!(body.contains("SYNTHETIC"));

    let (status, pdf_headers, pdf) =
        request(&router, "GET", &format!("{root}/report.pdf"), None).await;
    assert_eq!(status, StatusCode::OK);
    assert_eq!(
        pdf_headers.get(header::CONTENT_TYPE).unwrap(),
        "application/pdf"
    );
    assert!(pdf.starts_with(b"%PDF-"));
    assert!(pdf.len() > 1_000);
    let (_, _, repeated_pdf) = request(&router, "GET", &format!("{root}/report.pdf"), None).await;
    assert_eq!(
        pdf, repeated_pdf,
        "PDF export must be byte-reproducible in one runtime"
    );

    let (status, _, csv) = request(&router, "GET", &format!("{root}/report.csv"), None).await;
    assert_eq!(status, StatusCode::OK);
    assert_eq!(String::from_utf8(csv).unwrap().lines().count(), 25);
    let (status, _, manifest) = request(
        &router,
        "GET",
        &format!("{root}/report-manifest.json"),
        None,
    )
    .await;
    assert_eq!(status, StatusCode::OK);
    let manifest = obj(&manifest);
    assert_eq!(manifest["input_sha256"], result["input_sha256"]);
    assert_eq!(manifest["engine_sha256"], result["engine_sha256"]);
    assert_eq!(manifest["hours"], 24);
    assert_eq!(manifest["strictly_comparable_operating_cost"], true);

    assert_eq!(
        request(
            &router,
            "GET",
            &format!("/api/v1/studies/foreign/scenarios/{run_id}/report.pdf"),
            None
        )
        .await
        .0,
        StatusCode::NOT_FOUND
    );
    assert_eq!(
        request(
            &router,
            "GET",
            &format!("/api/v1/studies/{study_id}/scenarios/unknown/report.pdf"),
            None
        )
        .await
        .0,
        StatusCode::NOT_FOUND
    );

    // Deleted source datasets do not erase the immutable calculation snapshots.
    assert_eq!(
        request(
            &router,
            "DELETE",
            &format!("/api/v1/studies/{study_id}/datasets/{dataset_id}"),
            None
        )
        .await
        .0,
        StatusCode::NO_CONTENT
    );
    let (status, _, retained) = request(&router, "GET", &format!("{root}/report.pdf"), None).await;
    assert_eq!(status, StatusCode::OK);
    assert_eq!(retained, pdf);
}
