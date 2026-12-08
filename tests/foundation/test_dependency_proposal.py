"""Synthetic pip report tests; no remote wheel is downloaded."""
import copy
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts'))
from dependency_proposal import candidate_lock


def wheel(name='NumPy', version='2.3.5', requested=True):
    return {'metadata': {'name': name, 'version': version}, 'requested': requested,
            'is_direct': False, 'download_info': {'url': f'https://files.pythonhosted.org/packages/{name}-{version}-py3-none-any.whl',
            'archive_info': {'hashes': {'sha256': 'a' * 64}}}}


class DependencyProposalTests(unittest.TestCase):
    def setUp(self):
        self.report = {'version': '1', 'environment': {'python_version': '3.13'},
                       'install': [wheel(), wheel('Pillow', '12.0.0', False)]}
        self.direct = {'numpy': '2.3.5'}

    def test_hash_lock_sorted_includes_transitive(self):
        result = candidate_lock(self.report, self.direct)
        self.assertIn('numpy==2.3.5 --hash=sha256:' + 'a'*64, result)
        self.assertIn('pillow==12.0.0 --hash=sha256:' + 'a'*64, result)
        self.assertIn('UNREVIEWED', result)

    def test_missing_direct_or_wrong_version_rejected(self):
        for direct in ({'scipy': '1.17.0'}, {'numpy': '1.0'}):
            with self.assertRaises(ValueError):
                candidate_lock(self.report, direct)

    def test_untrusted_url_and_source_archive_rejected(self):
        for url in ('https://evil.example/a.whl', 'https://files.pythonhosted.org.evil.example/a.whl', 'https://files.pythonhosted.org/a.tar.gz', 'https://x@files.pythonhosted.org/a.whl', 'http://files.pythonhosted.org/a.whl'):
            data = copy.deepcopy(self.report)
            data['install'][0]['download_info']['url'] = url
            with self.assertRaises(ValueError):
                candidate_lock(data, self.direct)

    def test_missing_or_malformed_hash_rejected(self):
        for digest in ('', 'g'*64, 'a'*63):
            data = copy.deepcopy(self.report)
            data['install'][0]['download_info']['archive_info']['hashes']['sha256'] = digest
            with self.assertRaises(ValueError):
                candidate_lock(data, self.direct)

    def test_duplicate_normalized_name_rejected(self):
        self.report['install'].append(wheel('numpy'))
        with self.assertRaises(ValueError):
            candidate_lock(self.report, self.direct)

    def test_direct_url_or_unexpected_requested_dependency_rejected(self):
        for key in ('is_direct', 'requested'):
            data = copy.deepcopy(self.report)
            data['install'][1][key] = True
            with self.assertRaises(ValueError):
                candidate_lock(data, self.direct)

    def test_requirements_injection_rejected(self):
        self.report['install'][0]['metadata']['version'] = '2.3.5\n--index-url https://evil.example'
        with self.assertRaises(ValueError):
            candidate_lock(self.report, self.direct)
