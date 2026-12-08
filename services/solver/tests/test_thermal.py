import unittest,sys
from pathlib import Path
from datetime import datetime,timedelta,timezone
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from thermal import compute,InputError

def example(demands,sources=None,storage=None):
    start=datetime(2025,1,1,tzinfo=timezone.utc)
    return {'model_version':'p0.3.0','sources':sources or [{'id':'one','min_mwth':0,'max_mwth':4,'variable_cost_per_mwhth':10}], 'storage':storage,'hours':[{'timestamp_utc':(start+timedelta(hours=i)).strftime('%Y-%m-%dT%H:%M:%SZ'),'demand_mwth':d} for i,d in enumerate(demands)]}

class ThermalTests(unittest.TestCase):
    def test_single_source(self):
        t=compute(example([3,3]))['totals'];self.assertEqual(t['generation_mwhth'],6);self.assertEqual(t['variable_cost'],60)
    def test_infeasible(self):
        t=compute(example([5,5]));self.assertEqual(t['status'],'infeasible');self.assertEqual(t['totals']['unserved_mwhth'],2)
    def test_charge_discharge(self):
        s=[{'id':'a','min_mwth':2,'max_mwth':2,'variable_cost_per_mwhth':1}]
        b=dict(capacity_mwhth=1,charge_mwth=1,discharge_mwth=1,charge_efficiency=1,discharge_efficiency=1,initial_soc_mwhth=0)
        t=compute(example([1,3],s,b));self.assertEqual([x['soc_end_mwhth'] for x in t['hours']],[1,0]);self.assertEqual(t['status'],'feasible')
    def test_efficiency(self):
        s=[{'id':'a','min_mwth':2,'max_mwth':2,'variable_cost_per_mwhth':1}]
        b=dict(capacity_mwhth=2,charge_mwth=1,discharge_mwth=1,charge_efficiency=.9,discharge_efficiency=.8,initial_soc_mwhth=0)
        t=compute(example([1],s,b));self.assertAlmostEqual(t['totals']['final_soc_mwhth'],.9)
    def test_spill(self):
        s=[{'id':'a','min_mwth':5,'max_mwth':5,'variable_cost_per_mwhth':2}]
        b=dict(capacity_mwhth=1,charge_mwth=1,discharge_mwth=1,charge_efficiency=1,discharge_efficiency=1,initial_soc_mwhth=0)
        t=compute(example([0,0],s,b));self.assertAlmostEqual(t['totals']['curtailed_mwhth'],9)
    def test_order(self):
        s=[{'id':'z','min_mwth':0,'max_mwth':3,'variable_cost_per_mwhth':20},{'id':'a','min_mwth':0,'max_mwth':3,'variable_cost_per_mwhth':10}]
        a=example([4],s); b=example([4],list(reversed(s)))
        self.assertEqual(compute(a),compute(b));self.assertEqual(compute(a)['hours'][0]['sources_mwth']['a'],3)
    def test_bad_nan(self):
        with self.assertRaises(InputError):compute(example([float('nan')]))
    def test_bad_gap(self):
        x=example([2,2]);x['hours'][1]['timestamp_utc']='2025-01-01T03:00:00Z'
        with self.assertRaises(InputError):compute(x)
    def test_bad_storage(self):
        b=dict(capacity_mwhth=1,charge_mwth=1,discharge_mwth=1,charge_efficiency=1.1,discharge_efficiency=1,initial_soc_mwhth=0)
        with self.assertRaises(InputError):compute(example([1],storage=b))
    def test_year(self):
        x=example([3]);start=datetime(2025,1,1,tzinfo=timezone.utc)
        x['hours']=[{'timestamp_utc':(start+timedelta(hours=i)).strftime('%Y-%m-%dT%H:%M:%SZ'),'demand_mwth':3} for i in range(8760)]
        t=compute(x);self.assertEqual(len(t['hours']),8760);self.assertEqual(t['totals']['variable_cost'],262800)
    def test_independent_balance(self):
        s=[{'id':'a','min_mwth':2,'max_mwth':4,'variable_cost_per_mwhth':10}]
        b=dict(capacity_mwhth=3,charge_mwth=2,discharge_mwth=2,charge_efficiency=.9,discharge_efficiency=.8,initial_soc_mwhth=1)
        t=compute(example([0,2,5,0,8,1],s,b));previous=1
        for h in t['hours']:
            self.assertAlmostEqual(sum(h['sources_mwth'].values())+h['discharge_mwth']+h['unserved_mwth'],h['demand_mwth']+h['charge_mwth']+h['curtailed_mwth'])
            self.assertAlmostEqual(h['soc_end_mwhth'],previous+.9*h['charge_mwth']-h['discharge_mwth']/.8)
            self.assertFalse(h['charge_mwth'] and h['discharge_mwth']);previous=h['soc_end_mwhth']
if __name__=='__main__':unittest.main()
