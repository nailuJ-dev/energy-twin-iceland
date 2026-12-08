"""SQLite schema tests for immutable paired scenario evidence, not HTTP tests."""
import sqlite3
import tempfile
import unittest
from pathlib import Path
MIGRATIONS=Path(__file__).resolve().parents[2]/'services/api/migrations'

class ScenarioSchemaTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)/'db.sqlite'
        self.db=sqlite3.connect(self.path)
        self.db.execute('PRAGMA foreign_keys=ON')
        for path in sorted(MIGRATIONS.glob('*.sql')): self.db.executescript(path.read_text())
        for ident in ('study-a','study-b'):
            self.db.execute('INSERT INTO studies(id,name,currency,timezone) VALUES(?,?,?,?)',
                (ident,'Scenario client','ISK','Atlantic/Reykjavik'))
        self.db.commit()

    def tearDown(self):
        self.db.close();self.tmp.cleanup()

    def add(self,ident='one',study='study-a',hash='a'*64,status='compared',
            baseline='optimal',variant='optimal',reference_cost=200.,variant_cost=150.,delta=-50.):
        self.db.execute('''INSERT INTO scenario_runs(
            id,study_id,dataset_id,dataset_sha256,input_sha256,engine_sha256,model_version,
            scenario_kind,status,reference_status,variant_status,sample_count,
            reference_cost,variant_cost,variable_cost_delta,input_json,result_json)
            VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)''',
            (ident,study,'dataset', '0'*64,hash,'1'*64,'p0.5.0','partial_outage',status,
             baseline,variant,24,reference_cost,variant_cost,delta,'{"study":"snapshot"}','{"status":"snapshot"}'))
        self.db.commit()

    def test_valid_comparison_and_reopen(self):
        self.add();self.db.close();self.db=sqlite3.connect(self.path)
        self.assertEqual(self.db.execute('SELECT variable_cost_delta FROM scenario_runs').fetchone(),(-50.,))

    def test_reject_unjustified_cost_delta(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.add(status='not_strictly_comparable',variant='infeasible',variant_cost=None,delta=2.)

    def test_reject_infeasible_declared_compared(self):
        with self.assertRaises(sqlite3.IntegrityError):
            self.add(status='compared',variant='infeasible',variant_cost=20.,delta=-80.)

    def test_accept_infeasible_variant_without_savings(self):
        self.add(status='not_strictly_comparable',variant='infeasible',variant_cost=None,delta=None)
        self.assertIsNone(self.db.execute('SELECT variable_cost_delta FROM scenario_runs').fetchone()[0])

    def test_cross_study_ids_and_unique_run(self):
        self.add()
        self.assertIsNone(self.db.execute("SELECT id FROM scenario_runs WHERE id='one' AND study_id='study-b'").fetchone())
        with self.assertRaises(sqlite3.IntegrityError):self.add(ident='duplicate')
        self.add(ident='two',study='study-b')
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM scenario_runs').fetchone()[0],2)

    def test_fk_and_cascade(self):
        with self.assertRaises(sqlite3.IntegrityError): self.add(study='unknown')
        self.add()
        self.db.execute("DELETE FROM studies WHERE id='study-a'")
        self.assertEqual(self.db.execute('SELECT COUNT(*) FROM scenario_runs').fetchone()[0],0)

    def test_dataset_delete_does_not_erase_snapshot(self):
        self.add()
        self.assertEqual(self.db.execute('SELECT input_json,result_json FROM scenario_runs').fetchone(),
            ('{"study":"snapshot"}','{"status":"snapshot"}'))

    def test_scenario_type_restricted(self):
        self.add()
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("UPDATE scenario_runs SET scenario_kind='magic' WHERE id='one'")

if __name__=='__main__':unittest.main()
