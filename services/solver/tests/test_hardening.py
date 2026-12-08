"""Independent regressions discovered by the P0.6 audit."""
import unittest
from types import SimpleNamespace
import numpy as np
from test_optimise import case, source, store
from test_scenarios import fixture
from optimise import _parse, build_model, _checked_result, SolveError
from scenarios import compute as scenario, changed_inputs, InputError
from thermal import compute as simulate

class Hardening(unittest.TestCase):
    def test_explicit_null_optional_window_matches_omitted(self):
        data=fixture(variant={'kind':'cold_snap','demand_multiplier':1.2,'start_hour':None,'duration_hours':None})
        _, changed,_=changed_inputs(data)
        self.assertAlmostEqual(changed['hours'][0]['demand_mwth'],2.4)

    def test_added_storage_cannot_import_free_initial_energy(self):
        data=fixture(demand=[2.,2.],variant={'kind':'add_storage','storage':store(initial=2.)})
        with self.assertRaises(InputError): scenario(data)

    def test_large_storage_cannot_mask_heat_balance_error(self):
        a=case([1.], [source('one')],store(cap=1e6))
        sources,hours,storage,policy,_=_parse(a)
        m=build_model(sources,hours,storage,policy)
        x=np.zeros(len(m.lower_vars)); x[0]=1.005
        with self.assertRaises(SolveError): _checked_result(m,SimpleNamespace(status=0,x=x),False)

    def test_diagnostic_unserved_cannot_exceed_demand(self):
        a=case([1.,3.], [source('one')]); sources,hours,storage,policy,_=_parse(a)
        m=build_model(sources,hours,storage,policy)
        x=np.zeros(len(m.lower_vars)); x[4]=1.; x[5]=2.; x[m.width]=3.
        with self.assertRaises(SolveError): _checked_result(m,SimpleNamespace(status=0,x=x),True)

    def test_empty_storage_is_invalid(self):
        a=case([1.],storage={}); a['model_version']='p0.3.0'
        with self.assertRaises(InputError): simulate(a)

    def test_non_object_source_is_invalid(self):
        a=case([1.],sources=[None]); a['model_version']='p0.3.0'
        with self.assertRaises(InputError): simulate(a)
