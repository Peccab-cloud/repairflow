import re
from .models import Diagnosis, FailureCategory


PATTERNS = {
    FailureCategory.TEST_FAILURE: [
        r"FAILED ",
        r"AssertionError",
        r"pytest\.fail",
        r"test failed",
        r"Expected .* but got",
    ],
    FailureCategory.DEPENDENCY_IMPORT: [
        r"ModuleNotFoundError",
        r"ImportError",
        r"No module named",
        r"cannot import name",
        r"Could not find a version",
    ],
    FailureCategory.LINT_BUILD: [
        r"SyntaxError",
        r"error TS\d+",
        r"eslint",
        r"ruff",
        r"Build failed",
        r"Compilation failed",
    ],
}


def analyze_log(log: str) -> Diagnosis:
    scores = {}
    evidence = {}

    for category, patterns in PATTERNS.items():
        matches = []

        for line in log.splitlines():
            for pattern in patterns:
                if re.search(pattern, line, re.IGNORECASE):
                    matches.append(line.strip())
                    break

        unique_matches = list(dict.fromkeys(matches))
        scores[category] = len(unique_matches)
        evidence[category] = unique_matches

    ranked = sorted(
        scores.items(),
        key=lambda item: item[1],
        reverse=True,
    )

    best, score = ranked[0]

    if score == 0:
        return Diagnosis(
            category=FailureCategory.UNKNOWN,
            summary="No recognised failure pattern was found.",
            confidence=0.0,
        )

    total = sum(scores.values())
    confidence = score / total

    ambiguous = (
        len(ranked) > 1
        and ranked[1][1] == score
    )

    if ambiguous:
        confidence = 0.0

    return Diagnosis(
        category=best,
        summary=(
            "Multiple failure categories have equal evidence."
            if ambiguous
            else f"Detected a likely {best.value.replace('_', ' ')}."
        ),
        evidence=evidence[best][:10],
        confidence=round(confidence, 2),
    )
