# Expected Output — Verified Dry Run

Generated from the real run of `scripts/main_pipeline.py` on the fictional `sample_data/sample_input.csv` (2026-11-29). Do not edit by hand — re-run the pipeline and replace this file.

```
$ python3 scripts/main_pipeline.py --input sample_data/sample_input.csv --output /tmp/dax-out.md
Measures audited: 8
Measures with findings: 6
Total findings: 6
High: 2 | Medium: 4 | Low: 0
```

---

# DAX Measure Audit — Findings

Fictional sample data — no real model or customer data. Static text audit only; DAX was not executed and no Power BI connection was used.

- Measures audited: 8
- Measures with findings: 6
- Total findings: 6
- High: 2 | Medium: 4 | Low: 0

| Rank | Severity | Measure | Category | Rule | Pattern |
| --- | --- | --- | --- | --- | --- |
| 1 | High | Customer Count | Slow pattern | SLOW_SUMMARIZE | SUMMARIZE materialises an in-memory table at query time |
| 2 | High | High Value Sales | Slow pattern | SLOW_ITERATOR | Row-by-row iterator SUMX over 2,400,000 rows |
| 3 | Medium | Avg Order Value | Wrong totals | UNSAFE_DIVISION | Division with / instead of DIVIDE() — divide-by-zero / blank handling |
| 4 | Medium | Sales Growth % | Wrong totals | UNSAFE_DIVISION | Division with / instead of DIVIDE() — divide-by-zero / blank handling |
| 5 | Medium | Sales by Region | Missing filter | MISSING_FILTER_CALCULATE | CALCULATE() with no filter argument — filter context is unchanged |
| 6 | Medium | Total Profit | Wrong totals | WRONG_TOTAL_IF | IF() without HASONEVALUE / ISINSCOPE — total row evaluates the branch |

## Fixes

### 1. Customer Count — SLOW_SUMMARIZE (High)

- **Pattern:** SUMMARIZE materialises an in-memory table at query time
- **Evidence:** `COUNTROWS(SUMMARIZE(Sales, Customer[CustomerID]))`
- **Fix:** Replace SUMMARIZE with COUNTROWS over a dimension, DISTINCTCOUNT, or a pre-modelled bridge/aggregation. Keep grouping in the model (or Power Query) instead of inside the measure.

### 2. High Value Sales — SLOW_ITERATOR (High)

- **Pattern:** Row-by-row iterator SUMX over 2,400,000 rows
- **Evidence:** `SUMX(Sales, Sales[Amount] * Sales[Quantity])`
- **Fix:** Replace SUMX with an aggregated measure where possible, e.g. SUMX over a pre-aggregated table or a SUM of a calculated column. If the iterator is unavoidable, filter the table first so the iterator scans fewer rows, then re-test with DAX Studio.

### 3. Avg Order Value — UNSAFE_DIVISION (Medium)

- **Pattern:** Division with / instead of DIVIDE() — divide-by-zero / blank handling
- **Evidence:** `SUM(Sales[Amount]) / COUNTROWS(Sales)`
- **Fix:** Use DIVIDE(<numerator>, <denominator>) (or DIVIDE(..., ..., 0)) so blank / zero denominators return blank (or a chosen alternate) instead of an error or infinity.

### 4. Sales Growth % — UNSAFE_DIVISION (Medium)

- **Pattern:** Division with / instead of DIVIDE() — divide-by-zero / blank handling
- **Evidence:** `(SUM(Sales[Amount]) - CALCULATE(SUM(Sales[Amount]), SAMEPERIODLASTYEAR('Date'[Date]))) / CALCULATE(SUM(Sales[Amount]), SAMEPERIODLASTYEAR('Date'[Date]))`
- **Fix:** Use DIVIDE(<numerator>, <denominator>) (or DIVIDE(..., ..., 0)) so blank / zero denominators return blank (or a chosen alternate) instead of an error or infinity.

### 5. Sales by Region — MISSING_FILTER_CALCULATE (Medium)

- **Pattern:** CALCULATE() with no filter argument — filter context is unchanged
- **Evidence:** `CALCULATE(SUM(Sales[Amount]))`
- **Fix:** Add the intended filter, e.g. CALCULATE(SUM(Sales[Amount]), 'Region'[Region] = "North"), or remove the redundant CALCULATE wrapper if no filter change is intended.

### 6. Total Profit — WRONG_TOTAL_IF (Medium)

- **Pattern:** IF() without HASONEVALUE / ISINSCOPE — total row evaluates the branch
- **Evidence:** `IF(SUM(Sales[Amount]) - SUM(Sales[Cost]) > 0, SUM(Sales[Amount]) - SUM(Sales[Cost]), 0)`
- **Fix:** Guard the total row, e.g. IF(HASONEVALUE('Date'[Date]), <row logic>, <total logic>) or use SUMX over the visible rows for the total. Verify the grand total in a matrix visual.

## Clean measures

Total Sales, Sales YTD
