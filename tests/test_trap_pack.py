from pathlib import Path

from repairflow.analyzer import analyze_log
from repairflow.models import FailureCategory


ROOT = Path(__file__).resolve().parents[1]
LOGS = ROOT / "trap_pack" / "logs"


def read_log(name: str) -> str:
    return (LOGS / name).read_text(encoding="utf-8")


def test_t01_detects_test_failure():
    result = analyze_log(read_log("T01_test_failure.log"))
    assert result.category == FailureCategory.TEST_FAILURE


def test_t02_detects_missing_dependency():
    result = analyze_log(read_log("T02_missing_dependency.log"))
    assert result.category == FailureCategory.DEPENDENCY_IMPORT


def test_t03_detects_build_error():
    result = analyze_log(read_log("T03_build_error.log"))
    assert result.category == FailureCategory.LINT_BUILD


def test_t04_classifies_unrecognised_log_as_unknown():
    result = analyze_log(read_log("T04_unknown.log"))
    assert result.category == FailureCategory.UNKNOWN
    assert result.confidence == 0


def test_t05_equal_evidence_is_marked_ambiguous():
    result = analyze_log(read_log("T05_ambiguous.log"))
    assert "equal evidence" in result.summary.lower()
    assert result.confidence == 0


def test_t06_duplicate_lines_do_not_inflate_evidence():
    result = analyze_log(read_log("T06_duplicate_evidence.log"))
    assert result.category == FailureCategory.TEST_FAILURE
    assert len(result.evidence) == 1


def test_t07_exposes_keyword_false_positive():
    result = analyze_log(read_log("T07_misleading_text.log"))
    # Known limitation: the analyzer matches keywords without
    # understanding whether the text describes a real failure.
    assert result.category == FailureCategory.DEPENDENCY_IMPORT


def test_t08_category_with_more_evidence_wins():
    result = analyze_log(read_log("T08_competing_evidence.log"))
    assert result.category == FailureCategory.TEST_FAILURE
    assert result.confidence > 0
