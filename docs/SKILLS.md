# Skills and agent compatibility

Canonical skills: `.agents/skills/<skill-name>/SKILL.md`.
Claude Code copies: `.claude/skills/<skill-name>/SKILL.md`.
Use `python3 scripts/sync_agent_guidance.py` to regenerate Claude copies and
`CLAUDE.md` plus `.cursor/rules/index.mdc` from `AGENTS.md`.
Use `python3 scripts/sync_agent_guidance.py --check` to fail on drift.

| Skill | Trigger / outcome |
| --- | --- |
| `spec-writer` | Draft numbered scientific/software spec with contracts/tests |
| `spec-closer` | Close spec only with real evidence and test matrix |
| `architecture-review` | Check boundaries, costs, threats and alternatives |
| `tdd` | Independent tests and authentic red-green-refactor cycle |
| `security-audit` | Local/file trust boundaries, job and data security review |
| `accessibility-review` | WCAG-oriented semantic UI and interaction verification |
| `benchmark-runner` | Fair reproducible measurements, raw artifacts, no invented data |
| `energy-balance-optimization-validation` | Unit, energy, storage, LP/MILP and oracle checks |

Every skill has YAML frontmatter with required `name` and `description`, making it
available to compatible skill-aware agents. Actual discovery/invocation depends on
the client version; if unsupported, open `SKILL.md` directly and follow its procedure.
**Skills are instructions, not security policy enforcement.** CI/scripts enforce gates.

Do not install external skills or MCP servers automatically. Audit publisher, pinned
revision, permissions, scripts, outbound connectivity and data access first.
