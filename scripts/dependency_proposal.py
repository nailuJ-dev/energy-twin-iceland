#!/usr/bin/env python3
"""Convert a target-specific pip resolution report into an UNREVIEWED hash lock.

This validates report shape and declared direct pins, not wheel authenticity,
license compliance or vulnerability status. No installation or network access.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import re
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
NAME = re.compile(r'[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?\Z')
VERSION = re.compile(r'[A-Za-z0-9][A-Za-z0-9.!+_-]*\Z')
DIGEST = re.compile(r'[0-9a-f]{64}\Z')


def normalize(name):
    if not isinstance(name, str) or not NAME.fullmatch(name):
        raise ValueError('invalid package name')
    return re.sub(r'[-_.]+', '-', name).lower()


def pinned_direct(paths):
    direct = {}
    for path in paths:
        for raw in path.read_text(encoding='utf-8').splitlines():
            line = raw.partition('#')[0].strip()
            if not line:
                continue
            name, sep, version = line.partition('==')
            name = normalize(name)
            if not sep or not VERSION.fullmatch(version) or name in direct:
                raise ValueError('unsupported or duplicate direct requirement')
            direct[name] = version
    return direct


def candidate_lock(report, direct):
    if not isinstance(report, dict) or report.get('version') != '1' or not isinstance(report.get('install'), list):
        raise ValueError('unsupported pip report')
    found = {}
    requested = {}
    for entry in report['install']:
        try:
            name = normalize(entry['metadata']['name'])
            version = entry['metadata']['version']
            url = urlsplit(entry['download_info']['url'])
            digest = entry['download_info']['archive_info']['hashes']['sha256']
            is_direct, is_requested = entry['is_direct'], entry['requested']
        except (KeyError, TypeError, AttributeError) as exc:
            raise ValueError('malformed report entry') from exc
        if (not isinstance(version, str) or not VERSION.fullmatch(version)
                or name in found or is_direct is not False or type(is_requested) is not bool):
            raise ValueError('invalid, duplicate or direct-URL package')
        if (url.scheme != 'https' or url.netloc != 'files.pythonhosted.org'
                or not url.path.endswith('.whl') or url.query or url.fragment
                or not isinstance(digest, str) or not DIGEST.fullmatch(digest)):
            raise ValueError('expected a hashed wheel from files.pythonhosted.org')
        found[name] = f'{name}=={version} --hash=sha256:{digest}'
        if is_requested:
            requested[name] = version
    if not found or requested != direct:
        raise ValueError('resolved direct requirements differ from declared pins')
    return '# UNREVIEWED platform-specific wheel lock; review report, target, licenses and advisories.\n' + '\n'.join(found[k] for k in sorted(found)) + '\n'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('report', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('requirements', nargs='+', type=Path)
    args = parser.parse_args()
    result = candidate_lock(json.loads(args.report.read_text()), pinned_direct(args.requirements))
    with args.output.open('x', encoding='utf-8') as file:
        file.write(result)


if __name__ == '__main__':
    main()
