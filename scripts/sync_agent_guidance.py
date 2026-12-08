#!/usr/bin/env python3
"""Generate/verify checked agent adapters from AGENTS.md and canonical skills.

Requires only Python standard library. No network and no external agents.
"""
from __future__ import annotations
import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]

def expected(root: Path) -> dict[Path, bytes]:
    canonical = (root / 'AGENTS.md').read_text(encoding='utf-8').rstrip() + '\n'
    result = {
        root / 'CLAUDE.md': (
            '# Claude Code guidance — generated from AGENTS.md\n\n'
            '<!-- Do not edit directly. Run python3 scripts/sync_agent_guidance.py -->\n\n'
            + canonical).encode('utf-8'),
        root / '.cursor/rules/index.mdc': (
            '---\n'
            'description: Canonical EnergyTwin Iceland engineering rules (generated)\n'
            'alwaysApply: true\n'
            '---\n\n'
            '<!-- Generated from AGENTS.md; do not edit directly. -->\n\n'
            + canonical).encode('utf-8'),
    }
    for skill in sorted((root / '.agents/skills').glob('*/SKILL.md')):
        result[root / '.claude/skills' / skill.parent.name / 'SKILL.md'] = skill.read_bytes()
    return result

def synchronize(root: Path, check: bool) -> list[str]:
    mismatches = []
    for file, content in expected(root).items():
        if not file.is_file() or file.read_bytes() != content:
            mismatches.append(str(file.relative_to(root)))
            if not check:
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_bytes(content)
    # A stale adapter must not masquerade as an authoritative skill.
    canon = {p.parent.name for p in (root / '.agents/skills').glob('*/SKILL.md')}
    for p in (root / '.claude/skills').glob('*/SKILL.md'):
        if p.parent.name not in canon:
            mismatches.append('stale:' + str(p.relative_to(root)))
    return mismatches

def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--root', type=Path, default=ROOT)
    args = parser.parse_args()
    try:
        mismatch = synchronize(args.root.resolve(), args.check)
    except (OSError, UnicodeError) as exc:
        print('ADAPTER ERROR:', exc, file=sys.stderr)
        return 2
    if mismatch and args.check:
        print('AGENT ADAPTER DRIFT:', ', '.join(mismatch), file=sys.stderr)
        return 1
    if mismatch:
        print('Generated adapters:', ', '.join(mismatch))
    else:
        print('Agent adapters are in sync.')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
