"""Unit tests for the Power BI DAX measure audit pipeline and validator."""

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import main_pipeline
import validate_output


def test_sample_input_audit_and_validation(tmp_path: Path) -> None:
    md_out = tmp_path / "dax-out.md"
    json_out = tmp_path / "dax-out.json"
    exit_code = main_pipeline.main(
        [
            "--input",
            str(REPO_ROOT / "sample_data" / "sample_input.csv"),
            "--output",
            str(md_out),
            "--json",
            str(json_out),
        ]
    )
    assert exit_code == 0
    payload = json.loads(json_out.read_text(encoding="utf-8"))
    assert payload["measures_audited"] == 8
    assert payload["measures_with_findings"] == 6
    assert payload["total_findings"] == 6
    assert payload["by_severity"] == {"High": 2, "Medium": 4, "Low": 0}
    assert validate_output.main(["--markdown", str(md_out), "--json", str(json_out)]) == 0


def test_comments_and_string_literals_do_not_trigger_false_positives() -> None:
    findings = main_pipeline.audit_measure(
        {
            "measure_name": "Safe Label",
            "dax": '/* SUMX(Sales, Sales[Amt]) */ "N/A / TBD" // IF(a, b)',
            "row_count": "3000000",
        }
    )
    assert findings == []


def test_empty_or_invalid_csv_returns_exit_2(tmp_path: Path) -> None:
    bad_csv = tmp_path / "bad.csv"
    bad_csv.write_text("col_a,col_b\n1,2\n", encoding="utf-8")
    assert main_pipeline.main(["--input", str(bad_csv), "--output", str(tmp_path / "o.md")]) == 2

    empty_csv = tmp_path / "empty.csv"
    empty_csv.write_text("measure_name,dax\n", encoding="utf-8")
    assert main_pipeline.main(["--input", str(empty_csv), "--output", str(tmp_path / "o.md")]) == 2


def test_validator_rejects_non_dict_json(tmp_path: Path) -> None:
    md_path = tmp_path / "out.md"
    json_path = tmp_path / "out.json"
    md_path.write_text("| Rank | Severity | Measure |\n", encoding="utf-8")
    json_path.write_text("[]", encoding="utf-8")
    assert validate_output.main(["--markdown", str(md_path), "--json", str(json_path)]) == 1
