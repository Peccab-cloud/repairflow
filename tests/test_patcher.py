from pathlib import Path

from repairflow.models import Diagnosis, FailureCategory
from repairflow.patcher import generate_patch


def create_test_repo(tmp_path: Path):
    repo = tmp_path / "repo"
    tests = repo / "tests"
    tests.mkdir(parents=True)

    source = repo / "calculator.py"
    source.write_text(
        "def subtract(a, b):\n"
        "    return a + b\n",
        encoding="utf-8",
    )

    test_file = tests / "test_calculator.py"
    test_file.write_text(
        "from calculator import subtract\n\n"
        "def test_subtract():\n"
        "    assert subtract(10, 4) == 6\n",
        encoding="utf-8",
    )

    return source, test_file


def test_generates_arithmetic_patch_without_modifying_source(tmp_path):
    source, test_file = create_test_repo(tmp_path)

    diagnosis = Diagnosis(
        category=FailureCategory.TEST_FAILURE,
        summary="Test failure",
        evidence=[
            "FAILED tests/test_calculator.py::test_subtract - AssertionError"
        ],
        confidence=0.95,
    )

    proposal = generate_patch(test_file, source)

    assert proposal is not None
    assert "a - b" in proposal.proposed_code
    assert "a + b" in proposal.original_code
    assert "a + b" in source.read_text(encoding="utf-8")
    assert proposal.confidence == 0.9


def test_does_not_propose_when_current_code_is_correct(tmp_path):
    source, test_file = create_test_repo(tmp_path)

    source.write_text(
        "def subtract(a, b):\n"
        "    return a - b\n",
        encoding="utf-8",
    )

    proposal = generate_patch(test_file, source)

    assert proposal is None


def test_does_not_guess_when_multiple_operators_match(tmp_path):
    source, test_file = create_test_repo(tmp_path)

    source.write_text(
        "def subtract(a, b):\n"
        "    return a * b\n",
        encoding="utf-8",
    )

    test_file.write_text(
        "from calculator import subtract\n\n"
        "def test_subtract():\n"
        "    assert subtract(0, 0) == 0\n",
        encoding="utf-8",
    )

    proposal = generate_patch(test_file, source)

    assert proposal is None
