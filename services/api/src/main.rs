use energy_twin_api::{database, router, AppState};
use std::{
    env, fs, io,
    net::{IpAddr, SocketAddr},
    path::Path,
};

// The deployed static tree is trusted and must not be writable by untrusted users.
// Reject symlinks and special files before handing it to ServeDir.
fn validate_static_tree(root: &Path) -> io::Result<()> {
    if !fs::symlink_metadata(root)?.file_type().is_dir() {
        return Err(io::Error::new(
            io::ErrorKind::InvalidInput,
            "Static root must be a real directory",
        ));
    }
    let mut pending = vec![root.to_path_buf()];
    while let Some(dir) = pending.pop() {
        for entry in fs::read_dir(dir)? {
            let entry = entry?;
            let kind = entry.file_type()?;
            if kind.is_dir() {
                pending.push(entry.path());
            } else if !kind.is_file() {
                return Err(io::Error::new(
                    io::ErrorKind::InvalidInput,
                    "Static tree contains a symlink or special file",
                ));
            }
        }
    }
    Ok(())
}

fn validate_private_files(root: &Path) -> io::Result<()> {
    for name in [
        "energytwin.sqlite",
        "energytwin.sqlite-wal",
        "energytwin.sqlite-shm",
        "energytwin.sqlite-journal",
    ] {
        match fs::symlink_metadata(root.join(name)) {
            Ok(meta) if !meta.file_type().is_file() => {
                return Err(io::Error::new(
                    io::ErrorKind::InvalidInput,
                    "Private database path is not a regular file",
                ))
            }
            Ok(_) => {}
            Err(err) if err.kind() == io::ErrorKind::NotFound => {}
            Err(err) => return Err(err),
        }
    }
    Ok(())
}

#[tokio::main]
async fn main() -> Result<(), Box<dyn std::error::Error + Send + Sync>> {
    let host = env::var("ENERGYTWIN_HOST").unwrap_or_else(|_| "127.0.0.1".into());
    let ip: IpAddr = host.parse()?;
    if !ip.is_loopback() {
        return Err(
            "Remote binding forbidden for local-first P0.7 (no network authentication)".into(),
        );
    }
    let port = env::var("ENERGYTWIN_PORT")
        .unwrap_or_else(|_| "8080".into())
        .parse::<u16>()?;
    let data_dir = env::var("ENERGYTWIN_DATA_DIR").unwrap_or_else(|_| "./.local".into());
    let static_dir = env::var("ENERGYTWIN_STATIC_DIR").unwrap_or_else(|_| "./apps/web/dist".into());
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        let dir = std::path::Path::new(&data_dir);
        use std::os::unix::fs::DirBuilderExt;
        if !dir.exists() {
            std::fs::DirBuilder::new()
                .recursive(true)
                .mode(0o700)
                .create(dir)?;
        }
        // Do not change permissions of an existing directory owned by the operator.
        if std::fs::metadata(dir)?.permissions().mode() & 0o077 != 0 {
            return Err("ENERGYTWIN_DATA_DIR must be private (chmod 700)".into());
        }
    }
    // Refuse a configuration that would serve the private SQLite directory via HTTP.
    std::fs::create_dir_all(&data_dir)?;
    if !fs::symlink_metadata(&data_dir)?.file_type().is_dir() {
        return Err("Private data root must be a real directory".into());
    }
    validate_static_tree(Path::new(&static_dir))?;
    let private = std::fs::canonicalize(&data_dir)?;
    let public = std::fs::canonicalize(&static_dir)?;
    if public.starts_with(&private)
        || private.starts_with(&public)
        || !public.join("index.html").is_file()
    {
        return Err(
            "Static and private data directories must be disjoint; build the frontend first".into(),
        );
    }
    validate_private_files(&private)?;
    let db_path = private.join("energytwin.sqlite");
    let db = database(db_path.to_str().ok_or("Database path must be UTF-8")?).await?;
    let listener = tokio::net::TcpListener::bind(SocketAddr::new(ip, port)).await?;
    eprintln!(
        "EnergyTwin P0.8 local API http://{} (no remote access)",
        listener.local_addr()?
    );
    axum::serve(
        listener,
        router(
            AppState::new(db),
            public.to_str().ok_or("Static path must be UTF-8")?,
        ),
    )
    .await?;
    Ok(())
}

#[cfg(all(test, unix))]
mod tests {
    use super::*;
    use std::os::unix::fs::symlink;

    #[test]
    fn static_tree_rejects_nested_symlink() {
        let root = tempfile::tempdir().unwrap();
        let assets = root.path().join("assets");
        fs::create_dir(&assets).unwrap();
        fs::write(assets.join("index.js"), "safe").unwrap();
        assert!(validate_static_tree(root.path()).is_ok());
        symlink("/etc/passwd", assets.join("leak")).unwrap();
        assert!(validate_static_tree(root.path()).is_err());
    }

    #[test]
    fn private_file_rejects_even_dangling_symlink() {
        let root = tempfile::tempdir().unwrap();
        assert!(validate_private_files(root.path()).is_ok());
        symlink("missing", root.path().join("energytwin.sqlite-wal")).unwrap();
        assert!(validate_private_files(root.path()).is_err());
    }
}
