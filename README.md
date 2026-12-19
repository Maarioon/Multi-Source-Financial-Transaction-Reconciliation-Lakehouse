# Multi-Source Financial & Transaction Reconciliation Lakehouse

> **New here? Start with the [step-by-step guide](docs/STEP-BY-STEP.md)** and the **[hands-on walkthrough](docs/WALKTHROUGH.md).** The guide walks through prerequisites, setup, building each component, deploying, verifying, troubleshooting and adapting the project to your own.

Match payment-gateway, bank-settlement and internal-ledger records, classify every discrepancy, and quarantine batches that fail data-quality gates.

![Architecture](docs/architecture.svg)

## Problem

Gateways, bank files and ledgers rarely agree on the first pass because of settlement delays, fee adjustments, partial refunds and retried duplicates.

## Architecture

- Bronze: raw CSV/JSON drops from each source. Silver: normalized schema (UTC timestamps, integer minor units, uppercase currency). Gold: reconciliation and discrepancy tables, queried through Athena and a BI dashboard.
- The matcher performs a full outer join on a reference key and classifies each record: `MATCHED`, `AMOUNT_MISMATCH`, `MISSING_IN_SETTLEMENT`, `MISSING_IN_LEDGER`.
- A quality gate checks nulls, uniqueness, row-count and freshness; a failing batch is quarantined instead of loaded.

| Component | Role |
|---|---|
| `recon/normalize.py` | Decimal-safe amounts, timezone and currency normalization |
| `recon/match.py` | Full-outer-join classification with fee tolerance |
| `recon/quality.py` | Batch quality gate (nulls, duplicates, row count, freshness) |

## Operational challenges and how this design handles them

| Challenge | Approach |
|---|---|
| Float errors | Amounts are parsed with `Decimal` into integer minor units |
| Duplicate retries | Matcher dedupes on reference before comparing |
| Bad batches | Gate returns the reasons; the pipeline moves the file to quarantine |

## Getting started

Full detail, with Windows and macOS/Linux commands, expected output and troubleshooting, is in the [step-by-step guide](docs/STEP-BY-STEP.md). The short version:

1. Install Git and Python 3.11+ (add Docker Desktop and Terraform if the guide's prerequisites list them).
2. Clone and enter the repo: `git clone https://github.com/Maarioon/Multi-Source-Financial-Transaction-Reconciliation-Lakehouse.git` then `cd` into it.
3. Create and activate a virtual environment: `python -m venv .venv` then `.\.venv\Scripts\Activate.ps1` (Windows) or `source .venv/bin/activate` (macOS/Linux).
4. Install and test:

```bash
pip install -r requirements-dev.txt && python -m pytest
```

5. Continue with *Build and understand it, step by step* in the guide to run the stack, deploy and adapt it.

## How to prove it works

- `pytest` covers the four classifications, fee tolerance, normalisation and each quality rule.

## Layout

Every tracked file and what it is for (the step-by-step guide explains each one in depth):

| Path | What it is |
|---|---|
| `.github/workflows/ci.yml` | GitHub Actions pipeline (lint, test, validate on every push and pull request) |
| `README.md` | Project overview |
| `conftest.py` | pytest configuration so tests can import the project from the repo root |
| `docs/architecture.md` | Documentation |
| `recon/match.py` | Classify records from settlement vs ledger. |
| `recon/normalize.py` | Normalise records from different sources into one shape. |
| `recon/quality.py` | Quality gate for a batch of normalised records. |
| `requirements-dev.txt` | Python dependencies |
| `tests/test_core.py` | Unit tests (4 test functions) |

## License

MIT
