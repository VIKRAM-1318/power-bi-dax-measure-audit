# DAX Measure Audit — Findings

> Source model / export: [fill in — model name and export date]
> Audited by: power-bi-dax-measure-audit v1.0.0
> Date: [YYYY-MM-DD]

## Summary

- Measures audited: [N]
- Measures with findings: [N]
- Total findings: [N]
- High: [N] | Medium: [N] | Low: [N]

## Ranked findings

| Rank | Severity | Measure | Category | Rule | Pattern |
| --- | --- | --- | --- | --- | --- |
| 1 | [High/Medium/Low] | [Measure name] | [Slow pattern / Wrong totals / Missing filter] | [RULE_NAME] | [Pattern in one line] |

## Fixes

### 1. [Measure name] — [RULE_NAME] ([Severity])

- **Pattern:** [What the pattern is]
- **Evidence:** `[DAX text]`
- **Fix:** [Concrete fix]

## Clean measures

[List measures with no findings, or "None — every measure had a finding."]

## Notes & limits

- Static text audit only; DAX was not executed and no Power BI connection was used.
- Findings are candidates — confirm slow patterns with DAX Studio / Performance Analyzer before rewriting a production measure.
- [ASSUMPTION] [Any unverified input, e.g. row counts not confirmed against the live model.]
