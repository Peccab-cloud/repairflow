from repairflow.models import Diagnosis, FailureCategory
from repairflow.investigator import investigate


def test_investigates_dependency_error():
    diagnosis = Diagnosis(
        category=FailureCategory.DEPENDENCY_IMPORT,
        summary="Dependency error detected",
        evidence=["ModuleNotFoundError"],
        confidence=1.0,
    )

    result = investigate(diagnosis)

    assert result.confidence == 0.6
    assert result.evidence == ["ModuleNotFoundError"]


def test_unknown_failure_has_zero_confidence():
    diagnosis = Diagnosis(
        category=FailureCategory.UNKNOWN,
        summary="Unknown failure",
    )

    result = investigate(diagnosis)

    assert result.confidence == 0.0
    assert "unknown" in result.hypothesis.lower()


def test_identifies_arithmetic_mismatch(tmp_path):
    from repairflow.models import Diagnosis, FailureCategory
    from repairflow.investigator import investigate

    repo = tmp_path

    (repo / "calculator.py").write_text(
        "def subtract(a, b):\n    return a + b\n"
    )

    tests_dir = repo / "tests"
    tests_dir.mkdir()

    (tests_dir / "test_calculator.py").write_text(
        "from calculator import subtract\n"
        "def test_subtract():\n"
        "    assert subtract(10, 4) == 6\n"
    )

    diagnosis = Diagnosis(
        category=FailureCategory.TEST_FAILURE,
        summary="Test failure detected",
        evidence=["FAILED tests/test_calculator.py::test_subtract"],
        confidence=1.0,
    )

    result = investigate(diagnosis, repo)

    assert "14" in result.hypothesis
    assert "6" in result.hypothesis
