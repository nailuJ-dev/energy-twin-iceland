"""P0.8 regressions: coherent totals alone cannot certify corrupt hourly data."""
import unittest
from test_reports import load, render


class EvidenceTests(unittest.TestCase):
    def test_self_consistent_but_impossible_served_heat(self):
        bundle = load('feasible')
        result = bundle['run']['result']
        result['reference']['hours'][0]['served_mwth'] += 1
        result['summary']['reference']['served_mwhth'] += 1
        with self.assertRaises(render.ReportError):
            render.report_view(bundle)

    def test_negative_generation(self):
        bundle = load('feasible')
        bundle['run']['result']['reference']['hours'][0]['generation_mwth'] = -1
        with self.assertRaises(render.ReportError):
            render.report_view(bundle)

    def test_negative_soc(self):
        bundle = load('feasible')
        bundle['run']['result']['reference']['hours'][0]['soc_end_mwhth'] = -1
        with self.assertRaises(render.ReportError):
            render.report_view(bundle)

    def test_negative_shortfall_even_when_totals_agree(self):
        bundle = load('feasible')
        result = bundle['run']['result']
        result['reference']['hours'][0]['unserved_mwth'] = -1
        result['summary']['reference']['unserved_mwhth'] = -1
        with self.assertRaises(render.ReportError):
            render.report_view(bundle)
