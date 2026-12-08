# SPEC-012 — P0.8.2 dependency preparation and qualification integrity

Status: implemented locally where possible; actual remote resolution and CI execution blocked. Scope: engineering gates only, no scientific model or API changes.

## Requirements
- Q12-01: no successful Python test gate if zero tests, skipped tests or expected failures. Retain ordinary failure diagnostics.
- Q12-02: gate graph must be ordered, unique, contain safe log names and nonempty commands with positive timeouts; reject invalid graph before writing any evidence.
- Q12-03: convert a pip v1 resolution report into an exclusive-create candidate requirements file: normalized unique names, exact direct pins, all resolved wheel hashes, official PyPI wheel URLs, no direct URLs, no unrequested direct package, no injected requirements syntax. Reject malformed or incomplete reports. This is a proposal, not proof of authenticity, dependency completeness or compatibility.
- Q12-04: independently resolve Rust/npm/Python candidate locks in a manual read-only workflow; preserve target and source commit, partial artifacts and formatting proposal. No automatic commit or approval.
- Q12-05: declare the YAML parser version explicitly; include all project direct requirement files in Python runtime version check and dependency audit; add installed-environment consistency check. Use a dedicated virtual environment in CI.

## Verification
Q12-01/02: test_qualification.py; Q12-03: test_dependency_proposal.py (synthetic reports); Q12-04/05: static workflow parse and local gate execution; CI remains unexecuted. Candidate file must be reviewed before use with `pip install --require-hashes --only-binary=:all: -r <approved-target-lock>` in a fresh virtual environment. Hashes from a resolution report do not authenticate the report. Platform-specific lock, vulnerability and license review still required. Docker runtime lock and installed artifact provenance remain open; current automated gate is not a release certificate.
