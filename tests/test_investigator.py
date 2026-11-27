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
