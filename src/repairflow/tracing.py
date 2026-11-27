import json
from datetime import datetime, timezone
from pathlib import Path


def save_trace(input_file: str, diagnosis: dict) -> Path:
    trace_dir = Path("traces")
    trace_dir.mkdir(exist_ok=True)

    timestamp = datetime.now(timezone.utc)
    trace_file = trace_dir / f"trace_{timestamp.strftime('%Y%m%d_%H%M%S_%f')}.json"

    trace = {
        "timestamp": timestamp.isoformat(),
        "input_file": input_file,
        "event": "failure_analysis",
        "diagnosis": diagnosis,
    }

    trace_file.write_text(
        json.dumps(trace, indent=4),
        encoding="utf-8",
    )

    return trace_file
