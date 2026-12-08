"""P0.5 independent analytic examples: no field-performance claims."""
import copy
import math
import sys
import unittest
from pathlib import Path
from datetime import datetime,timedelta,timezone
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scenarios import compute, changed_inputs, InputError, simple_summary


def fixture(demand=None, sources=None, storage=None, **kw):
    demand = [2.,8.,2.,8.] if demand is None else demand
    sources = sources if sources is not None else [
        {'id':'geo','min_mwth':0.,'max_mwth':4.,'variable_cost_per_mwhth':1.},
        {'id':'backup','min_mwth':0.,'max_mwth':10.,'variable_cost_per_mwhth':10.}]
    start=datetime(2025,1,1,tzinfo=timezone.utc)
    inp={'model_version':'p0.5.0','sources':sources,'storage':storage,
         'baseline_use_storage': storage is not None,'terminal_soc_policy':'free',
         'currency':'ISK','dataset_kind':'synthetic',
         'hours':[{'timestamp_utc':(start+timedelta(hours=i)).strftime('%Y-%m-%dT%H:%M:%SZ'),
                   'demand_mwth':d} for i,d in enumerate(demand)],
         'variant':{'kind':'demand_change','demand_multiplier':1.1}}
    inp.update(kw)
    return inp


class ScenarioTests(unittest.TestCase):
    def test_demand_change_analytic(self):
        r=compute(fixture(demand=[3,3],variant={'kind':'demand_change','demand_multiplier':2.}))
        self.assertEqual(r['status'],'compared')
        self.assertAlmostEqual(r['summary']['reference']['variable_cost'],6.)
        self.assertAlmostEqual(r['summary']['variant']['variable_cost'],48.)
        self.assertAlmostEqual(r['summary']['variable_cost_delta'],42.)
        self.assertAlmostEqual(r['summary']['demand_delta_mwhth'],6.)

    def test_cold_snap_window_does_not_change_other_hours(self):
        inp=fixture(variant={'kind':'cold_snap','demand_multiplier':1.5,'start_hour':1,'duration_hours':2})
        base,change,_=changed_inputs(inp)
        self.assertEqual([h['demand_mwth'] for h in base['hours']],[2,8,2,8])
        self.assertEqual([h['demand_mwth'] for h in change['hours']],[2,12,3,8])
        self.assertNotIn('source_availability',inp['hours'][0])

    def test_outage_reduces_available_source_capacity_only_in_window(self):
        inp=fixture(variant={'kind':'partial_outage','source_id':'geo','availability_fraction':0.25,'start_hour':1,'duration_hours':2})
        base,other,_=changed_inputs(inp)
        self.assertEqual(other['hours'][0].get('source_availability'),None)
        self.assertEqual(other['hours'][1]['source_availability']['geo'],0.25)
        self.assertEqual(other['hours'][3].get('source_availability'),None)
        r=compute(inp)
        self.assertEqual(r['status'],'compared')
        self.assertAlmostEqual(r['reference']['hours'][1]['sources_mwth']['geo'],4.)
        self.assertAlmostEqual(r['variant']['hours'][1]['sources_mwth']['geo'],1.)
        self.assertGreater(r['summary']['variable_cost_delta'],0)

    def test_outage_must_run_minimum_is_scaled(self):
        src=[{'id':'must','min_mwth':3.,'max_mwth':4.,'variable_cost_per_mwhth':2.}]
        inp=fixture(demand=[0.,0.],sources=src,variant={
            'kind':'partial_outage','source_id':'must','availability_fraction':0.,'start_hour':0,'duration_hours':2})
        r=compute(inp)
        self.assertAlmostEqual(r['variant']['totals']['generation_mwhth'],0.)
        self.assertAlmostEqual(r['reference']['totals']['curtailed_mwhth'],6.)

    def test_add_storage_reduces_variable_cost_without_capex_claims(self):
        store={'capacity_mwhth':2.,'charge_mwth':2.,'discharge_mwth':2.,
               'charge_efficiency':1.,'discharge_efficiency':1.,'initial_soc_mwhth':0.}
        inp=fixture(demand=[1.,6.],variant={'kind':'add_storage','storage':store})
        r=compute(inp)
        self.assertEqual(r['status'],'compared')
        self.assertLess(r['summary']['variable_cost_delta'],0.)
        self.assertIn('CAPEX',r['summary']['warning'])
        self.assertEqual(inp['storage'],None)

    def test_strict_infeasibility_returns_no_cost_delta(self):
        inp=fixture(demand=[2.,6.],sources=[{'id':'a','min_mwth':0.,'max_mwth':2.,'variable_cost_per_mwhth':5.}],
            variant={'kind':'demand_change','demand_multiplier':0.5})
        r=compute(inp)
        self.assertEqual(r['status'],'not_strictly_comparable')
        self.assertIsNone(r['summary']['variable_cost_delta'])
        self.assertIsNone(r['summary']['reference']['variable_cost'])
        self.assertGreater(r['summary']['reference']['unserved_mwhth'],0.)
        self.assertGreater(r['summary']['reference']['diagnostic_cost_not_feasible'],0.)

    def test_infeasible_variant_never_claims_savings(self):
        inp=fixture(demand=[2,4],sources=[{'id':'a','min_mwth':0.,'max_mwth':5.,'variable_cost_per_mwhth':5.}],
            variant={'kind':'cold_snap','demand_multiplier':2.})
        r=compute(inp)
        self.assertIsNone(r['summary']['variable_cost_delta'])
        self.assertEqual(r['variant']['status'],'infeasible')

    def test_outage_source_validation(self):
        inp=fixture(variant={'kind':'partial_outage','source_id':'wrong','availability_fraction':0})
        with self.assertRaises(InputError):compute(inp)

    def test_time_window_validation(self):
        inp=fixture(variant={'kind':'cold_snap','demand_multiplier':1.2,'start_hour':3,'duration_hours':2})
        with self.assertRaises(InputError):compute(inp)

    def test_numeric_and_bool_injection_rejected(self):
        for multiplier in [True,float('nan'),float('inf'),-1.,'1.2']:
            inp=fixture(variant={'kind':'demand_change','demand_multiplier':multiplier})
            with self.assertRaises(InputError):compute(inp)

    def test_extra_variant_fields_rejected(self):
        inp=fixture(variant={'kind':'demand_change','demand_multiplier':1.,'hidden':'bad'})
        with self.assertRaises(InputError):compute(inp)

    def test_nonzero_terminal_policy_without_storage_is_rejected(self):
        inp=fixture(terminal_soc_policy='at_least_initial')
        with self.assertRaises(InputError):compute(inp)

    def test_add_storage_rejects_existing_baseline(self):
        store={'capacity_mwhth':2.,'charge_mwth':2.,'discharge_mwth':2.,
               'charge_efficiency':1.,'discharge_efficiency':1.,'initial_soc_mwhth':0.}
        inp=fixture(storage=store,variant={'kind':'add_storage','storage':store})
        with self.assertRaises(InputError):compute(inp)

    def test_leap_year_horizon(self):
        inp=fixture(demand=[3.]*8784,variant={'kind':'cold_snap','demand_multiplier':1.1,'start_hour':160,'duration_hours':24})
        leap_start=datetime(2024,1,1,tzinfo=timezone.utc)
        for i,h in enumerate(inp['hours']):
            h['timestamp_utc']=(leap_start+timedelta(hours=i)).strftime('%Y-%m-%dT%H:%M:%SZ')
        r=compute(inp)
        self.assertEqual(r['reference']['hours'][0]['timestamp_utc'],'2024-01-01T00:00:00Z')
        self.assertEqual(r['reference']['hours'][-1]['timestamp_utc'],'2024-12-31T23:00:00Z')
        self.assertEqual(len(r['reference']['hours']),8784)
        self.assertEqual(len(r['variant']['hours']),8784)

    def test_original_input_unchanged(self):
        inp=fixture(variant={'kind':'partial_outage','source_id':'geo','availability_fraction':0.})
        frozen=copy.deepcopy(inp)
        compute(inp)
        self.assertEqual(inp,frozen)

if __name__=='__main__':unittest.main()
