# Decision Matrix — DAX Measure Audit Heuristics

Opinionated senior heuristics for judging DAX patterns. Use these to add context to a finding, not to override the pipeline's severity.

## Slow patterns

| Pattern | Prefer | Avoid | Why |
| --- | --- | --- | --- |
| Row-by-row math over a fact table | `SUM` of a calculated column, or an aggregated measure | `SUMX` over the raw fact table at 500k+ rows | Iterators force formula-engine row-by-row evaluation; aggregation pushes work to the storage engine |
| Counting distinct customers/orders | `DISTINCTCOUNT` on a dimension key, or a pre-modelled count | `COUNTROWS(SUMMARIZE(...))` inside a measure | `SUMMARIZE` materialises an in-memory table on every query |
| Filtering before iterating | `SUMX(FILTER(...), ...)` on a small filtered set | `SUMX` over the full table with the filter inside the expression | Filter first, iterate less; the scan is the cost |
| Time intelligence | `TOTALYTD` / `SAMEPERIODLASTYEAR` against a proper date table | Hand-rolled date arithmetic with `FILTER(ALL('Date'))` | Built-ins are optimised and handle non-contiguous dates; hand-rolled versions usually scan more |

## Wrong totals

| Pattern | Prefer | Avoid | Why |
| --- | --- | --- | --- |
| Branching logic | `IF(HASONEVALUE(...), <row>, <total>)` | Bare `IF(<measure> > 0, ...)` | The total row has no single value, so the branch evaluates against the total — which is rarely what the author meant |
| Division | `DIVIDE(numerator, denominator)` | `numerator / denominator` | `DIVIDE` returns blank (or a chosen alternate) on zero/blank denominators instead of an error or infinity |
| Totals that must add up | `SUMX(VALUES(...), <measure>)` for the total | Assuming a measure's total equals the sum of its rows | Measures evaluate in the total's filter context, not as a sum of visible rows |

## Missing filters

| Pattern | Prefer | Avoid | Why |
| --- | --- | --- | --- |
| `CALCULATE` with intent | `CALCULATE(<expr>, <explicit filter>)` | `CALCULATE(<expr>)` with no filter | A filter-less `CALCULATE` changes nothing except context transition — if that was not the intent, it is dead code that misleads the next reader |
| Slicer-proof measures | `CALCULATE(<expr>, ALL(...))` or `REMOVEFILTERS(...)` with a comment saying why | `ALL` used without a comment | `ALL` removes filters on purpose, but a future reader cannot tell intent from accident |

## Trade-off rules

1. **Correctness before speed.** Fix wrong totals first in a review meeting; a fast wrong number ships bad decisions. The pipeline ranks by severity, not by this rule — apply this rule when you prioritise fixes with the user.
2. **Measure in DAX Studio before rewriting.** A flagged iterator is a candidate, not a verdict. Confirm with Performance Analyzer / DAX Studio, then rewrite.
3. **Model the fix, don't patch the measure.** If the same `SUMMARIZE` or iterator appears in three measures, the fix belongs in the model (aggregation, calculated column, or Power Query), not in three measures.
4. **Never trust a row count you did not verify.** Iterator severity depends on the input CSV's `row_count`. If that number is unverified, tag the finding `[ASSUMPTION]`.
