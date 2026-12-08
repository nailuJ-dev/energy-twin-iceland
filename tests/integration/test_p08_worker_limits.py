"""Run the exact embedded bootstrap in isolated Python, not the unbuilt Rust API."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
BOOT = (ROOT / 'services/api/src/worker_limits.py').read_text()


def execute(script, payload=b'', *args):
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1')
    return subprocess.run([sys.executable, '-I', '-c', BOOT, '30', str(script), *args],
                          input=payload, capture_output=True, timeout=40, env=env)


class WorkerLimitsTests(unittest.TestCase):
    @unittest.skipUnless(sys.platform.startswith('linux'), 'Linux address-space cap only')
    def test_limits_and_allocation_rejection(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'probe.py'
            p.write_text('import resource, mmap, json\n'
                         'assert resource.getrlimit(resource.RLIMIT_AS)[0] <= 2 * 1024**3\n'
                         'assert resource.getrlimit(resource.RLIMIT_CPU)[0] <= 32\n'
                         'assert resource.getrlimit(resource.RLIMIT_CORE)[0] == 0\n'
                         'assert resource.getrlimit(resource.RLIMIT_FSIZE)[0] <= 64 * 1024**2\n'
                         'try:\n mmap.mmap(-1, 3 * 1024**3)\nexcept (OSError, OverflowError):\n print("bounded")\nelse:\n raise RuntimeError("unexpected mapping")\n')
            proc = execute(p)
            self.assertEqual(proc.returncode, 0, proc.stderr.decode())
            self.assertEqual(proc.stdout.strip(), b'bounded')

    def test_real_solver_under_bootstrap(self):
        p = ROOT / 'services/solver/optimise.py'
        fixture = {'model_version':'p0.4.0','sources':[{'id':'one','min_mwth':0.,'max_mwth':5.,'variable_cost_per_mwhth':10.}],
                   'storage':None,'hours':[{'timestamp_utc':'2025-01-01T00:00:00Z','demand_mwth':2.}]}
        proc = execute(p, json.dumps(fixture).encode())
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        self.assertEqual(json.loads(proc.stdout)['totals']['variable_cost'],20.)

    def test_report_arguments_and_isolation(self):
        p = ROOT / 'services/reports/render.py'
        fixture = (ROOT / 'tests/fixtures/p06-feasible.json').read_bytes()
        proc = execute(p, fixture, '--format', 'html')
        self.assertEqual(proc.returncode, 0, proc.stderr.decode())
        self.assertTrue(proc.stdout.startswith(b'<!doctype html>'))
