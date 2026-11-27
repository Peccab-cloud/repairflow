
from .models import Diagnosis, RootCause, FailureCategory


def investigate(diagnosis: Diagnosis) -> RootCause:
    evidence = diagnosis.evidence

    if diagnosis.category == FailureCategory.DEPENDENCY_IMPORT:
        return RootCause(
            hypothesis="A required dependency may be missing or unavailable.",
            evidence=evidence,
            confidence=0.6,
            explanation=(
                "The failure contains dependency or import-related "
                "errors. The project's dependency declarations must "
                "be checked to confirm the cause."
            ),
        )

    if diagnosis.category == FailureCategory.TEST_FAILURE:
        return RootCause(
            hypothesis="A test expectation may not match the program's behaviour.",
            evidence=evidence,
            confidence=0.4,
            explanation=(
                "The log indicates a test failure. The failing test "
                "and related source code must be inspected to identify "
                "the exact cause."
            ),
        )

    if diagnosis.category == FailureCategory.LINT_BUILD:
        return RootCause(
            hypothesis="A source code or build configuration issue may exist.",
            evidence=evidence,
            confidence=0.4,
            explanation=(
                "The log indicates a linting or build failure. "
                "The relevant source files and build configuration "
                "must be inspected to confirm the cause."
            ),
        )

    return RootCause(
        hypothesis="The root cause is currently unknown.",
        evidence=evidence,
        confidence=0.0,
        explanation=(
            "There is insufficient recognised evidence to identify "
            "a likely root cause."
        ),
    )
