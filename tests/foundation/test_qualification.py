"""Independent checks of the qualification verdict and prerequisite graph."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
import qualify


class QualificationTests(unittest.TestCase):
    def run_suite(self, gates):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / 'evidence'
            code = qualify.run_gates(gates, out, Path(d))
            return code, json.loads((out / 'summary.json').read_text())

    def test_failure_does_not_hide_independent_result(self):
        fail = qualify.Gate('bad', (sys.executable, '-c', 'raise SystemExit(4)'))
        good = qualify.Gate('good', (sys.executable, '-c', 'print(42)'))
        child = qualify.Gate('child', good.command, after=('bad',))
        code, result = self.run_suite((fail, good, child))
        self.assertEqual(code, 1)
        self.assertEqual(result['verdict'], 'NOT_PASSED')
        self.assertEqual([x['status'] for x in result['gates'].values()], ['FAIL', 'PASS', 'BLOCKED'])
        self.assertEqual(result['gates']['bad']['exit_code'], 4)

    def test_missing_tool_and_lock_never_count_as_pass(self):
        gate = qualify.Gate('missing', ('never-a-tool',), ('never-a-tool',), ('missing.lock',))
        with patch.object(qualify.shutil, 'which', return_value=None):
            code, result = self.run_suite((gate,))
        self.assertEqual(code, 1)
        self.assertEqual(result['gates']['missing']['status'], 'BLOCKED')
        self.assertEqual(len(result['gates']['missing']['reasons']), 2)

    def test_all_pass_and_empty_suite(self):
        code, result = self.run_suite((qualify.Gate('ok', (sys.executable, '-c', 'pass')),))
        self.assertEqual((code, result['verdict']), (0, 'PASS'))
        code, result = self.run_suite(())
        self.assertEqual((code, result['verdict']), (1, 'NOT_PASSED'))

    def test_timeout_is_failure(self):
        code, result = self.run_suite((qualify.Gate('slow', (sys.executable, '-c', 'import time; time.sleep(2)'), timeout=0.1),))
        self.assertEqual(code, 1)
        self.assertEqual(result['gates']['slow']['status'], 'FAIL')

    def test_no_overwrite_of_evidence(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            with self.assertRaises(FileExistsError):
                qualify.run_gates((), out)

    def test_real_gate_graph_is_ordered_unique(self):
        seen = set()
        for gate in qualify.suite():
            self.assertNotIn(gate.name, seen)
            self.assertTrue(set(gate.after) <= seen)
            seen.add(gate.name)
        self.assertIn('application-smoke', seen)
        self.assertIn('runtime-contract', seen)

    def test_node_gate_explicitly_discovers_test_files(self):
        gate = next(g for g in qualify.suite() if g.name == 'web-unit')
        self.assertGreater(len(gate.command), 2)
        self.assertTrue(all((ROOT / path).is_file() for path in gate.command[2:]))

    def test_invalid_gate_graph_rejected_before_execution(self):
        good = qualify.Gate('ok', (sys.executable, '-c', 'pass'))
        for gates in ((good, good), (qualify.Gate('../escape', good.command),), (qualify.Gate('bad', good.command, after=('later',)),)):
            with tempfile.TemporaryDirectory() as d:
                out = Path(d) / 'evidence'
                with self.assertRaises(ValueError):
                    qualify.run_gates(gates, out)
                self.assertFalse(out.exists())

    def test_empty_or_skipped_tests_fail(self):
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            start = Path(d)
            cmd = [sys.executable, str(ROOT / 'scripts/run_unittest.py'), str(start)]
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 1)
            (start / 'test_skip.py').write_text('import unittest\nclass Test(unittest.TestCase):\n @unittest.skip("missing dependency")\n def test_noop(self): pass\n')
            self.assertEqual(subprocess.run(cmd, capture_output=True).returncode, 1)
