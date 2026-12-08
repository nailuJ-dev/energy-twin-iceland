"""Stage 2 tests. They do not test business application behaviour."""
from __future__ import annotations
import shutil
import sys
import tempfile
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'scripts'))
from check_foundation import validate
from sync_agent_guidance import synchronize

class FoundationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = ROOT

    def test_existing_foundation_is_valid(self):
        self.assertEqual(validate(self.root), [])

    def test_all_eight_skills_exist(self):
        self.assertEqual(len(list((self.root / '.agents/skills').glob('*/SKILL.md'))), 8)

    def test_adapter_drift_detected(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            shutil.copytree(self.root / '.agents', p / '.agents')
            shutil.copytree(self.root / '.claude', p / '.claude')
            shutil.copytree(self.root / '.cursor', p / '.cursor')
            shutil.copy2(self.root / 'AGENTS.md', p / 'AGENTS.md')
            shutil.copy2(self.root / 'CLAUDE.md', p / 'CLAUDE.md')
            self.assertEqual(synchronize(p, check=True), [])
            (p / 'CLAUDE.md').write_text('bad adapter\n')
            self.assertIn('CLAUDE.md', synchronize(p, check=True))

    def test_skill_frontmatter_breakage_fails(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)
            shutil.copytree(self.root, p / 'repo', ignore=shutil.ignore_patterns(
                '.git', 'target', 'node_modules', '.venv', '__pycache__', 'dist',
                '.local', '.local-docker', 'client-data', 'project-data', 'playwright-report', 'test-results'))
            q=p/'repo' / '.agents/skills/spec-writer/SKILL.md'
            q.write_text('This is not a skill.')
            errors=validate(p/'repo')
            self.assertTrue(any('frontmatter' in x.lower() for x in errors))

    def test_release_gate_requires_lockfiles_and_does_not_fake_success(self):
        check=(self.root / 'scripts/check.sh').read_text()
        gate=(self.root / 'scripts/check_p08.sh').read_text()
        self.assertIn('exec ./scripts/check_p08.sh',check)
        self.assertIn('exec python3 scripts/qualify.py', gate)
        from qualify import suite
        gates = {g.name: g for g in suite()}
        self.assertIn('services/api/Cargo.lock', gates['rust-tests'].files)
        self.assertIn('--locked', gates['rust-tests'].command)
        self.assertIn('apps/web/package-lock.json', gates['npm-install'].files)
        self.assertIn('scripts/smoke_application.sh', gates['application-smoke'].command)
        self.assertIn('rust-build', gates['application-smoke'].after)
        self.assertIn('web-build', gates['application-smoke'].after)
    def test_bootstrap_is_inspection_only(self):
        script = (self.root / 'scripts/bootstrap.sh').read_text()
        for forbidden in ['sudo ', 'curl ', 'wget ', 'rm -rf', 'brew install', 'apt install']:
            self.assertNotIn(forbidden, script)

    def test_stage3_is_labelled_as_partial_runtime(self):
        for f in ['README.md','STATUS.md','docs/DEPLOYMENT.md']:
            doc=(self.root/f).read_text().lower()
            self.assertIn('p0.8', doc, f)
            self.assertTrue('not qualified' in doc or 'not a qualified release' in doc or 'not released' in doc, f)

if __name__ == '__main__':
    unittest.main()
