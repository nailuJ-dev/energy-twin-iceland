# Contributing to EnergyTwin Iceland

This project is Apache-2.0 and welcomes reproducible, reviewable contributions. The
engineering factory is at Stage 2; application code is not yet available.

1. Open an issue describing the consultant workflow, numerical assumption, or bug.
2. For physical/scientific changes, first propose an explicit equation and a tiny
   independently calculable example. Use skill `energy-balance-optimization-validation`.
3. Make a focused branch; read `AGENTS.md` and the relevant numbered spec.
4. Write tests before implementation where execution is possible. Do not fabricate
   test results or change an oracle to fit code.
5. Run `make foundation`; once Stage 3 is built, run the required full gate `make check`.
6. Attach evidence: tests, versions, synthetic dataset seed, source/data licence and
   residual/constraint results if the change is numerical.
7. Never commit customer data, personal information, passwords or real plant exports.

Please keep dependencies minimal, maintain offline operation, use English for technical
docs/code and distinguish synthetic from measured data. The maintainer will review
project-specific governance when the actual GitHub repository is accessible.

Use regular GitHub issues/PRs for non-security issues. For suspected vulnerabilities,
follow `SECURITY.md` instead of posting exploit details publicly.
