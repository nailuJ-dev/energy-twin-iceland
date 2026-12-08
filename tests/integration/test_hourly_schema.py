"""Real SQLite migration/integrity/backup tests for P0.2.
Not a substitute for Rust HTTP and CSV-parser tests.
"""
import sqlite3
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MIGRATIONS = sorted((ROOT / 'services/api/migrations').glob('*.sql'))


class HourlySchemaTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.db_path = str(Path(self.temp.name) / 'hourly.sqlite')
        self.db = sqlite3.connect(self.db_path)
        self.db.execute('PRAGMA foreign_keys=ON')
        for migration in MIGRATIONS:
            self.db.executescript(migration.read_text())
        self.db.execute("INSERT INTO studies(id,name,currency,timezone) VALUES('study-a','Study A','ISK','Atlantic/Reykjavik')")
        self.db.execute("INSERT INTO studies(id,name,currency,timezone) VALUES('study-b','Study B','ISK','Atlantic/Reykjavik')")
        self.insert_dataset()

    def tearDown(self):
        self.db.close()
        self.temp.cleanup()

    def insert_dataset(self):
        self.db.execute("""INSERT INTO hourly_datasets (
            id,study_id,name,kind,source_note,original_filename,sample_count,
            gap_hours,outlier_count,start_utc,end_utc,sha256,original_csv
        ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""", (
            'dataset-a','study-a','Sample','synthetic','Illustrative','original.csv',
            2,0,0,'2025-01-01T00:00:00Z','2025-01-01T01:00:00Z','a'*64,'RAW ORIGINAL'
        ))
        self.db.execute("""INSERT INTO hourly_samples(dataset_id,timestamp_utc,demand_mwth,
          production_mwth,temperature_c,price_per_mwhth,flags) VALUES(?,?,?,?,?,?,?)""",
          ('dataset-a','2025-01-01T00:00:00Z',8.3,7.5,-1.5,45.0,''))

    def test_preserves_raw_csv_and_data(self):
        dataset = self.db.execute('SELECT original_csv,sha256,kind FROM hourly_datasets WHERE id=?',('dataset-a',)).fetchone()
        self.assertEqual(dataset, ('RAW ORIGINAL','a'*64,'synthetic'))
        self.assertEqual(self.db.execute('SELECT demand_mwth FROM hourly_samples').fetchone()[0],8.3)

    def test_disallows_duplicate_hour(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute('INSERT INTO hourly_samples VALUES (?,?,?,?,?,?,?)',
              ('dataset-a','2025-01-01T00:00:00Z',1,1,1,1,''))

    def test_disallows_invalid_numeric_ranges(self):
        for value in [-1,-3]:
            with self.assertRaises(sqlite3.IntegrityError):
                self.db.execute('INSERT INTO hourly_samples VALUES (?,?,?,?,?,?,?)',
                  ('dataset-a','2025-01-01T01:00:00Z',value,1,1,1,''))
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute('INSERT INTO hourly_samples VALUES (?,?,?,?,?,?,?)',
              ('dataset-a','2025-01-01T01:00:00Z',1,1,100,1,''))

    def test_disallows_cross_dataset_foreign_key(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute('INSERT INTO hourly_samples VALUES (?,?,?,?,?,?,?)',
              ('missing','2025-01-01T00:00:00Z',1,1,0,1,''))

    def test_cascade_deletes_only_parent_study(self):
        self.db.execute("DELETE FROM studies WHERE id='study-a'")
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM hourly_samples').fetchone()[0],0)
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM hourly_datasets').fetchone()[0],0)
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM studies').fetchone()[0],1)

    def test_hourly_daily_query(self):
        self.db.execute('INSERT INTO hourly_samples VALUES (?,?,?,?,?,?,?)',
            ('dataset-a','2025-01-01T01:00:00Z',4,2,0,30,''))
        row = self.db.execute('SELECT COUNT(*), AVG(demand_mwth), MAX(demand_mwth) FROM hourly_samples WHERE dataset_id=?',('dataset-a',)).fetchone()
        self.assertEqual(row[0],2)
        self.assertAlmostEqual(row[1],6.15)
        self.assertEqual(row[2],8.3)

    def test_backup_restores_datasets_and_samples(self):
        self.db.commit()
        backup = sqlite3.connect(str(Path(self.temp.name)/'restored.sqlite'))
        self.db.backup(backup)
        self.assertEqual(backup.execute('SELECT COUNT(*) FROM hourly_samples').fetchone()[0],1)
        self.assertEqual(backup.execute('SELECT original_csv FROM hourly_datasets').fetchone()[0],'RAW ORIGINAL')
        backup.close()


if __name__ == '__main__': unittest.main()
