//! Transactional read boundary shared by all scientific run handlers.
use super::{bad_request, internal, missing, Source, Storage, Study};
use axum::response::Response;
use serde::Serialize;
use sqlx::{FromRow, SqlitePool};

#[derive(Serialize, FromRow)]
pub(crate) struct Hour {
    pub timestamp_utc: String,
    pub demand_mwth: f64,
}
#[derive(FromRow)]
pub(crate) struct Quality {
    pub sha256: String,
    pub kind: String,
    pub gap_hours: i64,
    pub outlier_count: i64,
}
pub(crate) struct Snapshot {
    pub study: Study,
    pub quality: Quality,
    pub sources: Vec<Source>,
    pub storage: Option<Storage>,
    pub hours: Vec<Hour>,
}

pub(crate) async fn load(
    db: &SqlitePool,
    study_id: &str,
    dataset_id: &str,
    max_hours: usize,
    allow_flagged: bool,
) -> Result<Snapshot, Response> {
    if dataset_id.is_empty() || dataset_id.len() > 128 || ![24, 168, 8784].contains(&max_hours) {
        return Err(bad_request("Dataset and horizon 24, 168 or 8784 required"));
    }
    let mut tx = db.begin().await.map_err(|_| internal())?;
    let study = sqlx::query_as::<_, Study>("SELECT * FROM studies WHERE id=?")
        .bind(study_id)
        .fetch_optional(&mut *tx)
        .await
        .map_err(|_| internal())?
        .ok_or_else(missing)?;
    let quality = sqlx::query_as::<_, Quality>(
        "SELECT sha256,kind,gap_hours,outlier_count FROM hourly_datasets WHERE study_id=? AND id=?",
    )
    .bind(study_id)
    .bind(dataset_id)
    .fetch_optional(&mut *tx)
    .await
    .map_err(|_| internal())?
    .ok_or_else(missing)?;
    if quality.gap_hours > 0 {
        return Err(bad_request("Dataset has missing hours"));
    }
    if quality.outlier_count > 0 && !allow_flagged {
        return Err(bad_request(
            "Quality flags require explicit acknowledgement",
        ));
    }
    let sources = sqlx::query_as::<_, Source>("SELECT * FROM sources WHERE study_id=? ORDER BY id")
        .bind(study_id)
        .fetch_all(&mut *tx)
        .await
        .map_err(|_| internal())?;
    if sources.is_empty() {
        return Err(bad_request("Add a heat source first"));
    }
    let storage = sqlx::query_as::<_, Storage>("SELECT * FROM thermal_storage WHERE study_id=?")
        .bind(study_id)
        .fetch_optional(&mut *tx)
        .await
        .map_err(|_| internal())?;
    let hours = sqlx::query_as::<_, Hour>("SELECT timestamp_utc,demand_mwth FROM hourly_samples WHERE dataset_id=? ORDER BY timestamp_utc LIMIT ?")
        .bind(dataset_id).bind(max_hours as i64).fetch_all(&mut *tx).await.map_err(|_| internal())?;
    let valid = if max_hours == 8784 {
        [8760, 8784].contains(&hours.len())
    } else {
        hours.len() == max_hours
    };
    if !valid {
        return Err(bad_request("Dataset does not cover the requested horizon"));
    }
    tx.commit().await.map_err(|_| internal())?;
    Ok(Snapshot {
        study,
        quality,
        sources,
        storage,
        hours,
    })
}

/// Verify the stored input bytes and reject malformed snapshots instead of silently returning null.
pub(crate) fn decode(
    input: &str,
    result: &str,
    expected_sha: &str,
) -> Result<(serde_json::Value, serde_json::Value), sqlx::Error> {
    use sha2::{Digest, Sha256};
    let bad = || {
        sqlx::Error::Decode(Box::new(std::io::Error::new(
            std::io::ErrorKind::InvalidData,
            "Saved snapshot integrity failure",
        )))
    };
    if format!("{:x}", Sha256::digest(input.as_bytes())) != expected_sha {
        return Err(bad());
    }
    let a: serde_json::Value = serde_json::from_str(input).map_err(|_| bad())?;
    let b: serde_json::Value = serde_json::from_str(result).map_err(|_| bad())?;
    if !a.is_object() || !b.is_object() {
        return Err(bad());
    }
    Ok((a, b))
}
