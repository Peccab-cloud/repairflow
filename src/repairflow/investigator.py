import ast
import operator
import re
from pathlib import Path

from .models import Diagnosis, RootCause, FailureCategory


SAFE_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}


def safe_evaluate(node, variables):
    """Evaluate a restricted arithmetic expression without executing source code."""

    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value

    if isinstance(node, ast.Name) and node.id in variables:
        return variables[node.id]

    if isinstance(node, ast.BinOp) and type(node.op) in SAFE_OPERATORS:
        left = safe_evaluate(node.left, variables)
        right = safe_evaluate(node.right, variables)
        return SAFE_OPERATORS[type(node.op)](left, right)

    raise ValueError("Unsupported expression")


def find_assertion(test_tree):
    """Find a simple assertion comparing a function call with a literal."""

    for node in ast.walk(test_tree):
        if not isinstance(node, ast.Assert):
            continue

        comparison = node.test

        if not isinstance(comparison, ast.Compare):
            continue

        if (
            len(comparison.ops) != 1
            or not isinstance(comparison.ops[0], ast.Eq)
            or len(comparison.comparators) != 1
        ):
            continue

        call = comparison.left
        expected = comparison.comparators[0]

        if not isinstance(call, ast.Call):
            continue

        if not isinstance(call.func, ast.Name):
            continue

        if not isinstance(expected, ast.Constant):
            continue

        if type(expected.value) not in (int, float):
            continue

        if not all(
            isinstance(arg, ast.Constant)
            and type(arg.value) in (int, float)
            for arg in call.args
        ):
            continue

        if call.keywords:
            continue

        return call.func.id, [arg.value for arg in call.args], expected.value

    return None


def investigate(
    diagnosis: Diagnosis,
    repo_path: Path | None = None,
) -> RootCause:

    evidence = list(diagnosis.evidence)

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

    if diagnosis.category != FailureCategory.TEST_FAILURE:
        return RootCause(
            hypothesis="The root cause is currently unknown.",
            evidence=evidence,
            confidence=0.0,
            explanation="Source inspection currently supports test failures only.",
        )

    if repo_path is None:
        return RootCause(
            hypothesis="A test expectation may not match program behaviour.",
            evidence=evidence,
            confidence=0.4,
            explanation="No repository path was provided for source inspection.",
        )

    repo_path = repo_path.resolve()

    for item in evidence:
        match = re.search(r"FAILED\s+([^:\s]+)", item)

        if not match:
            continue

        test_path = (repo_path / match.group(1)).resolve()

        if not test_path.is_relative_to(repo_path):
            continue

        if not test_path.is_file():
            continue

        try:
            test_source = test_path.read_text(encoding="utf-8")
            test_tree = ast.parse(test_source)
        except (OSError, SyntaxError, UnicodeDecodeError):
            continue

        assertion = find_assertion(test_tree)

        if assertion is None:
            continue

        function_name, arguments, expected = assertion

        imported_names = {}

        for node in ast.walk(test_tree):
            if isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    imported_names[alias.asname or alias.name] = alias.name

        actual_function_name = imported_names.get(
            function_name,
            function_name,
        )

        for source_path in repo_path.rglob("*.py"):
            if "tests" in source_path.parts:
                continue

            try:
                source = source_path.read_text(encoding="utf-8")
                tree = ast.parse(source)
            except (OSError, SyntaxError, UnicodeDecodeError):
                continue

            for node in ast.walk(tree):
                if not (
                    isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
                    and node.name == actual_function_name
                ):
                    continue

                if isinstance(node, ast.AsyncFunctionDef):
                    continue

                if len(node.body) != 1 or not isinstance(node.body[0], ast.Return):
                    continue

                if node.body[0].value is None:
                    continue

                parameters = node.args.args

                if len(parameters) != len(arguments):
                    continue

                variables = {
                    parameter.arg: value
                    for parameter, value in zip(parameters, arguments)
                }

                try:
                    actual = safe_evaluate(node.body[0].value, variables)
                except (ValueError, TypeError, ZeroDivisionError):
                    continue

                source_evidence = (
                    f"Found function {actual_function_name} "
                    f"in {source_path.relative_to(repo_path)}."
                )

                evidence.append(source_evidence)
                evidence.append(
                    f"Test expects {expected}; safe static evaluation "
                    f"of the implementation produces {actual}."
                )

                if actual != expected:
                    return RootCause(
                        hypothesis=(
                            f"Function {actual_function_name} produces "
                            f"{actual}, but the test expects {expected}."
                        ),
                        evidence=evidence,
                        confidence=0.95,
                        explanation=(
                            "REPAIRFLOW compared the test's literal inputs "
                            "and expected value with a restricted static "
                            "evaluation of the function's arithmetic return "
                            "expression. The values do not match. No repository "
                            "code was executed."
                        ),
                    )

                return RootCause(
                    hypothesis=(
                        f"Function {actual_function_name} matches "
                        "the tested expected value."
                    ),
                    evidence=evidence,
                    confidence=0.85,
                    explanation=(
                        "The supported arithmetic expression matches "
                        "the test's expected value for these inputs. "
                        "This does not prove the function is correct "
                        "for every possible input."
                    ),
                )

    return RootCause(
        hypothesis="The exact root cause could not be identified.",
        evidence=evidence,
        confidence=0.0,
        explanation=(
            "REPAIRFLOW could not safely verify the failing test "
            "against a supported source expression."
        ),
    )
