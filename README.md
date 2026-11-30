# Power BI DAX Measure Audit

**Offline, deterministic static audit for Power BI DAX measures — catching slow iterators, broken grand totals, and missing `CALCULATE` filters.**

Power BI models often fail silently at the grand-total row or crawl on large fact tables because of a handful of recurring DAX patterns. This tool audits a CSV export of your model's measures locally — with zero Power BI service connection or credential requirements — and produces a severity-ranked findings table with concrete fixes.

## Key Features

- **5 deterministic static rules** — flags `SLOW_ITERATOR` (`SUMX`/`AVERAGEX`/etc. over >=500k rows), `SLOW_SUMMARIZE` (`SUMMARIZE`/`ADDCOLUMNS`/`GROUPBY`), `WRONG_TOTAL_IF` (`IF()` without `HASONEVALUE`/`ISINSCOPE`/`SELECTEDVALUE`), `MISSING_FILTER_CALCULATE` (`CALCULATE()` with no filter argument), and `UNSAFE_DIVISION` (`/` instead of `DIVIDE()`).
- **Comment & string-literal stripping** — ignores `//`, `/* ... */`, and quoted string literals during pattern matching to prevent false positives.
- **Severity-ranked Markdown & JSON reports** — sorts findings by `High`, `Medium`, `Low`, then measure name and rule, and lists clean measures separately.
- **Output validator** — `scripts/validate_output.py` verifies JSON schema, severity ordering, internal count consistency, and Markdown table alignment.
- **Automated unit tests** — `pytest` suite (`tests/test_dax_audit.py`) covering sample audit, comment/string immunity, invalid CSV handling, and validator checks.

## Architecture

```mermaid
flowchart LR
    A["Measures CSV (measure_name, dax, row_count)"] --> B["scripts/main_pipeline.py"]
    B --> C["Strip Comments & Strings"]
    C --> D["Run 5 Static DAX Rules"]
    D --> E["Rank Findings (High -> Medium -> Low)"]
    E --> F["Export Markdown & JSON Reports"]
    F --> G["scripts/validate_output.py"]
    G -->|0 Errors| H["Verified Audit Pack"]
```

## CLI & Report Preview

```text
+-----------------------------------------------------------------------------+
| Power BI DAX Measure Audit — Summary (8 measures audited)                   |
+-----------------------------------------------------------------------------+
| Findings: 6 total across 6 measures  |  High: 2  |  Medium: 4  |  Low: 0    |
+----+----------+--------------------+------------------+---------------------+
| #  | Severity | Measure            | Category         | Rule                |
+----+----------+--------------------+------------------+---------------------+
| 1  | High     | Customer Count     | Slow pattern     | SLOW_SUMMARIZE      |
| 2  | High     | High Value Sales   | Slow pattern     | SLOW_ITERATOR       |
| 3  | Medium   | Avg Order Value    | Wrong totals     | UNSAFE_DIVISION     |
| 4  | Medium   | Sales Growth %     | Wrong totals     | UNSAFE_DIVISION     |
| 5  | Medium   | Sales by Region    | Missing filter   | MISSING_FILTER_CALC |
| 6  | Medium   | Total Profit       | Wrong totals     | WRONG_TOTAL_IF      |
+----+----------+--------------------+------------------+---------------------+
| Clean measures: Total Sales, Sales YTD                                      |
| Validator     : Validation passed: 0 errors                                 |
+-----------------------------------------------------------------------------+
```

## Repository Structure

```text
power-bi-dax-measure-audit/
├── SKILL.md                    # Audit workflow & decision rules
├── README.md                   # Documentation, architecture, and usage
├── CHANGELOG.md                # Release history
├── LICENSE                     # MIT License
├── requirements.txt            # Stdlib-only note (Python 3.8+)
├── .gitignore                  # Python, test cache, and env ignores
├── scripts/
│   ├── main_pipeline.py        # Static DAX measure auditor (CLI)
│   └── validate_output.py      # Report schema & ranking validator (CLI)
├── tests/
│   └── test_dax_audit.py       # Pytest unit tests
├── references/
│   ├── decision_matrix.md      # Trade-off & remediation heuristics
│   └── failure_modes.md        # Common DAX pitfalls & recovery
├── templates/
│   └── output_template.md      # Findings report template
└── sample_data/
    ├── sample_input.csv        # Fictional 8-measure sample CSV
    └── expected_output.md      # Reference dry-run output
```

## Setup

Python 3.8+ is required. The audit pipeline and validator use only the Python standard library.

```bash
git clone https://github.com/VIKRAM-1318/power-bi-dax-measure-audit.git
cd power-bi-dax-measure-audit
```

To run the unit tests, install `pytest`:

```bash
python -m pip install pytest
```

## Usage

```bash
# 1. Audit the bundled sample measures CSV
python scripts/main_pipeline.py --input sample_data/sample_input.csv --output out/dax-out.md --json out/dax-out.json

# 2. Validate the generated Markdown and JSON reports
python scripts/validate_output.py --markdown out/dax-out.md --json out/dax-out.json
```

## Testing

```bash
python -m py_compile scripts/main_pipeline.py scripts/validate_output.py tests/test_dax_audit.py
python -m pytest -v
```

## Limits

- Static text checks only — confirm query performance bottlenecks with DAX Studio or Power BI Performance Analyzer before rewriting production measures.
- `SLOW_ITERATOR` severity depends on accurate `row_count` values in the input CSV.
- No live Power BI connection or DAX execution is performed.

## License

MIT — see [LICENSE](LICENSE).
