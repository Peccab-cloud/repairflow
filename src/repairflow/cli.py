import ast
import re
import click
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from .analyzer import analyze_log
from .investigator import investigate
from .patcher import generate_patch
from .tracing import save_trace
from .verification.runner import verify_patch as verify_patch_fn

console = Console()


def find_patch_targets(diagnosis, repo_path):
    """Locate the failed test and its imported source file."""

    if repo_path is None:
        return None

    match = next(
        (
            re.search(r"FAILED\s+([^:\s]+)", evidence)
            for evidence in diagnosis.evidence
            if re.search(r"FAILED\s+([^:\s]+)", evidence)
        ),
        None,
    )

    if match is None:
        return None

    repo = repo_path.resolve()
    test_path = (repo / match.group(1)).resolve()

    try:
        test_path.relative_to(repo)
    except ValueError:
        return None

    if not test_path.is_file():
        return None

    try:
        tree = ast.parse(test_path.read_text(encoding="utf-8"))
    except (OSError, SyntaxError, UnicodeDecodeError):
        return None

    targets = []

    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom) or not node.module:
            continue

        module_path = repo / (node.module.replace(".", "/") + ".py")

        if not module_path.is_file():
            continue

        for imported in node.names:
            targets.append((imported.name, module_path))

    if not targets:
        return None

    unique_targets = list(set(targets))

    if len(unique_targets) != 1:
        return None

    return test_path, unique_targets[0][1]


@click.group()
def app():
    """REPAIRFLOW: AI-powered CI failure triage and repair."""
    pass


@app.command()
def hello():
    """Check that REPAIRFLOW is running."""
    console.print("[bold green]REPAIRFLOW is online![/bold green]")


@app.command()
@click.argument(
    "log_file",
    type=click.Path(exists=True, dir_okay=False, path_type=Path),
)
@click.option(
    "--repo",
    "repo_path",
    type=click.Path(exists=True, file_okay=False, path_type=Path),
    default=None,
    help="Path to the repository to inspect.",
)
@click.option(
    "--propose-patch",
    is_flag=True,
    help="Generate a repair proposal without modifying source files.",
)
@click.option(
    "--verify-patch",
    is_flag=True,
    help="Verify a proposed patch in a temporary copy.",
)
def analyze(
    log_file: Path,
    repo_path: Path | None,
    propose_patch: bool,
    verify_patch: bool,
):
    """Analyse and investigate a CI failure log."""

    if verify_patch and not propose_patch:
        raise click.UsageError(
            "--verify-patch requires --propose-patch."
        )

    log = log_file.read_text(encoding="utf-8", errors="replace")

    diagnosis = analyze_log(log)
    root_cause = investigate(diagnosis, repo_path)

    table = Table(title="REPAIRFLOW — Diagnostic Report")
    table.add_column("Field", style="cyan")
    table.add_column("Result")

    table.add_row("Category", diagnosis.category.value)
    table.add_row("Summary", diagnosis.summary)
    table.add_row("Analysis Confidence", f"{diagnosis.confidence:.0%}")
    table.add_row("Root Cause", root_cause.hypothesis)
    table.add_row("Investigation Confidence", f"{root_cause.confidence:.0%}")

    console.print(table)

    if diagnosis.evidence:
        console.print(Panel(
            "\n".join(diagnosis.evidence),
            title="Failure Evidence",
        ))

    if root_cause.evidence:
        console.print(Panel(
            "\n".join(root_cause.evidence),
            title="Investigation Evidence",
        ))

    console.print(Panel(
        root_cause.explanation,
        title="Investigator Explanation",
    ))

    patch_proposal = None
    verification_result = None

    if propose_patch:
        targets = find_patch_targets(diagnosis, repo_path)

        if targets is None:
            console.print(
                "[yellow]Could not safely identify patch targets.[/yellow]"
            )
        else:
            test_path, source_path = targets
            patch_proposal = generate_patch(test_path, source_path)

            if patch_proposal is None:
                console.print(
                    "[yellow]No safe, unambiguous patch could be generated.[/yellow]"
                )
            else:
                console.print(Panel(
                    patch_proposal.explanation,
                    title="Proposed Repair",
                ))
                console.print(Panel(
                    patch_proposal.diff,
                    title="Proposed Diff",
                ))
                console.print(
                    "[green]Proposal generated. Original source remains unchanged.[/green]"
                )

                if verify_patch:
                    verification_result = verify_patch_fn(
                        repo_path,
                        test_path,
                        patch_proposal,
                    )

                    console.print(Panel(
                        verification_result["message"],
                        title="Patch Verification",
                    ))

                    if verification_result["passed"]:
                        console.print(
                            "[bold green]VERIFICATION PASSED[/bold green]"
                        )
                    else:
                        console.print(
                            "[bold red]VERIFICATION DID NOT PASS[/bold red]"
                        )

    trace_data = {
        "diagnosis": diagnosis.model_dump(mode="json"),
        "root_cause": root_cause.model_dump(mode="json"),
        "patch_proposal": (
            patch_proposal.model_dump(mode="json")
            if patch_proposal else None
        ),
        "verification": verification_result,
    }

    trace_file = save_trace(str(log_file), trace_data)
    console.print(f"\n[green]Trace saved:[/green] {trace_file}")


if __name__ == "__main__":
    app()
