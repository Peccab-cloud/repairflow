from pathlib import Path

from repairflow.models import PatchProposal
from repairflow.verification.runner import verify_patch


def create_repo(tmp_path: Path):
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

    return repo, source, test_file


def create_proposal(source: Path, original: str, proposed: str):
    return PatchProposal(
        file_path=str(source),
        original_code=original,
        proposed_code=proposed,
        diff="test diff",
        explanation="Test repair proposal",
        confidence=0.9,
    )


def test_verifies_successful_patch_in_temporary_copy(tmp_path):
    repo, source, test_file = create_repo(tmp_path)
    proposal = create_proposal(source, "a + b", "a - b")

    result = verify_patch(repo, test_file, proposal)

    assert result["status"] == "passed"
    assert result["passed"] is True
    assert source.read_text(encoding="utf-8").find("a + b") != -1


def test_reports_failed_patch(tmp_path):
    repo, source, test_file = create_repo(tmp_path)
    proposal = create_proposal(source, "a + b", "a * b")

    result = verify_patch(repo, test_file, proposal)

    assert result["status"] == "failed"
    assert result["passed"] is False


def test_rejects_patch_with_wrong_original_code(tmp_path):
    repo, source, test_file = create_repo(tmp_path)
    proposal = create_proposal(source, "wrong code", "a - b")

    result = verify_patch(repo, test_file, proposal)

    assert result["status"] == "rejected"
    assert result["passed"] is False


def test_rejects_source_outside_repository(tmp_path):
    repo, source, test_file = create_repo(tmp_path)
    outside_source = tmp_path / "outside.py"
    outside_source.write_text("def example(): pass\n", encoding="utf-8")

    proposal = create_proposal(outside_source, "def example(): pass", "pass")

    result = verify_patch(repo, test_file, proposal)

    assert result["status"] == "rejected"
    assert result["passed"] is False
