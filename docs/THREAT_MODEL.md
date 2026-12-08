# Threat model — Stage 2 architecture proposal

## Trust boundaries and assets

Assets: confidential consultant/client site topology, pricing, hourly demand,
private reports, solver job outputs, local authentication material (if any), source
code and CI release artefacts. Attackers may provide malformed CSV, embedded HTML,
malicious file paths or oversized optimisation requests; a shared workstation also
allows other OS users to read files if filesystem permissions are wrong.

| Threat | Mitigation required | Test |
| --- | --- | --- |
| Path traversal in uploaded names | Generate random file IDs, canonical workspace confinement | `../../secret` upload rejected |
| CSV formula injection | Neutralise formula prefixes in spreadsheet exports | Export round-trip does not execute formulas |
| Malicious UTF-8/CSV/JSON | strict parse, size, depth, row and CPU limits | fuzz/negative parser fixtures |
| Report XSS | escape imported strings, CSP, no raw HTML | script payload remains inert |
| Study data leak | server checks study ownership for every route/job | cross-study ID denied |
| Solver resource denial | bounded queue, timeouts and workers, quotas | oversized horizon rejected |
| Job duplication/race | idempotency key + transactional claim/lease | concurrent retry produces one logical run |
| Private files in logs | structured redaction and allowlist metrics | log inspection fixtures |
| Remote network exposure | loopback default, explicit reviewed remote mode | localhost-only socket test |
| Dependency compromise | lockfiles, inventory/SBOM, CVE and licence scan | CI release gate |
| Unsafe backup | atomic snapshot of DB + artifact manifest, restore verification | simulated crash + restore test |
| Prompt injection via imported text | untrusted strings are never agent instructions | agent-specific regression review |

## P0 operating modes

Local single-user use still needs path separation and OS directory permissions.
On-premise multi-user use is **not** equivalent to single-user localhost: requires
session-based authorization, credential storage, TLS, CSRF and tenancy review before
remote exposure. No 'demo mode' backdoor, default production password or disable-auth
switch is permitted. The public release must document lack of a formal security audit.

## Supply chain

No auto-install of third-party MCP/skills. Inspect publisher, revision, permissions,
scripts and potential exfiltration. CI workflow uses read-only token and no shared
secrets in untrusted PR builds. Dependency files and GitHub actions should be pinned to
reviewed revisions prior to release. `check_foundation.py` is a structural safeguard,
not a replacement for dedicated SAST/secrets/OSV audits.

## P0.8 local controls and residuals

Embedded isolated worker bootstrap: CPU cap, individual file size cap, Linux 2 GiB address-space cap, no core dumps. This does not isolate network, filesystem or subprocess trees; use dedicated OS account, immutable static/code and private data directory. macOS address-space enforcement remains unqualified. Backup and restore use a private new destination and manifest verification, no encryption or signature; trust the source and filesystem. Static startup checks reject symlinks and special files, not same-UID races. Unknown API/asset paths must return 404. See `AUDIT_P08.md`; no formal security certification.
