//! One bounded subprocess boundary for all numerical and report workers.
//! Local execution is not an OS sandbox; code and Python installation are trusted.
use axum::{http::StatusCode, response::Response};
use std::{env, path::Path, process::Stdio, time::Duration};
use tokio::{
    io::{AsyncReadExt, AsyncWriteExt},
    process::Command,
    sync::{Semaphore, SemaphorePermit},
    time::timeout,
};

const MAX_INPUT: usize = 24 * 1024 * 1024;

pub(crate) fn permit(limit: &Semaphore) -> Result<SemaphorePermit<'_>, Response> {
    limit.try_acquire().map_err(|_| {
        super::error(
            StatusCode::TOO_MANY_REQUESTS,
            "busy",
            "A calculation or report is active; retry later",
        )
    })
}

pub(crate) async fn run(
    input: &[u8],
    script: &Path,
    args: &[&str],
    seconds: u64,
    max_output: usize,
) -> Result<Vec<u8>, Response> {
    if input.len() > MAX_INPUT {
        return Err(super::error(
            StatusCode::PAYLOAD_TOO_LARGE,
            "worker_input_limit",
            "Worker input too large",
        ));
    }
    let python = env::var_os("ENERGYTWIN_PYTHON").unwrap_or_else(|| "python3".into());
    let mut command = Command::new(python);
    command
        .arg("-I")
        .arg("-c")
        .arg(include_str!("worker_limits.py"))
        .arg(seconds.to_string())
        .arg(script)
        .args(args)
        .env_clear();
    // Keep only OS/runtime essentials, never pass arbitrary API credentials to workers.
    for key in [
        "PATH",
        "LANG",
        "LC_ALL",
        "SYSTEMROOT",
        "WINDIR",
        "TMPDIR",
        "TEMP",
        "TMP",
    ] {
        if let Some(value) = env::var_os(key) {
            command.env(key, value);
        }
    }
    command
        .env("OPENBLAS_NUM_THREADS", "1")
        .env("OMP_NUM_THREADS", "1")
        .env("MKL_NUM_THREADS", "1");
    if let Some(value) = env::var_os("ENERGYTWIN_HIGHS_TIME_LIMIT") {
        command.env("ENERGYTWIN_HIGHS_TIME_LIMIT", value);
    }
    let mut child = command
        .stdin(Stdio::piped())
        .stdout(Stdio::piped())
        .stderr(Stdio::null())
        .kill_on_drop(true)
        .spawn()
        .map_err(|_| {
            super::error(
                StatusCode::SERVICE_UNAVAILABLE,
                "worker_unavailable",
                "Python worker unavailable",
            )
        })?;
    let mut stdin = child.stdin.take().ok_or_else(super::internal)?;
    let stdout = child.stdout.take().ok_or_else(super::internal)?;
    // Read and write concurrently, including both in the deadline. The output cap
    // is enforced while reading, not after allocating an unlimited buffer.
    let transfer = async {
        let write = async {
            stdin.write_all(input).await?;
            stdin.shutdown().await?;
            drop(stdin);
            Ok::<(), std::io::Error>(())
        };
        let read = async {
            let mut out = Vec::new();
            stdout
                .take(max_output as u64 + 1)
                .read_to_end(&mut out)
                .await?;
            if out.len() > max_output {
                return Err(std::io::Error::new(
                    std::io::ErrorKind::InvalidData,
                    "worker output limit",
                ));
            }
            Ok::<Vec<u8>, std::io::Error>(out)
        };
        let ((), bytes) = tokio::try_join!(write, read)?;
        let status = child.wait().await?;
        Ok::<_, std::io::Error>((status, bytes))
    };
    match timeout(Duration::from_secs(seconds), transfer).await {
        Ok(Ok((status, bytes))) if status.success() && !bytes.is_empty() => Ok(bytes),
        Ok(_) => Err(super::error(
            StatusCode::UNPROCESSABLE_ENTITY,
            "worker_failed",
            "Worker failed or exceeded its output limit; no result certified",
        )),
        Err(_) => Err(super::error(
            StatusCode::GATEWAY_TIMEOUT,
            "worker_timeout",
            "Worker deadline exceeded",
        )),
    }
    // kill_on_drop terminates the child on error, cancellation or deadline.
}

#[cfg(test)]
mod tests {
    use super::*;
    #[tokio::test]
    async fn output_cap_and_deadline() {
        let dir = tempfile::tempdir().unwrap();
        let script = dir.path().join("worker.py");
        std::fs::write(&script, "import sys\nsys.stdout.write('x'*100000)\n").unwrap();
        let err = run(b"", &script, &[], 3, 32).await.unwrap_err();
        assert_eq!(err.status(), StatusCode::UNPROCESSABLE_ENTITY);
        std::fs::write(&script, "import time\ntime.sleep(10)\n").unwrap();
        let err = run(&vec![0; 1024 * 1024], &script, &[], 1, 32)
            .await
            .unwrap_err();
        assert_eq!(err.status(), StatusCode::GATEWAY_TIMEOUT);
    }
}
