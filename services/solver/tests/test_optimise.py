"""Independently check the economics and feasibility of P0.4 HiGHS dispatch."""
import copy
import unittest
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from optimise import compute, InputError, build_model, SolveError


def source(id, minimum=0, maximum=5, cost=10):
    return {"id":id,"min_mwth":minimum,"max_mwth":maximum,
            "variable_cost_per_mwhth":cost}


def store(initial=0, cap=3, cp=2, dp=2, ce=1, de=1):
    return {"capacity_mwhth":cap,"charge_mwth":cp,"discharge_mwth":dp,
            "charge_efficiency":ce,"discharge_efficiency":de,"initial_soc_mwhth":initial}


def case(demand, sources=None, storage=None, **overrides):
    start = datetime(2025, 1, 1, tzinfo=timezone.utc)
    data = {"model_version":"p0.4.0",
            "sources":sources if sources is not None else [source("one")],
            "storage":storage,
            "hours":[{"timestamp_utc":(start+timedelta(hours=i)).strftime("%Y-%m-%dT%H:%M:%SZ"),
                      "demand_mwth":d} for i,d in enumerate(demand)]}
    data.update(overrides)
    return data


class OptimizerTests(unittest.TestCase):
    def test_one_source_exact_cost(self):
        r=compute(case([2,3,4]))
        self.assertEqual(r["status"],"optimal")
        self.assertAlmostEqual(r["totals"]["variable_cost"],90)
        self.assertEqual(r["totals"]["unserved_mwhth"],0)
        self.assertEqual(r["solver"]["strict_proven_infeasible"],False)

    def test_merit_order(self):
        r=compute(case([4], [source("expensive",maximum=5,cost=100), source("cheap",maximum=3,cost=5)]))
        self.assertAlmostEqual(r["hours"][0]["sources_mwth"]["cheap"],3)
        self.assertAlmostEqual(r["hours"][0]["sources_mwth"]["expensive"],1)
        self.assertAlmostEqual(r["totals"]["variable_cost"],115)

    def test_arbitrage_beats_heuristic(self):
        r=compute(case([1,4], [source("cheap",maximum=2,cost=1),source("peak",maximum=5,cost=10)], store(cap=2)))
        self.assertEqual(r["status"],"optimal")
        self.assertAlmostEqual(r["totals"]["variable_cost"],14)
        self.assertAlmostEqual(r["reference"]["reference_variable_cost"],23)
        self.assertAlmostEqual(r["reference"]["cost_saving"],9)
        self.assertAlmostEqual(r["hours"][0]["charge_mwth"],1)
        self.assertAlmostEqual(r["hours"][1]["discharge_mwth"],1)

    def test_no_storage_no_fabricated_savings(self):
        r=compute(case([1,4], [source("cheap",maximum=2,cost=1),source("peak",maximum=5,cost=10)], store(),use_storage=False))
        self.assertAlmostEqual(r["totals"]["variable_cost"],23)
        self.assertEqual(r["totals"]["charged_mwhth"],0)

    def test_must_run_and_curtailment(self):
        r=compute(case([0,1], [source("must",minimum=2, maximum=2,cost=3)]))
        self.assertEqual(r["status"],"optimal")
        self.assertAlmostEqual(r["totals"]["curtailed_mwhth"],3)
        self.assertAlmostEqual(r["totals"]["variable_cost"],12)

    def test_strict_infeasible_and_relaxation(self):
        r=compute(case([7,8], [source("one",maximum=5)]))
        self.assertEqual(r["status"],"infeasible")
        self.assertTrue(r["solver"]["strict_proven_infeasible"])
        self.assertIsNone(r["totals"])
        self.assertEqual(r["hours"],[])
        self.assertEqual(r["diagnostic"]["status"],"minimum_unserved_relaxation")
        self.assertAlmostEqual(r["diagnostic"]["totals"]["unserved_mwhth"],5,places=5)
        self.assertFalse(r["reference"]["comparable"])
        self.assertIsNone(r["reference"]["cost_saving"])

    def test_storage_efficiency_and_conservation(self):
        s=store(initial=1,cap=2,cp=1,dp=1,ce=.8,de=.7)
        r=compute(case([0,4,1], [source("fixed",minimum=2,maximum=2,cost=10)],s))
        self.assertEqual(r["status"],"infeasible" if r["diagnostic"] else "optimal")
        hours = r["hours"] if r["status"]=="optimal" else r["diagnostic"]["hours"]
        previous=1
        for h in hours:
            self.assertAlmostEqual(sum(h["sources_mwth"].values())+h["discharge_mwth"]+h["unserved_mwth"],
                                   h["demand_mwth"]+h["charge_mwth"]+h["curtailed_mwth"],places=5)
            self.assertAlmostEqual(h["soc_end_mwhth"],previous+.8*h["charge_mwth"]-h["discharge_mwth"]/.7,places=5)
            self.assertFalse(h["charge_mwth"]>1e-6 and h["discharge_mwth"]>1e-6)
            previous=h["soc_end_mwhth"]

    def test_terminal_condition_changes_optimum(self):
        inp=case([4,4],[source("one",maximum=3,cost=10)],store(initial=2,cap=2,cp=2,dp=2))
        free=compute(inp)
        self.assertEqual(free["status"],"optimal")
        self.assertLess(free["totals"]["final_soc_mwhth"],2)
        inp["terminal_soc_policy"]="at_least_initial"
        constrained=compute(inp)
        self.assertEqual(constrained["status"],"infeasible")
        self.assertGreater(constrained["diagnostic"]["totals"]["unserved_mwhth"],0)

    def test_bad_inputs(self):
        bad=case([3]); bad["hours"][0]["demand_mwth"]=float('nan')
        with self.assertRaises(InputError):compute(bad)
        bad=case([1,2]); bad["hours"][1]["timestamp_utc"]="2025-01-01T03:00:00Z"
        with self.assertRaises(InputError):compute(bad)
        bad=case([2],terminal_soc_policy="invented")
        with self.assertRaises(InputError):compute(bad)

    def test_reorder_reproducibility(self):
        a=case([1,4], [source("cheap",maximum=2,cost=1),source("peak",maximum=5,cost=10)],store())
        b=copy.deepcopy(a); b["sources"].reverse()
        self.assertEqual(compute(a),compute(b))

    def test_horizon_168_and_no_concurrent_storage_cycles(self):
        r=compute(case([1,4]*84,[source("cheap",maximum=2,cost=1),source("peak",maximum=5,cost=10)],store()))
        self.assertEqual(r["method"],"highs_milp")
        self.assertEqual(len(r["hours"]),168)
        self.assertTrue(all(not(h["charge_mwth"]>1e-6 and h["discharge_mwth"]>1e-6) for h in r["hours"]))

    def test_annual_lp_non_simultaneous_or_explicit_failure(self):
        r=compute(case([2.]*8760, [source("geo",maximum=3,cost=3)]))
        self.assertEqual(r["status"],"optimal")
        self.assertEqual(r["method"],"highs_lp_independently_audited")
        self.assertEqual(len(r["hours"]),8760)
        self.assertAlmostEqual(r["totals"]["variable_cost"],52560)

# Additional storage-year case executed as a separate test, not mixed with the
# analytic no-storage LP oracle.
def _test_full_year_storage_lp(self):
    sources=[source('geo',maximum=5,cost=10),source('peak',maximum=6,cost=80)]
    demand=[8 if 17<=i%24<22 else 3 for i in range(8760)]
    result=compute(case(demand,sources,store(initial=3,cap=20,cp=4,dp=4,ce=.95,de=.9)))
    self.assertEqual(result['status'],'optimal')
    self.assertEqual(result['method'],'highs_lp_independently_audited')
    self.assertEqual(len(result['hours']),8760)
    self.assertEqual(result['totals']['unserved_mwhth'],0)
    self.assertTrue(all(not(h['charge_mwth']>2e-6 and h['discharge_mwth']>2e-6) for h in result['hours']))
OptimizerTests.test_full_year_storage_lp = _test_full_year_storage_lp

if __name__ == "__main__": unittest.main()
