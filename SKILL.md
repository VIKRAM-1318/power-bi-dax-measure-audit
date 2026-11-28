---
name: power-bi-dax-measure-audit
description: Audit DAX measures in a Power BI model for slow patterns, wrong totals, and missing filters, and output a ranked findings table with a concrete fix for each finding.
when_to_use:
  triggers:
    - User supplies DAX measures (a CSV export, a pasted measure list, or a .dax / measure file) and asks for an audit, review, or cleanup
    - User reports slow Power BI visuals, wrong grand totals, or measures that ignore slicers/filters
    - User wants a prioritised list of DAX fixes before a release or a model review
  do_not_trigger:
    - User asks to build new measures, relationships, or a whole Power BI model from scratch (use a model-building skill instead)
    - User asks to connect to a live Power BI service, run DAX queries, or refresh a dataset (this skill is a static text audit only)
    - User asks for general DAX tutoring with no measures supplied
allowed-tools:
  - read files (the supplied measure export / CSV)
  - write files (the findings report, in the working directory only)
  - run Python 3 scripts in this skill folder (scripts/main_pipeline.py, scripts/validate_output.py)
version: 1.0.0
---

# Power BI DAX Measure Audit

Audit DAX measures for slow patterns, wrong totals, and missing filters — and hand back a ranked findings table where every finding has a fix.

## Rules

- **Script-first.** Do not audit by hand-waving. Run `scripts/main_pipeline.py`, then `scripts/validate_output.py`. The scripts are the audit; your job is to run them, read the ranked output, and present it.
- **[ASSUMPTION] discipline.** Tag anything you could not verify as `[ASSUMPTION]`. Never invent metrics, URLs, file paths, row counts, or customer results. If the input CSV is missing a column or a measure has no DAX text, say so and stop that measure at the gate — do not guess its DAX.
- **Static audit only.** This skill reads DAX *text*. It does not connect to Power BI, does not execute DAX, and does not need any credentials.
- **Security.** No hardcoded secrets. No external exfiltration — no measure text leaves the machine. No `eval`/`exec` on untrusted input; DAX text is treated as data, matched with regexes only. Never run shell commands constructed from measure text.

## Workflow

### Stage 1 — Collect the input
1. Ask for (or locate) the measure export: a CSV with `measure_name` and `dax` columns, plus `table`, `row_count`, and `filter_context` where known.
2. If no export exists, use `sample_data/sample_input.csv` as the demo input and say so explicitly.
3. **Gate — Pass:** file exists, has `measure_name` and `dax` columns, and at least one non-empty DAX measure. **Fail:** report exactly what is missing and stop; do not invent measures.

### Stage 2 — Run the audit pipeline
1. Run:
   ```bash
   python3 scripts/main_pipeline.py --input <input.csv> --output <report.md> --json <report.json>
   ```
2. Record the stdout counts: measures audited, measures with findings, total findings, and the High / Medium / Low split.
3. **Gate — Pass:** exit code 0 and the Markdown + JSON outputs exist. **Fail:** report the error verbatim and stop; do not hand-write a findings table.

### Stage 3 — Validate the output
1. Run:
   ```bash
   python3 scripts/validate_output.py --markdown <report.md> --json <report.json>
   ```
2. **Gate — Pass:** `Validation passed: 0 errors`. **Fail:** report the validator's failures, fix the input or the script invocation, and re-run Stages 2–3. Never present unvalidated output as final.

### Stage 4 — Present the ranked findings
1. Present the ranked table (High first, then Medium, then Low) with, per finding: measure, category, rule, pattern, and fix.
2. Name the clean measures separately — a measure with no finding is a result, not an omission.
3. For each High finding, add one sentence of context from `references/decision_matrix.md` (why this pattern is expensive, and what the cheaper shape is).
4. **Gate — Pass:** every finding in the JSON appears in the presented table, and no finding has been added, reworded into a different severity, or dropped. **Fail:** re-check against the JSON and correct before delivering.

### Stage 5 — Hand over the report
1. Deliver the Markdown report (and JSON if requested) using `templates/output_template.md` as the scaffold for any extra commentary.
2. State the limits plainly: static text checks only; a finding is a *candidate* — confirm slow patterns with DAX Studio / Performance Analyzer before rewriting a production measure.
3. If a trap in `references/failure_modes.md` matches the user's situation, flag it with its recovery step.

## What the checks catch

| Rule | Category | Severity |
| --- | --- | --- |
| `SLOW_ITERATOR` — SUMX/AVERAGEX/etc. over ≥ 500,000 rows | Slow pattern | High |
| `SLOW_SUMMARIZE` — SUMMARIZE / ADDCOLUMNS / GROUPBY in a measure | Slow pattern | High |
| `WRONG_TOTAL_IF` — IF() without HASONEVALUE / ISINSCOPE | Wrong totals | Medium |
| `UNSAFE_DIVISION` — `/` instead of DIVIDE() | Wrong totals | Medium |
| `MISSING_FILTER_CALCULATE` — CALCULATE() with no filter argument | Missing filter | Medium |

## Limits

- Regex-based static checks: they catch common shapes, not every slow query. They cannot see query plans, storage-engine vs formula-engine time, or relationships.
- Row counts come from the input CSV; if the input row count is wrong, the iterator severity is wrong — tag it `[ASSUMPTION]` when the source is unverified.
- No live Power BI connection, no DAX execution, no refresh.
