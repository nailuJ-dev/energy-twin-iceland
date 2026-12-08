import sqlite3,tempfile,unittest
from pathlib import Path
MIGRATIONS=Path(__file__).resolve().parents[2]/'services/api/migrations'
class TestRunSchema(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.p=Path(self.tmp.name)/'db.sqlite';self.db=sqlite3.connect(self.p);self.db.execute('PRAGMA foreign_keys=ON')
  for m in sorted(MIGRATIONS.glob('*.sql')):self.db.executescript(m.read_text())
  self.db.execute("INSERT INTO studies(id,name,currency,timezone) VALUES('one','Site','ISK','Atlantic/Reykjavik')")
  self.db.execute("INSERT INTO studies(id,name,currency,timezone) VALUES('two','Site','ISK','Atlantic/Reykjavik')");self.db.commit()
 def tearDown(self):self.db.close();self.tmp.cleanup()
 def add(self,id='r1',study='one',hash='h'):
  self.db.execute('INSERT INTO simulation_runs(id,study_id,dataset_id,dataset_sha256,input_sha256,engine_sha256,model_version,status,sample_count,unserved_mwhth,variable_cost,input_json,result_json) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',(id,study,'d1','dhash',hash,'eng','p0.3.0','feasible',24,0,12,'{}','{}'));self.db.commit()
 def test_fk(self):
  with self.assertRaises(sqlite3.IntegrityError):self.add(study='unknown')
 def test_unique_inputs(self):
  self.add();
  with self.assertRaises(sqlite3.IntegrityError):self.add('other')
 def test_scoping(self):
  self.add();self.assertIsNone(self.db.execute('SELECT id FROM simulation_runs WHERE id=? AND study_id=?',('r1','two')).fetchone())
 def test_snapshot_reopen(self):
  self.add();self.db.close();self.db=sqlite3.connect(self.p)
  self.assertEqual(self.db.execute('SELECT variable_cost FROM simulation_runs').fetchone()[0],12)
 def test_study_delete_cascades(self):
  self.add();self.db.execute("DELETE FROM studies WHERE id='one'");self.assertEqual(self.db.execute('SELECT COUNT(*) FROM simulation_runs').fetchone()[0],0)
 def test_invalid_status(self):
  self.add();
  with self.assertRaises(sqlite3.IntegrityError):self.db.execute("UPDATE simulation_runs SET status='bad'")
