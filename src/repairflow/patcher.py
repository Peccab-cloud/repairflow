
import ast
import difflib
import io
import operator
import tokenize
from pathlib import Path

from .investigator import find_assertion, safe_evaluate
from .models import PatchProposal


SAFE_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
}

OPERATOR_SYMBOLS = {
    ast.Add: "+",
    ast.Sub: "-",
    ast.Mult: "*",
    ast.Div: "/",
}


def position_to_offset(source, line_number, column):
    """Convert a line and character column into a source offset."""
    lines = source.splitlines(keepends=True)

    if line_number < 1 or line_number > len(lines):
        raise ValueError("Invalid source position")

    return sum(len(line) for line in lines[:line_number - 1]) + column


def ast_position_to_offset(source, line_number, byte_column):
    """Convert an AST UTF-8 byte column into a character offset."""
    lines = source.splitlines(keepends=True)
    line = lines[line_number - 1]

    character_column = len(
        line.encode("utf-8")[:byte_column].decode("utf-8")
    )

    return position_to_offset(source, line_number, character_column)


def generate_patch(
    test_path: Path,
    source_path: Path,
) -> PatchProposal | None:
    """Generate a repair proposal without modifying source files."""

    try:
        test_source = test_path.read_text(encoding="utf-8")
        source = source_path.read_text(encoding="utf-8")

        test_tree = ast.parse(test_source)
        source_tree = ast.parse(source)

    except (OSError, SyntaxError, UnicodeDecodeError):
        return None

    assertion = find_assertion(test_tree)

    if assertion is None:
        return None

    function_name, arguments, expected = assertion

    functions = [
        node
        for node in ast.walk(source_tree)
        if isinstance(node, ast.FunctionDef)
        and node.name == function_name
    ]

    if len(functions) != 1:
        return None

    function = functions[0]

    if len(function.body) != 1:
        return None

    return_node = function.body[0]

    if not isinstance(return_node, ast.Return):
        return None

    expression = return_node.value

    if not isinstance(expression, ast.BinOp):
        return None

    current_operator = type(expression.op)

    if current_operator not in SAFE_OPERATORS:
        return None

    if len(function.args.args) != len(arguments):
        return None

    variables = {
        parameter.arg: value
        for parameter, value in zip(function.args.args, arguments)
    }

    try:
        current_result = safe_evaluate(expression, variables)
    except (ValueError, TypeError, ZeroDivisionError):
        return None

    if current_result == expected:
        return None

    candidates = []

    for operator_type in SAFE_OPERATORS:
        candidate_expression = ast.BinOp(
            left=expression.left,
            op=operator_type(),
            right=expression.right,
        )

        try:
            result = safe_evaluate(candidate_expression, variables)
        except (ValueError, TypeError, ZeroDivisionError):
            continue

        if result == expected:
            candidates.append(operator_type)

    if len(candidates) != 1:
        return None

    replacement_operator = OPERATOR_SYMBOLS[candidates[0]]
    old_operator = OPERATOR_SYMBOLS[current_operator]

    if replacement_operator == old_operator:
        return None

    try:
        left_end = ast_position_to_offset(
            source,
            expression.left.end_lineno,
            expression.left.end_col_offset,
        )

        right_start = ast_position_to_offset(
            source,
            expression.right.lineno,
            expression.right.col_offset,
        )

        tokens = tokenize.generate_tokens(
            io.StringIO(source).readline
        )

        matching_tokens = []

        for token in tokens:
            if (
                token.type == tokenize.OP
                and token.string == old_operator
            ):
                token_start = position_to_offset(
                    source,
                    token.start[0],
                    token.start[1],
                )

                token_end = position_to_offset(
                    source,
                    token.end[0],
                    token.end[1],
                )

                if left_end <= token_start and token_end <= right_start:
                    matching_tokens.append((token_start, token_end))

    except (ValueError, SyntaxError, tokenize.TokenError):
        return None

    if len(matching_tokens) != 1:
        return None

    start_offset, end_offset = matching_tokens[0]

    updated_source = (
        source[:start_offset]
        + replacement_operator
        + source[end_offset:]
    )

    try:
        updated_tree = ast.parse(updated_source)
    except SyntaxError:
        return None

    updated_functions = [
        node
        for node in ast.walk(updated_tree)
        if isinstance(node, ast.FunctionDef)
        and node.name == function_name
    ]

    if len(updated_functions) != 1:
        return None

    proposed_expression = updated_functions[0].body[0].value

    original_code = ast.get_source_segment(source, expression)
    proposed_code = ast.get_source_segment(
        updated_source,
        proposed_expression,
    )

    if not original_code or not proposed_code:
        return None

    diff = "".join(
        difflib.unified_diff(
            source.splitlines(keepends=True),
            updated_source.splitlines(keepends=True),
            fromfile=str(source_path),
            tofile=str(source_path) + ".proposed",
        )
    )

    return PatchProposal(
        file_path=str(source_path),
        original_code=original_code,
        proposed_code=proposed_code,
        diff=diff,
        explanation=(
            f"The test expects {expected}, but the current implementation "
            f"produces {current_result}. Replacing {old_operator} with "
            f"{replacement_operator} produces the expected result."
        ),
        confidence=0.9,
    )

