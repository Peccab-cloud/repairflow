
import click
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from .analyzer import analyze_log
from .investigator import investigate
from .tracing import save_trace

console = Console()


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
def analyze(log_file: Path, repo_path: Path | None):
    """Analyse and investigate a CI failure log."""

    log = log_file.read_text(encoding="utf-8", errors="replace")

    # Stage 1: Analyse the failure
    diagnosis = analyze_log(log)

    # Stage 2: Investigate the likely root cause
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

    trace_data = {
        "diagnosis": diagnosis.model_dump(mode="json"),
        "root_cause": root_cause.model_dump(mode="json"),
    }

    trace_file = save_trace(str(log_file), trace_data)
    console.print(f"\n[green]Trace saved:[/green] {trace_file}")


if __name__ == "__main__":
    app()
