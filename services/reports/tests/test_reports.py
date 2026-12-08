"""P0.6 report generation: safety, source correctness and PDF readability."""
import csv
import hashlib
import io
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'services'/'reports'))
import render


def load(which):
    return json.loads((ROOT/'tests'/'fixtures'/('p06-'+which+'.json')).read_text(encoding='utf-8'))


class Reports(unittest.TestCase):
    def test_feasible_label_and_no_invented_roi(self):
        b=load('feasible');v=render.report_view(b)
        self.assertTrue(v['comparable'])
        text=render.html_report(v).decode('utf-8')
        self.assertIn('49,200.00 ISK',text)
        self.assertIn('not an investment ROI',text)
        self.assertIn('Illustrative Reykjavík heat site',text)
        self.assertIn('SYNTHETIC',text)
        self.assertIn('Input SHA-256',text)
        self.assertNotIn('forecast was verified',text)

    def test_infeasible_no_cost_difference_and_diagnostic_only(self):
        v=render.report_view(load('infeasible'))
        self.assertFalse(v['comparable'])
        self.assertIsNone(v['summary']['variable_cost_delta'])
        self.assertIn('INFEASIBLE',render.html_report(v).decode())
        self.assertIn('Not comparable',render.html_report(v).decode())
        self.assertIn('RELAXED DIAGNOSTIC',render.hourly_csv(v).decode())

    def test_untrusted_names_and_user_notes_are_escaped(self):
        b=load('feasible')
        b['study']['name']='<img src=x onerror=alert(1)>'
        b['run']['input']['sources'][0]['name']='<script>alert(1)</script>'
        b['run']['result']['notes']=['<svg/onload=alert(1)>']
        data=render.render(b,'html').decode('utf-8')
        self.assertIn('&lt;img',data)
        self.assertIn('&lt;script&gt;',data)
        self.assertIn('&lt;svg/',data)
        self.assertNotIn('<script>',data)
        self.assertNotIn('<img src=x',data)

    def test_never_report_infeasible_cost_even_if_injected(self):
        b=load('infeasible');b['run']['result']['summary']['variable_cost_delta']=5.
        with self.assertRaises(render.ReportError):render.report_view(b)
        b=load('feasible');b['run']['result']['summary']['variable_cost_delta']=13.
        with self.assertRaises(render.ReportError):render.report_view(b)

    def test_cross_study_bundle_refused(self):
        b=load('feasible');b['run']['study_id']='other-study'
        with self.assertRaises(render.ReportError):render.report_view(b)

    def test_invalid_numeric_hour_rejected(self):
        b=load('feasible');b['run']['result']['reference']['hours'][0]['demand_mwth']=float('nan')
        with self.assertRaises(render.ReportError):render.report_view(b)

    def test_timestamps_must_match(self):
        b=load('feasible');b['run']['result']['variant']['hours'][0]['timestamp_utc']='2022-01-02T00:00:00Z'
        with self.assertRaises(render.ReportError):render.report_view(b)

    def test_csv_full_hourly_evidence(self):
        view=render.report_view(load('feasible'))
        data=render.render(load('feasible'),'csv').decode()
        rows=list(csv.DictReader(io.StringIO(data)))
        self.assertEqual(len(rows),24)
        self.assertEqual(len(rows[0]),15)
        self.assertEqual(rows[0]['reference_status'],'Strict optimal dispatch')
        self.assertEqual(float(rows[0]['reference_demand_mwth']),2.)
        self.assertEqual(float(rows[0]['variant_demand_mwth']),2.5)

    def test_manifest_hashes_stable_and_source_bound(self):
        b=load('feasible');m=json.loads(render.render(b,'manifest'))
        self.assertEqual(m['dataset_sha256'],b['run']['dataset_sha256'])
        self.assertEqual(m['engine_sha256'],b['run']['engine_sha256'])
        self.assertEqual(m['dataset_sha256'],hashlib.sha256((ROOT/'tests'/'fixtures'/'p06-source-24h.csv').read_bytes()).hexdigest())
        self.assertNotEqual(m['engine_sha256'],'b'*64)
        self.assertEqual(m['report_bundle_sha256'],hashlib.sha256(render.canonical(b)).hexdigest())
        self.assertEqual(m['renderer_sha256'],hashlib.sha256((ROOT/'services'/'reports'/'render.py').read_bytes()).hexdigest())
        self.assertEqual(render.render(b,'manifest'),render.render(b,'manifest'))

    def test_pdf_is_deterministic_extractable_and_has_three_pages(self):
        from pypdf import PdfReader
        b=load('feasible')
        p1=render.render(b,'pdf');p2=render.render(b,'pdf')
        self.assertEqual(hashlib.sha256(p1).digest(),hashlib.sha256(p2).digest())
        reader=PdfReader(io.BytesIO(p1));self.assertEqual(len(reader.pages),3)
        content='\n'.join(p.extract_text() or '' for p in reader.pages)
        self.assertIn('EnergyTwin',content)
        self.assertIn('Reykjavík',content)
        self.assertIn('49,200.00',content)
        self.assertIn('Dataset SHA-256',content)
        proc=subprocess.run([sys.executable,'-I',str(ROOT/'services'/'reports'/'render.py'),'--format','pdf'],input=render.canonical(b),capture_output=True,timeout=15,check=True)
        self.assertTrue(proc.stdout.startswith(b'%PDF-'))

    def test_isolated_process_cli_formats_and_unknown_format(self):
        path=ROOT/'services'/'reports'/'render.py'
        input_bytes=render.canonical(load('feasible'))
        for kind,signature in [('html',b'<!doctype html>'),('csv',b'timestamp_utc,'),('manifest',b'{')]:
            proc=subprocess.run([sys.executable,'-I',str(path),'--format',kind],input=input_bytes,
                                capture_output=True,timeout=15,check=True)
            self.assertTrue(proc.stdout.startswith(signature))
        proc=subprocess.run([sys.executable,'-I',str(path),'--format','zip'],input=input_bytes,
                           capture_output=True,timeout=5)
        self.assertNotEqual(proc.returncode,0)

    def test_pdf_cli_requires_approved_runtime(self):
        from unittest.mock import patch
        with patch.object(render,'version',return_value='4.4.9'):
            with self.assertRaisesRegex(render.ReportError,'PDF disabled'):
                render.render(load('feasible'),'pdf')

    def test_summary_cannot_disagree_with_hourly_cost(self):
        b=load('feasible')
        b['run']['result']['summary']['reference']['variable_cost'] += 100
        b['run']['result']['summary']['variant']['variable_cost'] += 100
        with self.assertRaises(render.ReportError):render.report_view(b)

    def test_manifests_do_not_introduce_wall_clock(self):
        b=load('feasible');out=render.render(b,'manifest')
        self.assertNotIn(b'generated_at',out)
        self.assertIn(b'run_created_at_utc',out)


if __name__=='__main__':unittest.main()
