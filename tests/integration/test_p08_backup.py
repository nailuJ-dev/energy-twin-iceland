"""Actual SQLite WAL backup and restore, using the complete migration chain."""
import json
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
import backup
import recovery_evidence


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / 'live.sqlite'
        self.db = sqlite3.connect(self.source)
        self.addCleanup(self.db.close)
        self.db.execute('PRAGMA journal_mode=WAL')
        self.db.execute('PRAGMA wal_autocheckpoint=0')
        self.db.execute('PRAGMA foreign_keys=ON')
        for migration in sorted((ROOT / 'services/api/migrations').glob('*.sql')):
            self.db.executescript(migration.read_text())
        self.db.execute("INSERT INTO studies(id,name,currency,timezone) VALUES('one','Original','ISK','Atlantic/Reykjavik')")
        self.db.commit()
        self.bundle = self.root / 'backup'
        self.restored = self.root / 'restored'

    def test_wal_snapshot_committed_only_and_reopen(self):
        self.db.execute("INSERT INTO studies(id,name,currency,timezone) VALUES('two','Uncommitted','ISK','UTC')")
        m = backup.backup(self.source, self.bundle)
        self.assertEqual(len(m['sha256']), 64)
        self.db.commit()
        p = backup.restore(self.bundle, self.restored)
        with sqlite3.connect(p) as db:
            self.assertEqual(db.execute('SELECT id FROM studies').fetchall(), [('one',)])
        self.assertEqual(p.stat().st_mode & 0o777, 0o600)
        self.assertEqual(self.restored.stat().st_mode & 0o777, 0o700)

    def test_restore_refuses_tampering_and_cleans_partial(self):
        backup.backup(self.source, self.bundle)
        p = self.bundle / backup.NAME
        with p.open('r+b') as f:
            f.seek(100); f.write(b'corrupted')
        with self.assertRaisesRegex(ValueError, 'checksum'):
            backup.restore(self.bundle, self.restored)
        self.assertFalse(self.restored.exists())

    def test_existing_destination_never_overwritten(self):
        backup.backup(self.source, self.bundle)
        self.restored.mkdir(); marker = self.restored / 'keep'; marker.write_text('safe')
        with self.assertRaises(FileExistsError):
            backup.restore(self.bundle, self.restored)
        with self.assertRaises(FileExistsError):
            backup.backup(self.source, self.bundle)
        self.assertEqual(marker.read_text(), 'safe')

    def test_rejects_non_energytwin_database(self):
        p = self.root / 'unrelated.sqlite'
        with sqlite3.connect(p) as db:
            db.execute('CREATE TABLE unrelated(a)')
        with self.assertRaisesRegex(ValueError, 'EnergyTwin'):
            backup.backup(p, self.bundle)
        self.assertFalse(self.bundle.exists())

    def test_rejects_symlink_source(self):
        p = self.root / 'link.sqlite'; p.symlink_to(self.source)
        with self.assertRaises(ValueError):
            backup.backup(p, self.bundle)

    def test_rejects_manifest_path_traversal(self):
        backup.backup(self.source, self.bundle)
        p = self.bundle / backup.MANIFEST
        m = json.loads(p.read_text()); m['database'] = '../live.sqlite'; p.write_text(json.dumps(m))
        with self.assertRaises(ValueError):
            backup.restore(self.bundle, self.restored)
        self.assertFalse(self.restored.exists())

    def test_rejects_unexpected_wal(self):
        backup.backup(self.source, self.bundle)
        (self.bundle / (backup.NAME + '-wal')).touch()
        with self.assertRaisesRegex(ValueError, 'sidecar'):
            backup.restore(self.bundle, self.restored)

    def test_rejects_corrupt_source(self):
        p = self.root / 'bad.sqlite'; p.write_bytes(b'not sqlite')
        with self.assertRaises(sqlite3.DatabaseError):
            backup.backup(p, self.bundle)
        self.assertFalse(self.bundle.exists())

    def test_rejects_tables_with_incompatible_schema(self):
        p = self.root / 'fake.sqlite'
        with sqlite3.connect(p) as db:
            for table in sorted(backup.TABLES):
                db.execute(f'CREATE TABLE {table}(bogus TEXT)')
        with self.assertRaisesRegex(ValueError, 'schema'):
            backup.backup(p, self.bundle)
        self.assertFalse(self.bundle.exists())

    def test_logical_recovery_detects_equal_count_changed_content(self):
        before = recovery_evidence.snapshot(self.source)
        backup.backup(self.source, self.bundle)
        p = backup.restore(self.bundle, self.restored)
        self.assertEqual(before, recovery_evidence.snapshot(p))
        with sqlite3.connect(p) as db:
            db.execute("UPDATE studies SET name='Changed' WHERE id='one'")
        after = recovery_evidence.snapshot(p)
        self.assertEqual(before['tables']['studies']['count'], after['tables']['studies']['count'])
        self.assertNotEqual(before['tables']['studies']['sha256'], after['tables']['studies']['sha256'])

    def test_hash_deadline_fails(self):
        with self.assertRaises(TimeoutError):
            backup.digest(self.source, 0)
