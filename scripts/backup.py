#!/usr/bin/env python3
"""Local SQLite online backup and non-destructive restore; no external dependencies.

The destination directory must not exist. Operate in a trusted, private parent
on a local filesystem. A manifest is a corruption check, not authentication.
"""
import argparse
import hashlib
import json
import os
import shutil
import sqlite3
import stat
import time
from contextlib import closing
from pathlib import Path

NAME = 'energytwin.sqlite'
MANIFEST = 'manifest.json'
TABLES = {'studies', 'sources', 'thermal_storage', 'hourly_datasets', 'hourly_samples',
          'simulation_runs', 'optimization_runs', 'scenario_runs'}
MAX_BYTES = 16 * 1024**3
MIGRATIONS = Path(__file__).resolve().parents[1] / 'services/api/migrations'


def regular(path):
    p = Path(path)
    if not stat.S_ISREG(p.lstat().st_mode):
        raise ValueError('Expected regular file, not a symlink or special file')
    return p


def digest(path, deadline):
    h = hashlib.sha256()
    with regular(path).open('rb') as f:
        while chunk := f.read(1024 * 1024):
            if time.monotonic() > deadline:
                raise TimeoutError('Backup hashing deadline exceeded')
            h.update(chunk)
    if time.monotonic() > deadline:
        raise TimeoutError('Backup hashing deadline exceeded')
    return h.hexdigest()


def check_db(db, deadline):
    db.execute('PRAGMA trusted_schema=OFF')
    db.set_progress_handler(lambda: int(time.monotonic() > deadline), 1000)
    if db.execute('PRAGMA integrity_check').fetchall() != [('ok',)]:
        raise ValueError('SQLite integrity check failed')
    if db.execute('PRAGMA foreign_key_check').fetchone() is not None:
        raise ValueError('SQLite foreign-key check failed')
    tables = {r[0] for r in db.execute("SELECT name FROM sqlite_schema WHERE type='table'")}
    if not TABLES <= tables:
        raise ValueError('Not a complete EnergyTwin P0.7+ database')
    # Compare against the actual migration chain, not duplicated column definitions.
    # Extra metadata tables (e.g. SQLx's history) are allowed; application tables
    # must match this release's shape, including defaults, PKs and foreign keys.
    migrations = sorted(MIGRATIONS.glob('*.sql'))
    if not migrations:
        raise ValueError('Missing trusted reference migrations')
    with closing(sqlite3.connect(':memory:')) as reference:
        for migration in migrations:
            reference.executescript(migration.read_text(encoding='utf-8'))
        for table in sorted(TABLES):
            for pragma in ('table_xinfo', 'foreign_key_list'):
                sql = f'PRAGMA {pragma}({table})'
                if db.execute(sql).fetchall() != reference.execute(sql).fetchall():
                    raise ValueError(f'Incompatible EnergyTwin schema: {table} ({pragma})')



def read_db(path):
    return sqlite3.connect(regular(path).resolve().as_uri() + '?mode=ro', uri=True, timeout=1)


def make_private_dir(dest):
    dest = Path(dest)
    # No overwrite or merge; symlink destinations fail mkdir as well.
    dest.mkdir(mode=0o700, parents=False, exist_ok=False)
    return dest


def sync(path):
    with path.open('rb') as f:
        os.fsync(f.fileno())


def sync_dir(path):
    if os.name == 'posix':
        fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)


def backup(source, destination, timeout=120):
    source = regular(source)
    if not 0 < timeout <= 600 or source.stat().st_size > MAX_BYTES:
        raise ValueError('Invalid timeout or database exceeds 16 GiB limit')
    dest = make_private_dir(destination)
    target = dest / NAME
    deadline = time.monotonic() + timeout
    page_size = 0
    def progress(status, remaining, total):
        if total * page_size > MAX_BYTES:
            raise ValueError('Backup exceeds 16 GiB limit')
        if time.monotonic() > deadline:
            raise TimeoutError('SQLite backup deadline exceeded')
    try:
        target.touch(mode=0o600, exist_ok=False)
        with closing(read_db(source)) as src, closing(sqlite3.connect(target)) as dst:
            page_size = src.execute('PRAGMA page_size').fetchone()[0]
            src.backup(dst, pages=128, progress=progress, sleep=0.05)
            dst.execute('PRAGMA journal_mode=DELETE')
            check_db(dst, deadline)
        if target.stat().st_size > MAX_BYTES:
            raise ValueError('Backup exceeds 16 GiB limit')
        sync(target)
        manifest = {'format': 'energytwin-backup-v1', 'database': NAME,
                    'size_bytes': target.stat().st_size, 'sha256': digest(target, deadline)}
        with (dest / MANIFEST).open('x', encoding='utf-8') as f:
            os.fchmod(f.fileno(), 0o600)
            json.dump(manifest, f, sort_keys=True)
            f.write('\n'); f.flush(); os.fsync(f.fileno())
        sync_dir(dest); sync_dir(dest.parent)
        return manifest
    except BaseException:
        shutil.rmtree(dest)
        raise


def restore(bundle, destination, timeout=120):
    bundle = Path(bundle)
    if bundle.is_symlink() or not bundle.is_dir() or not 0 < timeout <= 600:
        raise ValueError('Invalid bundle or timeout')
    manifest_path = regular(bundle / MANIFEST)
    if manifest_path.stat().st_size > 4096:
        raise ValueError('Oversized manifest')
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    if (not isinstance(manifest, dict) or manifest.get('format') != 'energytwin-backup-v1'
        or manifest.get('database') != NAME or type(manifest.get('size_bytes')) is not int
        or not 0 < manifest['size_bytes'] <= MAX_BYTES):
        raise ValueError('Invalid backup manifest')
    source = regular(bundle / NAME)
    if source.stat().st_size != manifest['size_bytes']:
        raise ValueError('Backup size mismatch')
    # A portable backup has no external journal; reject altered bundles.
    if any((bundle / (NAME + suffix)).exists() or (bundle / (NAME + suffix)).is_symlink()
           for suffix in ('-wal', '-shm', '-journal')):
        raise ValueError('Unexpected database sidecar in backup bundle')
    dest = make_private_dir(destination)
    target = dest / NAME
    deadline = time.monotonic() + timeout
    try:
        with source.open('rb') as src, target.open('xb') as dst:
            os.fchmod(dst.fileno(), 0o600)
            h = hashlib.sha256(); size = 0
            while chunk := src.read(1024 * 1024):
                size += len(chunk)
                if size > manifest['size_bytes'] or time.monotonic() > deadline:
                    raise ValueError('Backup size or restore deadline exceeded')
                h.update(chunk); dst.write(chunk)
            if size != manifest['size_bytes'] or h.hexdigest() != manifest.get('sha256'):
                raise ValueError('Backup checksum mismatch')
            dst.flush(); os.fsync(dst.fileno())
        with closing(read_db(target)) as db:
            if db.execute('PRAGMA journal_mode').fetchone()[0] != 'delete':
                raise ValueError('Backup must be a standalone rollback-journal database')
            check_db(db, deadline)
        sync_dir(dest); sync_dir(dest.parent)
        return target
    except BaseException:
        shutil.rmtree(dest)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation', choices=('backup', 'restore'))
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--timeout', type=float, default=120)
    args = parser.parse_args()
    try:
        fn = backup if args.operation == 'backup' else restore
        fn(args.source, args.destination, args.timeout)
    except (OSError, sqlite3.Error, ValueError) as exc:
        parser.exit(1, f'Operation failed: {exc}\n')
    print('Completed and verified. Keep the original data directory until recovery is validated.')


if __name__ == '__main__':
    main()
