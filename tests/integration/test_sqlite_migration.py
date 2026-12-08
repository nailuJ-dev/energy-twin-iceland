"""Independent SQLite real-schema tests; do not substitute for Rust HTTP tests."""
import sqlite3
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MIGRATION = (ROOT / 'services/api/migrations/202611170001_init.sql').read_text()


class DatabaseMigrationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.temp.name)/'study.sqlite')
        self.db = sqlite3.connect(self.db_path)
        self.db.execute('PRAGMA foreign_keys=ON')
        self.db.executescript(MIGRATION)
        self.db.execute("INSERT INTO studies (id, name, currency, timezone) VALUES ('s1','Study','ISK','Atlantic/Reykjavik')")

    def tearDown(self):
        self.db.close()
        self.temp.cleanup()

    def add_source(self, min_mwth=1, max_mwth=6, cost=50, study='s1'):
        self.db.execute('INSERT INTO sources (id,study_id,name,kind,min_mwth,max_mwth,variable_cost_per_mwhth) VALUES (?,?,?,?,?,?,?)',
                        ('src',study,'Source','geothermal',min_mwth,max_mwth,cost))

    def test_schema_persists_after_reopen(self):
        self.add_source()
        self.db.commit()
        self.db.close()
        self.db = sqlite3.connect(self.db_path)
        self.assertEqual(self.db.execute('SELECT max_mwth FROM sources WHERE id="src"').fetchone()[0],6.0)

    def test_negative_capacity_rejected_by_sqlite(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.add_source(max_mwth=-1)

    def test_reverse_min_max_rejected_by_sqlite(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.add_source(min_mwth=8,max_mwth=1)

    def test_unknown_parent_rejected_by_foreign_key(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.add_source(study='missing')

    def test_storage_efficiency_and_soc_checks(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute('INSERT INTO thermal_storage VALUES (?,?,?,?,?,?,?)',('s1',15,3,3,1.2,0.9,5))
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute('INSERT INTO thermal_storage VALUES (?,?,?,?,?,?,?)',('s1',15,3,3,0.95,0.9,16))
        self.db.execute('INSERT INTO thermal_storage VALUES (?,?,?,?,?,?,?)',('s1',15,3,3,0.95,0.9,5))
        self.assertEqual(self.db.execute('SELECT initial_soc_mwhth FROM thermal_storage').fetchone()[0],5)

    def test_cascade_delete_study_equipment(self):
        self.add_source()
        self.db.execute('INSERT INTO thermal_storage VALUES (?,?,?,?,?,?,?)',('s1',15,3,3,0.95,0.9,5))
        self.db.execute("DELETE FROM studies WHERE id='s1'")
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM sources').fetchone()[0],0)
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM thermal_storage').fetchone()[0],0)

    def test_consistent_backup_restore_offline(self):
        self.add_source()
        self.db.commit()
        target=sqlite3.connect(str(Path(self.temp.name)/'restored.sqlite'))
        self.db.backup(target)
        self.assertEqual(target.execute('SELECT COUNT(*) FROM sources').fetchone()[0],1)
        target.close()

if __name__ == '__main__':
    unittest.main()
