//! P0.2 hourly profiles: deterministic synthetic generation, strict CSV ingestion,
//! immutable original preservation, quality diagnostics and bounded read endpoints.
//! The profiles are NOT simulated heat dispatch, source calibration or measured Icelandic data.
use super::{bad_request, internal, missing, AppState};
use axum::{
    extract::{Path, Query, State},
    http::{header, HeaderMap, HeaderValue, StatusCode},
    response::{IntoResponse, Response},
    Json,
};
use chrono::{
    DateTime, Datelike, Duration as ChronoDuration, NaiveDate, SecondsFormat, Timelike, Utc,
};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use sqlx::{FromRow, SqlitePool};
use uuid::Uuid;

const MAX_CSV_BYTES: usize = 1_600_000;
const MAX_SAMPLES: usize = 9000;
const MAX_DATASETS_PER_STUDY: i64 = 20;
const HEADERS: [&str; 5] = [
    "timestamp",
    "demand_mwth",
    "production_mwth",
    "temperature_c",
    "price_per_mwhth",
];

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct SyntheticRequest {
    name: String,
    year: i32,
    seed: u64,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct ImportRequest {
    name: String,
    filename: String,
    source_note: String,
    csv: String,
}
#[derive(Debug, Clone, Serialize, FromRow)]
pub struct Dataset {
    pub id: String,
    pub study_id: String,
    pub name: String,
    pub kind: String,
    pub source_note: String,
    pub original_filename: String,
    pub year: Option<i64>,
    pub seed: Option<String>,
    pub generator_version: Option<String>,
    pub sample_count: i64,
    pub gap_hours: i64,
    pub outlier_count: i64,
    pub start_utc: String,
    pub end_utc: String,
    pub sha256: String,
    pub created_at: String,
}
#[derive(Clone, Debug, Serialize, FromRow)]
pub struct Sample {
    pub timestamp_utc: String,
    pub demand_mwth: f64,
    pub production_mwth: f64,
    pub temperature_c: f64,
    pub price_per_mwhth: f64,
    pub flags: String,
}
#[derive(Serialize)]
struct SeriesPage {
    dataset: Dataset,
    offset: usize,
    limit: usize,
    samples: Vec<Sample>,
}
#[derive(Serialize, FromRow)]
struct DailyPoint {
    day_utc: String,
    hours_observed: i64,
    demand_avg_mwth: f64,
    demand_max_mwth: f64,
    production_avg_mwth: f64,
    temperature_avg_c: f64,
    price_avg_per_mwhth: f64,
}
#[derive(Serialize)]
struct Overview {
    dataset: Dataset,
    days: Vec<DailyPoint>,
    resolution: &'static str,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Pagination {
    offset: Option<usize>,
    limit: Option<usize>,
}

#[derive(Debug)]
enum ParseFailure {
    Invalid(&'static str),
}
impl ParseFailure {
    fn response(self) -> Response {
        match self {
            Self::Invalid(message) => bad_request(message),
        }
    }
}
struct Parsed {
    samples: Vec<Sample>,
    start_utc: String,
    end_utc: String,
    gap_hours: i64,
    outlier_count: i64,
}
fn simple_text(s: &str) -> bool {
    !s.trim().is_empty() && s.len() <= 120 && !s.chars().any(char::is_control)
}
fn description_valid(s: &str) -> bool {
    s.len() <= 300
        && !s
            .chars()
            .any(|c| c == '\0' || (c.is_control() && c != '\n'))
}

fn parse_csv(original: &str, capacity: Option<f64>) -> Result<Parsed, ParseFailure> {
    if original.len() > MAX_CSV_BYTES || original.is_empty() || original.as_bytes().contains(&0) {
        return Err(ParseFailure::Invalid(
            "CSV must be non-empty, without NUL, and at most 1.6 MB",
        ));
    }
    let input = original.strip_prefix('\u{feff}').unwrap_or(original);
    let mut reader = csv::ReaderBuilder::new()
        .has_headers(true)
        .flexible(false)
        .from_reader(input.as_bytes());
    let headers = reader
        .headers()
        .map_err(|_| ParseFailure::Invalid("Invalid CSV header"))?;
    if headers.len() != HEADERS.len() || !headers.iter().zip(HEADERS.iter()).all(|(a, b)| a == *b) {
        return Err(ParseFailure::Invalid("Required CSV columns, in order: timestamp,demand_mwth,production_mwth,temperature_c,price_per_mwhth"));
    }
    let mut samples = Vec::new();
    let mut previous: Option<DateTime<Utc>> = None;
    let mut gap_hours = 0_i64;
    let mut outlier_count = 0_i64;
    for record in reader.records() {
        let row = record
            .map_err(|_| ParseFailure::Invalid("Malformed CSV record or wrong column count"))?;
        if samples.len() >= MAX_SAMPLES {
            return Err(ParseFailure::Invalid("Dataset exceeds 9000 hourly rows"));
        }
        let raw_time = row.get(0).unwrap_or("");
        let time = DateTime::parse_from_rfc3339(raw_time)
            .map_err(|_| {
                ParseFailure::Invalid("Timestamp must be RFC3339 with explicit UTC offset")
            })?
            .with_timezone(&Utc);
        if time.minute() != 0 || time.second() != 0 || time.timestamp_subsec_nanos() != 0 {
            return Err(ParseFailure::Invalid(
                "Timestamps must align exactly to whole UTC hours",
            ));
        }
        if let Some(prev) = previous {
            let elapsed = time.signed_duration_since(prev).num_seconds();
            if elapsed <= 0 {
                return Err(ParseFailure::Invalid(
                    "Timestamps must be strictly increasing; duplicates are forbidden",
                ));
            }
            if elapsed % 3600 != 0 {
                return Err(ParseFailure::Invalid("Intervals must be whole UTC hours"));
            }
            gap_hours += elapsed / 3600 - 1;
            if gap_hours > 100_000 {
                return Err(ParseFailure::Invalid("Too many missing hours"));
            }
        }
        previous = Some(time);
        let read = |i: usize| -> Result<f64, ParseFailure> {
            let value = row
                .get(i)
                .unwrap_or("")
                .trim()
                .parse::<f64>()
                .map_err(|_| ParseFailure::Invalid("All four numeric fields are required"))?;
            if !value.is_finite() {
                return Err(ParseFailure::Invalid(
                    "Non-finite numeric values are forbidden",
                ));
            }
            Ok(value)
        };
        let demand = read(1)?;
        let production = read(2)?;
        let temperature = read(3)?;
        let price = read(4)?;
        if !(0.0..=1_000_000.0).contains(&demand)
            || !(0.0..=1_000_000.0).contains(&production)
            || !(-100.0..=80.0).contains(&temperature)
            || !(0.0..=1_000_000.0).contains(&price)
        {
            return Err(ParseFailure::Invalid(
                "Numeric field outside allowed range or wrong units",
            ));
        }
        let mut flags = Vec::new();
        if !(-50.0..=50.0).contains(&temperature) {
            flags.push("temperature_outlier");
        }
        if price > 100_000.0 {
            flags.push("price_outlier");
        }
        if let Some(cap) = capacity {
            if cap > 0.0 && demand > cap * 1.5 {
                flags.push("demand_exceeds_declared_capacity");
            }
            if cap > 0.0 && production > cap * 1.5 {
                flags.push("production_exceeds_declared_capacity");
            }
        }
        if !flags.is_empty() {
            outlier_count += 1;
        }
        samples.push(Sample {
            timestamp_utc: time.to_rfc3339_opts(SecondsFormat::Secs, true),
            demand_mwth: demand,
            production_mwth: production,
            temperature_c: temperature,
            price_per_mwhth: price,
            flags: flags.join(","),
        });
    }
    if samples.len() < 2 {
        return Err(ParseFailure::Invalid(
            "At least two hourly rows are required",
        ));
    }
    Ok(Parsed {
        start_utc: samples.first().unwrap().timestamp_utc.clone(),
        end_utc: samples.last().unwrap().timestamp_utc.clone(),
        samples,
        gap_hours,
        outlier_count,
    })
}

// Fixed algorithm: xorshift64* and simple bounded harmonic profiles.
// Not calibrated to Icelandic site measurements, independent of solver.
fn next_random(state: &mut u64) -> f64 {
    *state ^= *state >> 12;
    *state ^= *state << 25;
    *state ^= *state >> 27;
    let value = state.wrapping_mul(0x2545_F491_4F6C_DD1D);
    ((value >> 11) as f64) / ((1_u64 << 53) as f64)
}
fn synthetic_csv(year: i32, seed: u64) -> Result<String, ParseFailure> {
    let start = NaiveDate::from_ymd_opt(year, 1, 1)
        .ok_or(ParseFailure::Invalid("Invalid year"))?
        .and_hms_opt(0, 0, 0)
        .unwrap();
    let end = NaiveDate::from_ymd_opt(year + 1, 1, 1)
        .ok_or(ParseFailure::Invalid("Invalid year"))?
        .and_hms_opt(0, 0, 0)
        .unwrap();
    let hours = end.signed_duration_since(start).num_hours();
    let mut state = if seed == 0 {
        0x9e37_79b9_7f4a_7c15
    } else {
        seed
    };
    let mut csv = String::with_capacity((hours as usize) * 90);
    csv.push_str("timestamp,demand_mwth,production_mwth,temperature_c,price_per_mwhth\n");
    for hour in 0..hours {
        let dt = start + ChronoDuration::hours(hour);
        let season = 2.0 * std::f64::consts::PI * (dt.ordinal0() as f64) / 365.2425;
        let daily = 2.0 * std::f64::consts::PI * (dt.hour() as f64) / 24.0;
        let noise = next_random(&mut state) - 0.5;
        let temp = 5.0 - 8.0 * season.cos() + 1.1 * daily.sin() + 3.0 * noise;
        let demand =
            (5.8 + (7.0 - temp).max(0.0) * 0.25 + 0.45 * (daily - 1.1).cos() + 0.38 * noise)
                .max(0.0);
        let production = (8.2 + 0.45 * (season * 2.0).sin() + 0.28 * noise).max(0.0);
        let price =
            (32.0 + 10.0 * (season + 0.4).cos() + 8.0 * (daily - 2.1).cos() + 6.0 * noise).max(0.0);
        csv.push_str(&format!(
            "{},{demand:.6},{production:.6},{temp:.6},{price:.6}\n",
            dt.and_utc().to_rfc3339_opts(SecondsFormat::Secs, true)
        ));
    }
    Ok(csv)
}
async fn study_capacity(db: &SqlitePool, study_id: &str) -> Result<Option<f64>, sqlx::Error> {
    let valid: Option<(String,)> = sqlx::query_as("SELECT id FROM studies WHERE id=?")
        .bind(study_id)
        .fetch_optional(db)
        .await?;
    if valid.is_none() {
        return Ok(None);
    }
    let sum: (Option<f64>,) = sqlx::query_as("SELECT SUM(max_mwth) FROM sources WHERE study_id=?")
        .bind(study_id)
        .fetch_one(db)
        .await?;
    Ok(Some(sum.0.unwrap_or(0.0)))
}

async fn persist(
    db: &SqlitePool,
    study_id: &str,
    name: &str,
    kind: &str,
    source_note: &str,
    filename: &str,
    year: Option<i64>,
    seed: Option<String>,
    generator_version: Option<&str>,
    original: &str,
    parsed: Parsed,
) -> Response {
    let mut tx = match db.begin().await {
        Ok(t) => t,
        Err(_) => return internal(),
    };
    let count: (i64,) =
        match sqlx::query_as("SELECT COUNT(*) FROM hourly_datasets WHERE study_id=?")
            .bind(study_id)
            .fetch_one(&mut *tx)
            .await
        {
            Ok(c) => c,
            Err(_) => return internal(),
        };
    if count.0 >= MAX_DATASETS_PER_STUDY {
        return bad_request("Maximum 20 datasets per study");
    }
    let id = Uuid::new_v4().to_string();
    let digest = format!("{:x}", Sha256::digest(original.as_bytes()));
    let insert = sqlx::query("INSERT INTO hourly_datasets (id,study_id,name,kind,source_note,original_filename,year,seed,generator_version,sample_count,gap_hours,outlier_count,start_utc,end_utc,sha256,original_csv) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)")
        .bind(&id).bind(study_id).bind(name).bind(kind).bind(source_note).bind(filename).bind(year)
        .bind(seed).bind(generator_version).bind(parsed.samples.len() as i64).bind(parsed.gap_hours)
        .bind(parsed.outlier_count).bind(&parsed.start_utc).bind(&parsed.end_utc)
        .bind(&digest).bind(original)
        .execute(&mut *tx).await;
    if insert.is_err() {
        return internal();
    }
    for sample in &parsed.samples {
        if sqlx::query("INSERT INTO hourly_samples (dataset_id,timestamp_utc,demand_mwth,production_mwth,temperature_c,price_per_mwhth,flags) VALUES (?,?,?,?,?,?,?)")
            .bind(&id).bind(&sample.timestamp_utc).bind(sample.demand_mwth).bind(sample.production_mwth)
            .bind(sample.temperature_c).bind(sample.price_per_mwhth).bind(&sample.flags)
            .execute(&mut *tx).await.is_err(){return internal();}
    }
    if tx.commit().await.is_err() {
        return internal();
    }
    match sqlx::query_as::<_,Dataset>("SELECT id,study_id,name,kind,source_note,original_filename,year,seed,generator_version,sample_count,gap_hours,outlier_count,start_utc,end_utc,sha256,created_at FROM hourly_datasets WHERE id=?")
        .bind(&id).fetch_one(db).await {
        Ok(value) => (StatusCode::CREATED,Json(value)).into_response(),Err(_) => internal()
    }
}
const META_SELECT:&str = "SELECT id,study_id,name,kind,source_note,original_filename,year,seed,generator_version,sample_count,gap_hours,outlier_count,start_utc,end_utc,sha256,created_at FROM hourly_datasets";
async fn metadata(
    db: &SqlitePool,
    study_id: &str,
    dataset_id: &str,
) -> Result<Option<Dataset>, sqlx::Error> {
    sqlx::query_as::<_, Dataset>(&format!("{META_SELECT} WHERE study_id=? AND id=?"))
        .bind(study_id)
        .bind(dataset_id)
        .fetch_optional(db)
        .await
}

pub async fn generate(
    State(state): State<AppState>,
    Path(study_id): Path<String>,
    Json(input): Json<SyntheticRequest>,
) -> Response {
    if !simple_text(&input.name) || !(2000..=2099).contains(&input.year) {
        return bad_request("Synthetic dataset needs name and year between 2000 and 2099");
    }
    let capacity = match study_capacity(&state.db, &study_id).await {
        Ok(Some(v)) => v,
        Ok(None) => return missing(),
        Err(_) => return internal(),
    };
    let original = match synthetic_csv(input.year, input.seed) {
        Ok(c) => c,
        Err(e) => return e.response(),
    };
    let parsed = match parse_csv(&original, Some(capacity)) {
        Ok(p) => p,
        Err(e) => return e.response(),
    };
    persist(
        &state.db,
        &study_id,
        &input.name,
        "synthetic",
        "Illustrative profile; not calibrated to Icelandic assets",
        "synthetic-hourly.csv",
        Some(input.year as i64),
        Some(input.seed.to_string()),
        Some("synthetic-v1"),
        &original,
        parsed,
    )
    .await
}
pub async fn import_csv(
    State(state): State<AppState>,
    Path(study_id): Path<String>,
    Json(input): Json<ImportRequest>,
) -> Response {
    if !simple_text(&input.name)
        || !simple_text(&input.filename)
        || !input.filename.to_lowercase().ends_with(".csv")
        || !description_valid(&input.source_note)
    {
        return bad_request("Dataset name, CSV filename and source note are invalid");
    }
    let capacity = match study_capacity(&state.db, &study_id).await {
        Ok(Some(v)) => v,
        Ok(None) => return missing(),
        Err(_) => return internal(),
    };
    let parsed = match parse_csv(&input.csv, Some(capacity)) {
        Ok(p) => p,
        Err(e) => return e.response(),
    };
    persist(
        &state.db,
        &study_id,
        &input.name,
        "user_import_unverified",
        &input.source_note,
        &input.filename,
        None,
        None,
        None,
        &input.csv,
        parsed,
    )
    .await
}
pub async fn list(State(state): State<AppState>, Path(study_id): Path<String>) -> Response {
    match study_capacity(&state.db, &study_id).await {
        Ok(Some(_)) => {}
        Ok(None) => return missing(),
        Err(_) => return internal(),
    };
    match sqlx::query_as::<_, Dataset>(&format!(
        "{META_SELECT} WHERE study_id=? ORDER BY created_at DESC,id DESC"
    ))
    .bind(&study_id)
    .fetch_all(&state.db)
    .await
    {
        Ok(d) => Json(d).into_response(),
        Err(_) => internal(),
    }
}
pub async fn series(
    State(state): State<AppState>,
    Path((study_id, dataset_id)): Path<(String, String)>,
    Query(query): Query<Pagination>,
) -> Response {
    let d = match metadata(&state.db, &study_id, &dataset_id).await {
        Ok(Some(v)) => v,
        Ok(None) => return missing(),
        Err(_) => return internal(),
    };
    let offset = query.offset.unwrap_or(0);
    let limit = query.limit.unwrap_or(168);
    if limit == 0 || limit > 744 || offset > MAX_SAMPLES {
        return bad_request("Limit must be 1..744 and offset <= 9000");
    }
    match sqlx::query_as::<_,Sample>("SELECT timestamp_utc,demand_mwth,production_mwth,temperature_c,price_per_mwhth,flags FROM hourly_samples WHERE dataset_id=? ORDER BY timestamp_utc LIMIT ? OFFSET ?")
        .bind(&dataset_id).bind(limit as i64).bind(offset as i64).fetch_all(&state.db).await {
        Ok(samples)=>Json(SeriesPage{dataset:d,offset,limit,samples}).into_response(),Err(_)=>internal()
    }
}
pub async fn overview(
    State(state): State<AppState>,
    Path((study_id, dataset_id)): Path<(String, String)>,
) -> Response {
    let d = match metadata(&state.db, &study_id, &dataset_id).await {
        Ok(Some(v)) => v,
        Ok(None) => return missing(),
        Err(_) => return internal(),
    };
    match sqlx::query_as::<_,DailyPoint>("SELECT substr(timestamp_utc,1,10) AS day_utc,COUNT(*) AS hours_observed,AVG(demand_mwth) AS demand_avg_mwth,MAX(demand_mwth) AS demand_max_mwth,AVG(production_mwth) AS production_avg_mwth,AVG(temperature_c) AS temperature_avg_c,AVG(price_per_mwhth) AS price_avg_per_mwhth FROM hourly_samples WHERE dataset_id=? GROUP BY substr(timestamp_utc,1,10) ORDER BY day_utc")
        .bind(&dataset_id).fetch_all(&state.db).await {
        Ok(days)=>Json(Overview{dataset:d,days,resolution:"UTC calendar-day aggregates; missing hours are never filled"}).into_response(),
        Err(_)=>internal()
    }
}
pub async fn delete_dataset(
    State(state): State<AppState>,
    Path((study_id, dataset_id)): Path<(String, String)>,
) -> Response {
    match sqlx::query("DELETE FROM hourly_datasets WHERE study_id=? AND id=?")
        .bind(&study_id)
        .bind(&dataset_id)
        .execute(&state.db)
        .await
    {
        Ok(done) if done.rows_affected() == 1 => StatusCode::NO_CONTENT.into_response(),
        Ok(_) => missing(),
        Err(_) => internal(),
    }
}

pub async fn raw_csv(
    State(state): State<AppState>,
    Path((study_id, dataset_id)): Path<(String, String)>,
) -> Response {
    match metadata(&state.db, &study_id, &dataset_id).await {
        Ok(Some(_)) => {}
        Ok(None) => return missing(),
        Err(_) => return internal(),
    };
    match sqlx::query_as::<_, (String,)>(
        "SELECT original_csv FROM hourly_datasets WHERE study_id=? AND id=?",
    )
    .bind(&study_id)
    .bind(&dataset_id)
    .fetch_optional(&state.db)
    .await
    {
        Ok(Some((raw,))) => {
            let mut headers = HeaderMap::new();
            headers.insert(
                header::CONTENT_TYPE,
                HeaderValue::from_static("text/csv; charset=utf-8"),
            );
            headers.insert(
                header::CONTENT_DISPOSITION,
                HeaderValue::from_str(&format!("attachment; filename=energytwin-{dataset_id}.csv"))
                    .unwrap(),
            );
            headers.insert(header::CACHE_CONTROL, HeaderValue::from_static("no-store"));
            (headers, raw).into_response()
        }
        Ok(None) => missing(),
        Err(_) => internal(),
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn synthetic_is_deterministic_and_leap_year_safe() {
        let one = synthetic_csv(2024, 42).unwrap();
        assert_eq!(one, synthetic_csv(2024, 42).unwrap());
        assert_ne!(one, synthetic_csv(2024, 43).unwrap());
        let parsed = parse_csv(&one, None).unwrap();
        assert_eq!(parsed.samples.len(), 8784);
        assert_eq!(parsed.gap_hours, 0);
        assert_eq!(parsed.start_utc, "2024-01-01T00:00:00Z");
        assert_eq!(parsed.end_utc, "2024-12-31T23:00:00Z");
        assert_eq!(
            parse_csv(&synthetic_csv(2025, 42).unwrap(), None)
                .unwrap()
                .samples
                .len(),
            8760
        );
    }
    #[test]
    fn detects_gaps_and_outliers_without_inventing_samples() {
        let csv="timestamp,demand_mwth,production_mwth,temperature_c,price_per_mwhth\n2025-01-01T00:00:00Z,10,7,-60,20\n2025-01-01T03:00:00Z,10,7,0,20\n";
        let parsed = parse_csv(csv, Some(3.0)).unwrap();
        assert_eq!(parsed.gap_hours, 2);
        assert_eq!(parsed.outlier_count, 2);
        assert_eq!(parsed.samples.len(), 2);
    }
    #[test]
    fn rejects_duplicates_unzoned_and_nonfinite() {
        let prefix = "timestamp,demand_mwth,production_mwth,temperature_c,price_per_mwhth\n";
        for rows in [
            "2025-01-01T00:00:00Z,1,1,1,1\n2025-01-01T00:00:00Z,1,1,1,1\n",
            "2025-01-01T00:00:00,1,1,1,1\n2025-01-01T01:00:00Z,1,1,1,1\n",
            "2025-01-01T00:00:00Z,NaN,1,1,1\n2025-01-01T01:00:00Z,1,1,1,1\n",
            "2025-01-01T00:30:00Z,1,1,1,1\n2025-01-01T01:30:00Z,1,1,1,1\n",
        ] {
            assert!(parse_csv(&format!("{prefix}{rows}"), None).is_err());
        }
    }
    #[test]
    fn utc_normalization_keeps_original_csv() {
        let original="timestamp,demand_mwth,production_mwth,temperature_c,price_per_mwhth\n2025-06-01T02:00:00+02:00,1,1,5,30\n2025-06-01T03:00:00+02:00,1,1,5,30\n";
        let parsed = parse_csv(original, None).unwrap();
        assert_eq!(parsed.start_utc, "2025-06-01T00:00:00Z");
    }
}
