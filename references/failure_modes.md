# Failure Modes — Common Traps & Recovery

## 1. The grand total looks right in one visual and wrong in another
- **Trap:** A measure with a bare `IF()` passes in a table visual but fails in a matrix grand total, because the total row has a different filter context.
- **Recovery:** Guard with `HASONEVALUE` / `ISINSCOPE`, or compute the total with `SUMX(VALUES(...), <measure>)`. Verify the grand total in a matrix, not just a table.

## 2. "It was fast in Desktop, slow in the Service"
- **Trap:** Desktop tests against a small sample; the Service hits the full model. An iterator over 2.4M rows that felt fine locally is the usual culprit.
- **Recovery:** Audit with real row counts in the input CSV, confirm with Performance Analyzer, and replace iterators over fact tables with aggregations.

## 3. A measure ignores a slicer
- **Trap:** `CALCULATE` with `ALL`, or a measure that was copied from a filtered version and lost its filter argument, silently ignores slicers.
- **Recovery:** Check for `MISSING_FILTER_CALCULATE` findings and for `ALL`/`REMOVEFILTERS` without a comment. Re-add the intended filter and re-test with the slicer applied.

## 4. Division by zero only on some rows
- **Trap:** `/` works until a denominator is blank or zero for one category — then the visual shows an error or infinity for that row only, which is easy to miss in review.
- **Recovery:** Replace `/` with `DIVIDE()`. Check every row of the visual, not just the total.

## 5. The audit flags a measure that is actually fine
- **Trap:** A `SUMX` over a small filtered table, or an `IF()` guarded by a different mechanism (e.g. `SELECTEDVALUE`), can be flagged by a regex that cannot see the full context.
- **Recovery:** Treat every finding as a candidate. Read the DAX, check the decision matrix, and if the pattern is genuinely safe, note it as a reviewed false positive — do not silently delete the finding from the report.

## 6. Row counts in the export are stale
- **Trap:** The CSV's `row_count` came from an old model version, so iterator severity is wrong.
- **Recovery:** Refresh the export before auditing. If the count cannot be verified, tag iterator findings `[ASSUMPTION]`.

## 7. Auditing the wrong export
- **Trap:** Auditing a `.pbix` measure list from a different workspace, or an export that predates the latest fixes — the report then "finds" issues that are already fixed.
- **Recovery:** Confirm the export's source model and date before running Stage 1. Record the source in the report header.
