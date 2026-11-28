import shutil
import subprocess
import tempfile
from pathlib import Path

from ..models import PatchProposal


def verify_patch(
    repo_path: Path,
    test_path: Path,
    proposal: PatchProposal,
    timeout: int = 30,
) -> dict:
    """Verify a proposed patch in a temporary repository copy."""

    repo_path = repo_path.resolve()
    test_path = test_path.resolve()

    try:
        test_path.relative_to(repo_path)
        source_path = Path(proposal.file_path).resolve()
        source_path.relative_to(repo_path)
    except ValueError:
        return {
            "status": "rejected",
            "passed": False,
            "message": "Test or source file is outside the repository.",
        }

    if not repo_path.is_dir():
        return {
            "status": "rejected",
            "passed": False,
            "message": "Repository directory does not exist.",
        }

    if not test_path.is_file() or not source_path.is_file():
        return {
            "status": "rejected",
            "passed": False,
            "message": "Test or source file does not exist.",
        }

    original_source = source_path.read_text(encoding="utf-8")

    if proposal.original_code not in original_source:
        return {
            "status": "rejected",
            "passed": False,
            "message": "Original code does not match the repository.",
        }

    if original_source.count(proposal.original_code) != 1:
        return {
            "status": "rejected",
            "passed": False,
            "message": "Original code is ambiguous.",
        }

    updated_source = original_source.replace(
        proposal.original_code,
        proposal.proposed_code,
        1,
    )

    try:
        with tempfile.TemporaryDirectory(
            prefix="repairflow-verify-"
        ) as temporary_directory:

            temporary_repo = Path(temporary_directory) / "repo"

            shutil.copytree(
                repo_path,
                temporary_repo,
                ignore=shutil.ignore_patterns(
                    ".git",
                    ".venv",
                    "__pycache__",
                    ".pytest_cache",
                ),
            )

            relative_source = source_path.relative_to(repo_path)
            temporary_source = temporary_repo / relative_source

            temporary_source.write_text(
                updated_source,
                encoding="utf-8",
            )

            relative_test = test_path.relative_to(repo_path)
            temporary_test = temporary_repo / relative_test

            result = subprocess.run(
                [
                    "python",
                    "-m",
                    "pytest",
                    "-q",
                    str(temporary_test),
                ],
                cwd=temporary_repo,
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )

            return {
                "status": "passed" if result.returncode == 0 else "failed",
                "passed": result.returncode == 0,
                "returncode": result.returncode,
                "stdout": result.stdout[-4000:],
                "stderr": result.stderr[-4000:],
                "message": (
                    "Patch passed verification."
                    if result.returncode == 0
                    else "Patch did not pass verification."
                ),
            }

    except subprocess.TimeoutExpired:
        return {
            "status": "timeout",
            "passed": False,
            "message": "Verification exceeded the time limit.",
        }

    except (OSError, UnicodeDecodeError) as error:
        return {
            "status": "error",
            "passed": False,
            "message": str(error),
        }
