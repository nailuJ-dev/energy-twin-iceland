#!/usr/bin/env python3
"""Check every declared direct Python runtime/test version and OpenAPI version."""
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]


def main():
    failures = []
    for rel in ('services/solver/requirements.lock', 'services/reports/requirements-test.lock', 'services/qualification/requirements-test.lock'):
        for raw in (ROOT / rel).read_text().splitlines():
            line = raw.partition('#')[0].strip()
            if not line:
                continue
            name, sep, expected = line.partition('==')
            if not sep or not name or not expected:
                failures.append(f'Unsupported requirement: {line}')
                continue
            try:
                actual = version(name)
            except PackageNotFoundError:
                actual = 'NOT_INSTALLED'
            print(f'{name}: installed={actual}, required={expected}')
            if actual != expected:
                failures.append(f'{name}: version mismatch')
    try:
        import yaml
        contract = yaml.safe_load((ROOT / 'docs/API.openapi.yaml').read_text())
        if contract['info']['version'] != '0.6.0':
            failures.append('Unexpected OpenAPI version')
    except (ImportError, ValueError, KeyError, TypeError) as exc:
        failures.append(f'OpenAPI check failed: {exc}')
    for failure in failures:
        print(f'FAIL: {failure}', file=sys.stderr)
    return int(bool(failures))


if __name__ == '__main__':
    raise SystemExit(main())
