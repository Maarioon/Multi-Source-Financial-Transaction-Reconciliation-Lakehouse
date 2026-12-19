# Multi-Source Financial & Transaction Reconciliation Lakehouse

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

```bash
pip install -r requirements-dev.txt && python -m pytest
```

## How to prove it works

- `pytest` covers the four classifications, fee tolerance, normalisation and each quality rule.

## Layout

```
src dirs   recon
tests/      unit tests
```

## License

MIT
