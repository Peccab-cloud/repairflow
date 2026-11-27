import click
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from .analyzer import analyze_log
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
def analyze(log_file: Path):
    """Analyse a CI failure log."""

    log = log_file.read_text(encoding="utf-8", errors="replace")
    diagnosis = analyze_log(log)

    table = Table(title="REPAIRFLOW — Failure Analysis")
    table.add_column("Field", style="cyan")
    table.add_column("Result")

    table.add_row("Category", diagnosis.category.value)
    table.add_row("Summary", diagnosis.summary)
    table.add_row("Confidence", f"{diagnosis.confidence:.0%}")

    console.print(table)

    if diagnosis.evidence:
        console.print(Panel(
            "\n".join(diagnosis.evidence),
            title="Evidence extracted from log",
        ))

    trace_file = save_trace(str(log_file), diagnosis.model_dump(mode="json"))
    console.print(f"\n[green]Trace saved:[/green] {trace_file}")


if __name__ == "__main__":
    app()
