#!/usr/bin/env python3
"""Power BI DAX Measure Audit — script-first pipeline (stdlib only).

Reads a CSV of DAX measures and emits a ranked findings report as
Markdown (--output) and JSON (--json, default: <output stem>.json).

Rules are deterministic, regex-based static checks. This tool does not
connect to Power BI, does not execute DAX, and does not send data anywhere.
It audits the *text* of measures supplied by the user.

Usage:
    python3 scripts/main_pipeline.py --input sample_data/sample_input.csv \
        --output /tmp/dax-out.md
    python3 scripts/main_pipeline.py --input sample_data/sample_input.csv \
        --output /tmp/dax-out.md --json /tmp/dax-out.json
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

SEVERITY_RANK = {"High": 0, "Medium": 1, "Low": 2}
ITERATOR_RE = re.compile(r"\b(SUMX|AVERAGEX|MAXX|MINX|COUNTX|PRODUCTX)\s*\(", re.I)
SUMMARIZE_RE = re.compile(r"\b(SUMMARIZE|ADDCOLUMNS|GROUPBY)\s*\(", re.I)
IF_RE = re.compile(r"\bIF\s*\(", re.I)
HASONEVALUE_RE = re.compile(r"\b(HASONEVALUE|ISINSCOPE|SELECTEDVALUE)\s*\(", re.I)
CALCULATE_RE = re.compile(r"\bCALCULATE\s*\(", re.I)
DIVIDE_RE = re.compile(r"\bDIVIDE\s*\(", re.I)
DAX_COMMENT_OR_STRING_RE = re.compile(r"//[^\n]*|/\*.*?\*/|\"(?:[^\"]|\"\")*\"", re.S)


def _strip_comments_and_strings(dax: str) -> str:
    """Remove DAX comments and string literals so static checks ignore text/comments."""
    return DAX_COMMENT_OR_STRING_RE.sub(" ", dax)


def _top_level_comma_count(call_text: str) -> int:
    """Count commas at depth 1 inside the outermost parentheses of a call."""
    depth = 0
    count = 0
    started = False
    for ch in call_text:
        if ch == "(":
            depth += 1
            started = True
        elif ch == ")":
            depth -= 1
            if depth == 0 and started:
                break
        elif ch == "," and depth == 1:
            count += 1
    return count


def _calculate_calls(dax: str) -> list[str]:
    """Extract each CALCULATE(...) call text (balanced parentheses)."""
    calls = []
    for m in CALCULATE_RE.finditer(dax):
        start = m.end() - 1  # position of "("
        depth = 0
        for i in range(start, len(dax)):
            if dax[i] == "(":
                depth += 1
            elif dax[i] == ")":
                depth -= 1
                if depth == 0:
                    calls.append(dax[m.start(): i + 1])
                    break
    return calls


def audit_measure(row: dict) -> list[dict]:
    """Return findings for one measure row. Empty list means no finding."""
    name = (row.get("measure_name") or "").strip()
    dax = (row.get("dax") or "").strip()
    clean_dax = _strip_comments_and_strings(dax)
    try:
        row_count = int((row.get("row_count") or "0").strip())
    except ValueError:
        row_count = 0
    findings: list[dict] = []

    if ITERATOR_RE.search(clean_dax) and row_count >= 500_000:
        fn = ITERATOR_RE.search(clean_dax).group(1).upper()
        findings.append({
            "measure": name,
            "severity": "High",
            "category": "Slow pattern",
            "rule": "SLOW_ITERATOR",
            "pattern": f"Row-by-row iterator {fn} over {row_count:,} rows",
            "evidence": dax,
            "fix": (
                f"Replace {fn} with an aggregated measure where possible, "
                "e.g. SUMX over a pre-aggregated table or a SUM of a calculated "
                "column. If the iterator is unavoidable, filter the table first "
                "so the iterator scans fewer rows, then re-test with DAX Studio."
            ),
        })

    if SUMMARIZE_RE.search(clean_dax):
        fn = SUMMARIZE_RE.search(clean_dax).group(1).upper()
        findings.append({
            "measure": name,
            "severity": "High",
            "category": "Slow pattern",
            "rule": "SLOW_SUMMARIZE",
            "pattern": f"{fn} materialises an in-memory table at query time",
            "evidence": dax,
            "fix": (
                f"Replace {fn} with COUNTROWS over a dimension, DISTINCTCOUNT, "
                "or a pre-modelled bridge/aggregation. Keep grouping in the "
                "model (or Power Query) instead of inside the measure."
            ),
        })

    if IF_RE.search(clean_dax) and not HASONEVALUE_RE.search(clean_dax):
        findings.append({
            "measure": name,
            "severity": "Medium",
            "category": "Wrong totals",
            "rule": "WRONG_TOTAL_IF",
            "pattern": "IF() without HASONEVALUE / ISINSCOPE — total row evaluates the branch",
            "evidence": dax,
            "fix": (
                "Guard the total row, e.g. IF(HASONEVALUE('Date'[Date]), "
                "<row logic>, <total logic>) or use SUMX over the visible "
                "rows for the total. Verify the grand total in a matrix visual."
            ),
        })

    for call in _calculate_calls(clean_dax):
        if _top_level_comma_count(call) == 0:
            findings.append({
                "measure": name,
                "severity": "Medium",
                "category": "Missing filter",
                "rule": "MISSING_FILTER_CALCULATE",
                "pattern": "CALCULATE() with no filter argument — filter context is unchanged",
                "evidence": call,
                "fix": (
                    "Add the intended filter, e.g. "
                    "CALCULATE(SUM(Sales[Amount]), 'Region'[Region] = \"North\"), "
                    "or remove the redundant CALCULATE wrapper if no filter "
                    "change is intended."
                ),
            })
            break

    if "/" in clean_dax and not DIVIDE_RE.search(clean_dax):
        findings.append({
            "measure": name,
            "severity": "Medium",
            "category": "Wrong totals",
            "rule": "UNSAFE_DIVISION",
            "pattern": "Division with / instead of DIVIDE() — divide-by-zero / blank handling",
            "evidence": dax,
            "fix": (
                "Use DIVIDE(<numerator>, <denominator>) (or DIVIDE(..., ..., 0)) "
                "so blank / zero denominators return blank (or a chosen "
                "alternate) instead of an error or infinity."
            ),
        })

    return findings


def load_measures(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        # Skip leading "#" comment lines in the sample file.
        lines = [ln for ln in f if not ln.lstrip().startswith("#")]
    reader = csv.DictReader(lines)
    if reader.fieldnames is None or "measure_name" not in reader.fieldnames \
            or "dax" not in reader.fieldnames:
        raise ValueError("Input CSV must have measure_name and dax columns")
    rows = [dict(r) for r in reader]
    if not rows:
        raise ValueError("Input CSV contains no measure rows")
    return rows


def render_markdown(measures: list[dict], findings: list[dict]) -> str:
    by_sev = {s: sum(1 for x in findings if x["severity"] == s)
              for s in ("High", "Medium", "Low")}
    affected = sorted({x["measure"] for x in findings})
    lines = [
        "# DAX Measure Audit — Findings",
        "",
        "Fictional sample data — no real model or customer data. "
        "Static text audit only; DAX was not executed and no Power BI "
        "connection was used.",
        "",
        f"- Measures audited: {len(measures)}",
        f"- Measures with findings: {len(affected)}",
        f"- Total findings: {len(findings)}",
        f"- High: {by_sev['High']} | Medium: {by_sev['Medium']} | Low: {by_sev['Low']}",
        "",
        "| Rank | Severity | Measure | Category | Rule | Pattern |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for i, f in enumerate(findings, 1):
        lines.append(
            f"| {i} | {f['severity']} | {f['measure']} | {f['category']} | "
            f"{f['rule']} | {f['pattern']} |"
        )
    lines += ["", "## Fixes", ""]
    for i, f in enumerate(findings, 1):
        lines.append(f"### {i}. {f['measure']} — {f['rule']} ({f['severity']})")
        lines.append("")
        lines.append(f"- **Pattern:** {f['pattern']}")
        lines.append(f"- **Evidence:** `{f['evidence']}`")
        lines.append(f"- **Fix:** {f['fix']}")
        lines.append("")
    lines.append("## Clean measures")
    lines.append("")
    clean = [m["measure_name"] for m in measures
             if m["measure_name"] not in affected]
    lines.append(", ".join(clean) if clean else "None — every measure had a finding.")
    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit DAX measures for slow patterns, wrong totals, and missing filters.")
    parser.add_argument("--input", required=True, help="Input CSV with measure_name and dax columns")
    parser.add_argument("--output", required=True, help="Output Markdown report path")
    parser.add_argument("--json", default=None, help="Output JSON path (default: <output stem>.json)")
    args = parser.parse_args(argv)

    in_path = Path(args.input)
    out_path = Path(args.output)
    json_path = Path(args.json) if args.json else out_path.with_suffix(".json")
    if not in_path.exists():
        print(f"error: input not found: {in_path}", file=sys.stderr)
        return 2

    try:
        measures = load_measures(in_path)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    findings: list[dict] = []
    for row in measures:
        findings.extend(audit_measure(row))
    findings.sort(key=lambda f: (SEVERITY_RANK[f["severity"]], f["measure"], f["rule"]))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(render_markdown(measures, findings), encoding="utf-8")
    payload = {
        "measures_audited": len(measures),
        "measures_with_findings": len({f["measure"] for f in findings}),
        "total_findings": len(findings),
        "by_severity": {s: sum(1 for f in findings if f["severity"] == s)
                        for s in ("High", "Medium", "Low")},
        "findings": findings,
    }
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    print(f"Measures audited: {len(measures)}")
    print(f"Measures with findings: {payload['measures_with_findings']}")
    print(f"Total findings: {len(findings)}")
    print(f"High: {payload['by_severity']['High']} | Medium: {payload['by_severity']['Medium']} | Low: {payload['by_severity']['Low']}")
    for i, f in enumerate(findings, 1):
        print(f"{i}. [{f['severity']}] {f['measure']} — {f['rule']} ({f['category']})")
    print(f"Markdown: {out_path}")
    print(f"JSON: {json_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
