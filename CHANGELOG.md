# Changelog

## v1.0.0 — 2026-11-29

Initial release.

- DAX measure audit for slow patterns, wrong totals, and missing filters, with a ranked findings table and a fix per finding.
- Script-first pipeline: `scripts/main_pipeline.py` (Markdown + JSON output, deterministic) and `scripts/validate_output.py` (schema, ranked order, count consistency).
- Five deterministic checks: `SLOW_ITERATOR`, `SLOW_SUMMARIZE`, `WRONG_TOTAL_IF`, `UNSAFE_DIVISION`, `MISSING_FILTER_CALCULATE`.
- Fictional sample data (8 measures) with a verified dry run: 8 audited, 6 findings (2 High, 4 Medium), validator 0 errors.
- References (`decision_matrix.md`, `failure_modes.md`), output template, listing sheet, LinkedIn draft, and GitHub showcase README.
