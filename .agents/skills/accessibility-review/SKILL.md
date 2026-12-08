---
name: accessibility-review
description: Audit React scientific charts, forms and reports against WCAG 2.2 AA usage patterns
---

# Accessibility review

Use before releasing a consultant workflow and whenever charts/tables/forms change.

1. Trace the actual consultant workflow via keyboard only: site -> import -> sources
   -> scenarios -> run status -> comparison -> export.
2. Verify semantic labels, instructions, inline validation, visible focus, logical
   order, skip links, keyboard-operable dialogs, reduced motion and status announcements.
3. Check text/nontext contrast, resize/zoom and responsive layout. Prioritise
   desktop; ensure tablet and mobile offer meaningful inspect/compare workflows.
4. Chart accessibility: each time series has title, units, temporal range, legend,
   provenance, line-style differences, summary and equivalent sortable/downloadable
   data table. Never encode measured vs simulated solely by colour.
5. Screen reader smoke tests for error, loading, cancellation and infeasible states.
6. Automated axe/Playwright checks complement but do not replace manual testing.
7. Produce defect list with screenshot/screen reader output references only if the
   checks actually ran, plus pass/fail/NOT EXECUTED evidence.

Do not claim WCAG certification from a screenshot or one automated scan.
