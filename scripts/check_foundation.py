#!/usr/bin/env python3
"""Stage-2-only, fail-closed structural validation; not an app audit."""
from __future__ import annotations
import argparse
from pathlib import Path
import re
import sys
from sync_agent_guidance import synchronize

SKILLS = {
    'spec-writer', 'spec-closer', 'architecture-review', 'tdd',
    'security-audit', 'accessibility-review', 'benchmark-runner',
    'energy-balance-optimization-validation',
}
REQUIRED = (
    'LICENSE', 'NOTICE', 'README.md', 'AGENTS.md', 'CLAUDE.md', 'STATUS.md',
    'HANDOFF.md', 'BACKLOG.md', '.env.example', '.gitignore',
    'docs/INDEX.md', 'docs/THREAT_MODEL.md', 'docs/QUALITY_GATES.md',
    'docs/BENCHMARK_PLAN.md', 'docs/TEST_PLAN.md', 'docs/DATA_SOURCES.md',
    'docs/NUMERICAL_VALIDATION.md', 'docs/SKILLS.md',
    'docs/architecture/ADR-0001-local-first.md',
    'docs/architecture/ADR-0002-optimization.md',
    'docs/specs/000-engineering-foundation.md',
    'docs/specs/001-energy-model-contract.md',
    '.github/workflows/foundation.yml', '.github/workflows/application.yml',
    'scripts/bootstrap.sh', 'scripts/check.sh',
    'scripts/check_application.sh', 'scripts/sync_agent_guidance.py',
    'tests/foundation/test_foundation.py', '.cursor/rules/index.mdc',
)

def validate(root: Path) -> list[str]:
    errors = []
    for p in REQUIRED:
        if not (root / p).is_file():
            errors.append('Missing required file: ' + p)
    skills_dir = root / '.agents/skills'
    if not skills_dir.is_dir():
        errors.append('Canonical skills directory missing')
        return errors
    names = {p.name for p in skills_dir.iterdir() if p.is_dir()}
    if names != SKILLS:
        errors.append('Expected skills ' + str(sorted(SKILLS)) + ', got ' + str(sorted(names)))
    for name in sorted(SKILLS):
        f = skills_dir / name / 'SKILL.md'
        if not f.is_file():
            errors.append('Missing SKILL.md: ' + name)
            continue
        data = f.read_text(encoding='utf-8')
        if not data.startswith('---\n') or '\n---\n' not in data[4:]:
            errors.append('Invalid frontmatter: ' + name)
            continue
        front = data.split('\n---\n', 1)[0]
        if not re.search(r'^name:\s*' + re.escape(name) + r'\s*$', front, flags=re.M):
            errors.append('Wrong skill name: ' + name)
        if not re.search(r'^description:\s*.{15,}', front, flags=re.M):
            errors.append('Description too short or missing: ' + name)
        if len(data.splitlines()) < 12:
            errors.append('Skill too shallow: ' + name)
    try:
        mismatches = synchronize(root, check=True)
        for p in mismatches:
            errors.append('Agent adapter drift: ' + p)
    except Exception as exc:
        errors.append('Cannot check agent adapters: ' + str(exc))
    # Basic protection against accidentally committing obvious private key materials.
    # Dedicated secrets scanners are mandatory once real app exists.
    for p in root.rglob('*'):
        if not p.is_file() or any(part in {'.git', '__pycache__', 'node_modules', 'target'} for part in p.parts):
            continue
        if p.suffix.lower() in {'.zip', '.png', '.jpg', '.pdf', '.sqlite', '.db'}:
            continue
        if p.name in {'check_foundation.py', 'test_foundation.py'}:
            continue
        content = p.read_text(encoding='utf-8', errors='replace')
        if re.search(r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----', content):
            errors.append('Possible private key in: ' + str(p.relative_to(root)))
        if p.name == '.env':
            errors.append('Live .env must not be included in archive')
    workflow = root / '.github/workflows/foundation.yml'
    if workflow.is_file():
        content = workflow.read_text(encoding='utf-8')
        if 'permissions:' not in content or 'contents: read' not in content:
            errors.append('Foundation CI must request only read permissions')
        if 'scripts/check_foundation.py' not in content or 'unittest discover' not in content:
            errors.append('Foundation CI must actually run validator and unit tests')
    return errors

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    root = args.root.resolve()
    errors = validate(root)
    if errors:
        for e in errors: print('FAIL:', e, file=sys.stderr)
        return 1
    print('PASS: Stage 2 engineering foundation structure, skills and adapters verified.')
    print('NOT EXECUTED: application build, E2E, solver, benchmarks, Docker, deployment, GitHub CI.')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
