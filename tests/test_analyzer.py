from repairflow.analyzer import analyze_log
from repairflow.models import FailureCategory


def test_detects_test_failure():
    log = "FAILED tests/test_math.py::test_add - AssertionError"
    result = analyze_log(log)
    assert result.category == FailureCategory.TEST_FAILURE


def test_detects_dependency_error():
    log = "ModuleNotFoundError: No module named requests"
    result = analyze_log(log)
    assert result.category == FailureCategory.DEPENDENCY_IMPORT


def test_detects_build_error():
    log = "SyntaxError: invalid syntax"
    result = analyze_log(log)
    assert result.category == FailureCategory.LINT_BUILD


def test_unknown_failure():
    log = "Everything completed normally."
    result = analyze_log(log)
    assert result.category == FailureCategory.UNKNOWN
def test_confidence_is_between_zero_and_one():
    log = "FAILED tests/test_math.py::test_add - AssertionError"
    result = analyze_log(log)
    assert 0.0 <= result.confidence <= 1.0


def test_unknown_log_has_no_confidence():
    result = analyze_log("Build completed normally.")
    assert result.confidence == 0.0

def test_ambiguous_failure_has_zero_confidence():
    log = "AssertionError\nModuleNotFoundError: No module named requests"
    result = analyze_log(log)
    assert result.confidence == 0.0
    assert "equal evidence" in result.summary
