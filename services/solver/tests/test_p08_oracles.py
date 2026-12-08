"""Independent exact reference cases, not a second production solver."""
from itertools import product
import unittest
from test_optimise import case, source, store
from optimise import compute


def enumerate_lossless_two_source(demands, initial, cap, terminal):
    # Tiny integral fixture: all quantities in 1-MWh increments, unit efficiency,
    # two sources bounded at 2 and 3 MWth, storage power 2 MWth, free curtailment.
    # This is an independent exhaustive discrete oracle, not a general LP proof.
    frontier = {initial: 0}
    for demand in demands:
        following = {}
        for soc, cost in frontier.items():
            for cheap, peak, change in product(range(3), range(4), range(-2, 3)):
                final = soc + change
                if not 0 <= final <= cap or cheap + peak < demand + change:
                    continue
                candidate = cost + cheap + 10 * peak
                following[final] = min(following.get(final, float('inf')), candidate)
        frontier = following
    return min(cost for soc, cost in frontier.items() if soc >= terminal)


class IndependentOracles(unittest.TestCase):
    def test_lossless_storage_exact_enumeration(self):
        for demands, initial, terminal in [([1,4,0,4],0,0),([4,1,3],2,2),([2,4,0,4],1,1)]:
            with self.subTest(demands=demands, initial=initial):
                inp = case(demands,[source('cheap',maximum=2,cost=1),source('peak',maximum=3,cost=10)],
                           store(initial=initial,cap=2,cp=2,dp=2),terminal_soc_policy='at_least_initial')
                r = compute(inp)
                self.assertEqual(r['status'],'optimal')
                self.assertAlmostEqual(r['totals']['variable_cost'],enumerate_lossless_two_source(demands,initial,2,terminal),places=5)

    def test_leap_year_merit_order_with_exact_annual_cost(self):
        r = compute(case([3.]*8784,[source('cheap',maximum=2,cost=4),source('peak',maximum=3,cost=9)]))
        self.assertEqual(r['status'],'optimal')
        self.assertEqual(len(r['hours']),8784)
        self.assertAlmostEqual(r['totals']['variable_cost'],8784*17,places=5)
        self.assertAlmostEqual(r['totals']['served_mwhth'],8784*3,places=5)
