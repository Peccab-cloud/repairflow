# REPAIRFLOW Trap Pack

A reproducible collection of CI log fixtures used to evaluate REPAIRFLOW's
failure classification behaviour.

## Running the tests

From the project root, with the virtual environment active:

    pytest -q tests/test_trap_pack.py

## Test cases

| ID | Scenario | Expected behaviour |
|---|---|---|
| T01 | Test assertion failure | TEST_FAILURE |
| T02 | Missing dependency | DEPENDENCY_IMPORT |
| T03 | Syntax/build error | LINT_BUILD |
| T04 | Unknown log | UNKNOWN, zero confidence |
| T05 | Equal evidence | Ambiguous summary, zero confidence |
| T06 | Duplicate evidence | Duplicate lines are removed |
| T07 | Misleading text | Demonstrates a keyword false positive |
| T08 | Competing evidence | Category with more evidence wins |

## Known limitation

REPAIRFLOW currently uses regular expressions for log classification.
It does not understand the context of matching phrases. T07 deliberately
demonstrates how documentation mentioning an error keyword can be mistaken
for an actual failure.

These tests document current behaviour and known limitations. They do not
claim perfect classification.
