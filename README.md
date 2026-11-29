# REPAIRFLOW

A Python-based CLI tool for CI failure analysis, root-cause investigation, repair proposals, and test verification.

## Project Status

Working hackathon prototype — actively under development.

## Current Capabilities

- Command-line interface (CLI)
- CI failure log analysis and classification
- Evidence extraction
- Static root-cause investigation
- Limited arithmetic patch generation
- Patch verification by running tests in a temporary repository copy
- JSON execution traces

## Supported Failure Categories

- Test failures
- Dependency and import errors
- Lint and build failures
- Unknown failures

## Installation

Requirements: Python 3.10 or later.

Clone the repository and install dependencies:

    git clone https://github.com/Peccab-cloud/repairflow.git
    cd repairflow

    python -m venv .venv
    source .venv/bin/activate

    pip install -e ".[dev]"

## Usage

Check that REPAIRFLOW is running:

    repairflow hello

Analyze a CI failure:

    repairflow analyze fixtures/test_failure/sample.log

Analyze with repository investigation:

    repairflow analyze fixtures/test_failure/sample.log \
      --repo fixtures/test_failure/repo

Generate a repair proposal:

    repairflow analyze fixtures/test_failure/sample.log \
      --repo fixtures/test_failure/repo \
      --propose-patch

Generate and verify a repair proposal:

    repairflow analyze fixtures/test_failure/sample.log \
      --repo fixtures/test_failure/repo \
      --propose-patch \
      --verify-patch

## Current Limitations

- Patch generation supports a limited set of simple arithmetic errors.
- It does not automatically repair arbitrary code.
- Verification runs tests in a temporary repository copy; this is not a complete security sandbox.
- The repository includes a GitHub Actions workflow that runs the test suite on pushes and pull requests.
- Automatic integration with external CI providers is not implemented.
- Human review is required before accepting a proposed repair.

## Testing

Run the test suite:

    pytest -v

## Demo

Run the end-to-end demonstration:

    ./scripts/demo.sh

The demo intentionally runs a failing test, analyzes its failure, proposes a repair,
and verifies the proposal in a temporary repository copy. The original source remains unchanged.

## Trap Pack

The `trap_pack/` directory contains eight sample CI failure logs covering common,
ambiguous, misleading, and competing evidence scenarios.

Run the Trap Pack tests:

    pytest -q tests/test_trap_pack.py

## Continuous Integration

GitHub Actions runs the project's test suite on pushes and pull requests to `main`.

## License

MIT License
