# Power BI DAX Measure Audit

**Free skill** · by Vikram R · [Agensi creator profile](https://www.agensi.io/creators/agensi-io-creators-vikram-r) · [LinkedIn](https://www.linkedin.com/in/vikram1318) · [GitHub](https://github.com/VIKRAM-1318)

Audit DAX measures in a Power BI model for slow patterns, wrong totals, and missing filters — and get a ranked findings table where every finding has a concrete fix.

**Your Power BI grand total doesn't add up?** The rows sum correctly but the total is wrong — an `IF()` that works per row breaks at the total, a `SUMX` that was fine on 1,000 rows crawls on 2.4M, a division that's safe per category divides by zero in the total. That's the #1 symptom this audit catches.

## The 30-second check

Compare the grand total against a manual sum of the rows. If they disagree, your measure is wrong — not your data. This skill automates that instinct across every measure in your model.

## The problem

Power BI models grow one measure at a time, and three failure modes keep showing up:

1. **Slow patterns** — a `SUMX` over millions of rows, or a `SUMMARIZE` materialising a table inside a measure, makes a visual crawl.
2. **Wrong totals** — an `IF()` that works per row but evaluates the wrong branch on the grand total, or a `/` that blows up on a zero denominator.
3. **Missing filters** — a `CALCULATE()` with no filter argument that silently changes nothing, while the author assumed it filtered.

Each one is cheap to fix once found and expensive to debug in a meeting. This skill finds them before the meeting.

## How it works

Script-first, stdlib-only, no Power BI connection:

1. You supply a CSV of measures (`measure_name`, `dax`, plus `table`, `row_count`, `filter_context` where known).
2. `scripts/main_pipeline.py` runs deterministic regex-based static checks and emits a ranked findings report as Markdown and JSON (High first, then Medium, then Low).
3. `scripts/validate_output.py` checks the output: schema, ranked order, non-empty findings, internally consistent counts.
4. You get the table, a fix per finding, and the clean measures listed separately.

No measure text leaves your machine. No credentials. No DAX execution.

## File tree

```text
power-bi-dax-measure-audit/
├── SKILL.md                        # Skill definition (frontmatter + gated workflow)
├── README.md                       # This file
├── CHANGELOG.md
├── LICENSE                         # MIT
├── requirements.txt                # Stdlib only — no third-party deps
├── listing-sheet.md                # Marketplace listing copy
├── linkedin-post-draft.md          # LinkedIn draft for this skill
├── scripts/
│   ├── main_pipeline.py            # The audit (CLI, argparse)
│   └── validate_output.py          # Output validator (CLI, argparse)
├── references/
│   ├── decision_matrix.md          # Senior heuristics / trade-off rules
│   └── failure_modes.md            # Common traps & recovery
├── templates/
│   └── output_template.md          # Findings report scaffold
├── sample_data/
│   ├── sample_input.csv            # Fictional sample measures
│   └── expected_output.md          # Verified dry-run output
├── github-showcase/
│   └── README.md                   # Public showcase README
└── power-bi-dax-measure-audit.zip  # Clean package
```

## Quick start

```bash
python3 scripts/main_pipeline.py --input sample_data/sample_input.csv --output /tmp/dax-out.md
python3 scripts/validate_output.py --markdown /tmp/dax-out.md --json /tmp/dax-out.json
```

## Verified sample output

Real dry run on the fictional sample (8 measures), 2026-11-29:

```text
Measures audited: 8
Measures with findings: 6
Total findings: 6
High: 2 | Medium: 4 | Low: 0
1. [High] Customer Count — SLOW_SUMMARIZE (Slow pattern)
2. [High] High Value Sales — SLOW_ITERATOR (Slow pattern)
3. [Medium] Avg Order Value — UNSAFE_DIVISION (Wrong totals)
4. [Medium] Sales Growth % — UNSAFE_DIVISION (Wrong totals)
5. [Medium] Sales by Region — MISSING_FILTER_CALCULATE (Missing filter)
6. [Medium] Total Profit — WRONG_TOTAL_IF (Wrong totals)
```

Validator result: `Validation passed: 0 errors`. Clean measures: Total Sales, Sales YTD. Full report: `sample_data/expected_output.md`.

## Limits

- Static text checks only — they catch common shapes, not every slow query. Confirm slow patterns with DAX Studio / Performance Analyzer before rewriting a production measure.
- Row counts come from the input CSV; if the input row count is wrong, iterator severity is wrong.
- No live Power BI connection, no DAX execution, no refresh.
