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

        for pattern in patterns:
            for line in log.splitlines():
                if re.search(pattern, line, re.IGNORECASE):
                    matches.append(line.strip())

        scores[category] = len(matches)
        evidence[category] = list(dict.fromkeys(matches))

    best = max(scores, key=scores.get)
    score = scores[best]

    if score == 0:
        return Diagnosis(
            category=FailureCategory.UNKNOWN,
            summary="No recognised failure pattern was found.",
            confidence=0.0,
        )

    total = sum(scores.values())

    return Diagnosis(
        category=best,
        summary=f"Detected a likely {best.value.replace('_', ' ')}.",
        evidence=evidence[best][:10],
        confidence=round(score / total, 2),
    )
