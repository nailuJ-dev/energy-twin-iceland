#!/usr/bin/env python3
"""Run independent qualification gates; missing prerequisites never count as passes."""
from __future__ import annotations
import argparse
from dataclasses import dataclass
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
PYTHON = sys.executable
CARGO = ('cargo',)
LOCKS = ('services/api/Cargo.lock', 'apps/web/package-lock.json')
API = ('--manifest-path', 'services/api/Cargo.toml')

@dataclass(frozen=True)
class Gate:
    name: str
    command: tuple[str, ...]
    tools: tuple[str, ...] = ()
    files: tuple[str, ...] = ()
    after: tuple[str, ...] = ()
    timeout: int = 180


def suite():
    return (
        Gate('foundation-structure', (PYTHON, 'scripts/check_foundation.py')),
        Gate('foundation-tests', (PYTHON, 'scripts/run_unittest.py', 'tests/foundation')),
        Gate('sqlite-tests', (PYTHON, 'scripts/run_unittest.py', 'tests/integration')),
        Gate('science-tests', (PYTHON, 'scripts/run_unittest.py', 'services/solver/tests')),
        Gate('report-tests', (PYTHON, 'scripts/run_unittest.py', 'services/reports/tests')),
        Gate('web-unit', ('node', '--test', *(str(p.relative_to(ROOT)) for p in sorted((ROOT / 'apps/web/tests').glob('*.test.js')))), ('node',)),
        Gate('python-dependency-consistency', (PYTHON, '-m', 'pip', 'check')),
        Gate('runtime-contract', (PYTHON, 'scripts/check_runtime.py')),
        Gate('rust-format', (*CARGO, 'fmt', *API, '--all', '--', '--check'), CARGO),
        Gate('rust-clippy', (*CARGO, 'clippy', '--locked', *API, '--all-targets', '--', '-D', 'warnings'), CARGO, LOCKS[:1], timeout=900),
        Gate('rust-tests', (*CARGO, 'test', '--locked', *API, '--all-targets'), CARGO, LOCKS[:1], ('runtime-contract',), 900),
        Gate('rust-audit', (*CARGO, 'audit', '--file', LOCKS[0]), ('cargo', 'cargo-audit'), LOCKS[:1], timeout=300),
        Gate('python-audit', ('pip-audit', '--require-hashes', '-r', 'services/qualification/requirements-linux-x86_64-py313.lock'), ('pip-audit',), ('services/qualification/requirements-linux-x86_64-py313.lock',), timeout=300),
        Gate('npm-install', ('npm', 'ci', '--ignore-scripts', '--prefix', 'apps/web'), ('npm',), LOCKS[1:], timeout=600),
        Gate('npm-audit', ('npm', 'audit', '--prefix', 'apps/web', '--audit-level=high'), ('npm',), LOCKS[1:], timeout=300),
        Gate('web-build', ('npm', 'run', 'build', '--prefix', 'apps/web'), ('npm',), after=('npm-install',), timeout=300),
        Gate('rust-build', (*CARGO, 'build', '--locked', '--release', *API), CARGO, LOCKS[:1], timeout=900),
        Gate('application-smoke', ('sh', 'scripts/smoke_application.sh'), ('npm',), after=('runtime-contract', 'web-build', 'rust-build'), timeout=900),
    )


def run_gates(gates, out: Path, root: Path = ROOT):
    gates = tuple(gates)
    seen = set()
    for gate in gates:
        if not gate.name or not all(c.isascii() and (c.isalnum() or c in '-_') for c in gate.name) or gate.name in seen:
            raise ValueError('invalid or duplicate gate name')
        if not set(gate.after) <= seen or not gate.command or gate.timeout <= 0:
            raise ValueError('invalid gate dependency, command or timeout')
        seen.add(gate.name)
    out.mkdir(mode=0o700, parents=False, exist_ok=False)
    results = {}
    env = dict(os.environ, OPENBLAS_NUM_THREADS='1', OMP_NUM_THREADS='1')
    for gate in gates:
        start = time.monotonic()
        reasons = [f'missing tool: {t}' for t in gate.tools if not shutil.which(t)]
        reasons += [f'missing file: {f}' for f in gate.files if not (root / f).is_file()]
        reasons += [f'prerequisite not passed: {n}' for n in gate.after if results.get(n, {}).get('status') != 'PASS']
        record = {'command': list(gate.command), 'status': 'BLOCKED', 'exit_code': None, 'reasons': reasons}
        if not reasons:
            with (out / f'{gate.name}.log').open('xb') as log:
                try:
                    # No shell expansion, no unbounded output retained in memory.
                    with subprocess.Popen(gate.command, cwd=root, env=env, stdout=log,
                                          stderr=subprocess.STDOUT, start_new_session=True) as child:
                        try:
                            code = child.wait(timeout=gate.timeout)
                            record.update(status='PASS' if code == 0 else 'FAIL', exit_code=code)
                        except (subprocess.TimeoutExpired, KeyboardInterrupt) as exc:
                            # Kill the ordinary process group (not an OS sandbox).
                            try:
                                os.killpg(child.pid, signal.SIGKILL)
                            except ProcessLookupError:
                                pass
                            child.wait()
                            if isinstance(exc, KeyboardInterrupt):
                                raise
                            record.update(status='FAIL', reasons=['deadline exceeded'])
                except OSError as exc:
                    record.update(status='BLOCKED', reasons=[str(exc)])
        record['seconds'] = round(time.monotonic() - start, 3)
        results[gate.name] = record
        print(f'{gate.name}: {record["status"]}', flush=True)
        # Persist partial results; interruption cannot be mistaken for completion.
        write_summary(out, results, complete=False)
    write_summary(out, results, complete=True)
    return 0 if all(r['status'] == 'PASS' for r in results.values()) and results else 1


def write_summary(out, results, complete):
    verdict = 'PASS' if complete and results and all(r['status'] == 'PASS' for r in results.values()) else 'NOT_PASSED'
    data = {'scope': 'automated native application checks only; not release certification',
            'complete': complete, 'verdict': verdict, 'gates': results}
    tmp = out / 'summary.tmp'
    tmp.write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
    tmp.replace(out / 'summary.json')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True, type=Path, help='new private directory for synthetic qualification logs')
    args = parser.parse_args()
    return run_gates(suite(), args.out.resolve())


if __name__ == '__main__':
    raise SystemExit(main())
