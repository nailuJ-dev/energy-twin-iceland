"""Real SQLite migration and persistence tests for optimization run evidence."""
import sqlite3
import tempfile
import unittest
from pathlib import Path

MIGRATIONS = Path(__file__).resolve().parents[2]/'services/api/migrations'


class OptimizationSchemaTests(unittest.TestCase):
    def setUp(self):
        self.folder=tempfile.TemporaryDirectory()
        self.path=Path(self.folder.name)/'optimization.sqlite'
        self.db=sqlite3.connect(self.path)
        self.db.execute('PRAGMA foreign_keys=ON')
        for file in sorted(MIGRATIONS.glob('*.sql')):
            self.db.executescript(file.read_text())
        for identifier in ('client-a','client-b'):
            self.db.execute('INSERT INTO studies(id,name,currency,timezone) VALUES(?,?,?,?)',
                (identifier,'Example site','ISK','Atlantic/Reykjavik'))
        self.db.commit()

    def tearDown(self):
        self.db.close()
        self.folder.cleanup()

    def add(self,run='one',study='client-a',status='optimal',input_hash='input',cost=5.,unserved=None):
        self.db.execute('''INSERT INTO optimization_runs
          (id,study_id,dataset_id,dataset_sha256,input_sha256,engine_sha256,model_version,
           status,sample_count,optimal_cost,diagnostic_unserved_mwhth,cost_saving,input_json,result_json)
           VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
           (run,study,'dataset','datahash',input_hash,'enginehash','p0.4.0',status,24,
            cost,unserved,2.,'{"study":"snapshot"}','{"result":"snapshot"}'))
        self.db.commit()

    def test_optimal_requires_cost_and_no_diagnostic(self):
        self.add()
        with self.assertRaises(sqlite3.IntegrityError):
            self.add('invalid','client-b',cost=None)
        with self.assertRaises(sqlite3.IntegrityError):
            self.add('both','client-b',unserved=3)

    def test_infeasible_never_stores_an_optimal_cost(self):
        self.add(status='infeasible',cost=None,unserved=5)
        with self.assertRaises(sqlite3.IntegrityError):
            self.add('wrong','client-b',status='infeasible',cost=7,unserved=5)

    def test_idempotency_is_study_specific(self):
        self.add()
        with self.assertRaises(sqlite3.IntegrityError):
            self.add('duplicate')
        self.add('another','client-b')
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM optimization_runs').fetchone()[0],2)

    def test_cross_study_query_denied_and_parent_cascade(self):
        self.add()
        self.assertIsNone(self.db.execute('SELECT id FROM optimization_runs WHERE id=? AND study_id=?',('one','client-b')).fetchone())
        self.db.execute('DELETE FROM studies WHERE id=?',('client-a',))
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM optimization_runs').fetchone()[0],0)

    def test_snapshots_persist_after_database_reopen(self):
        self.add()
        self.db.close()
        self.db=sqlite3.connect(self.path)
        self.assertEqual(self.db.execute('SELECT input_json,result_json FROM optimization_runs').fetchone(),
                         ('{"study":"snapshot"}','{"result":"snapshot"}'))

    def test_no_unknown_parent_and_no_invalid_status(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.add('bad','foreign')
        with self.assertRaises(sqlite3.IntegrityError):
            self.add('bad','client-a',status='unverified')

if __name__=='__main__':unittest.main()
