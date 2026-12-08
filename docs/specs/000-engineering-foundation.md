# SPEC-000 — Engineering factory (Stage 2)

Status: IMPLEMENTED IN ARCHIVE; verification is local and separate from CI upload.

## Need

Make a durable Codex Web engineering context without requiring interactive terminals,
Docker-in-Docker, paid services or falsely passing application tests.

## Invariants

1. `AGENTS.md` stays short; deep domain instructions are on-demand skills.
2. Claude and Cursor adapters are generated and checked from canonical instructions.
3. Stage 2 checks work with Python standard library; no network access necessary.
4. Full app gate fails until all app paths and test packages exist; no fake green build.
5. No demo claims, numerical results, production deployment or data licences invented.
6. Apache-2.0 licence present; client data/secrets excluded from Git.
7. GitHub workflow has minimum read permissions and no untrusted code escalation.

## Negative cases

- Mutating generated adapter must make `--check` and foundation validator fail.
- Removing a skill/frontmatter must fail.
- Inserting a fake secret into a tracked file must fail the lightweight sanity scan.
- Missing app sources must cause `scripts/check.sh` nonzero, with useful message.
- Bootstrap must not silently install tools or delete existing local content.

## Acceptance / evidence

Run and record: `python3 scripts/check_foundation.py` and
`python3 -m unittest discover -s tests/foundation -v`.
CI remote result remains NOT EXECUTED until push to the actual repository.
Do not close the specification until tests and files match the recorded status.
