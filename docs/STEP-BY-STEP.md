# Multi-Source Financial & Transaction Reconciliation Lakehouse: step-by-step guide

> Follow this document from top to bottom and you will have the whole project running on your own machine, understand every moving part, and know exactly what to change to build your own version. Commands are given for **Windows PowerShell** and for **macOS / Linux (bash)** wherever they differ.

## Contents

1. [What you are building](#what-you-are-building)
2. [Prerequisites](#prerequisites)
3. [Get the code](#get-the-code)
4. [Project map: what every file is for](#project-map-what-every-file-is-for)
5. [Set up your local environment](#set-up-your-local-environment)
6. [Build and understand it, step by step](#build-and-understand-it-step-by-step)
7. [Verify it works](#verify-it-works)
8. [How the CI pipeline protects you](#how-the-ci-pipeline-protects-you)
9. [Make it your own](#make-it-your-own)
10. [Troubleshooting](#troubleshooting)
11. [Clean up](#clean-up)
12. [Further reading](#further-reading)

## What you are building

Match payment-gateway, bank-settlement and internal-ledger records, classify every discrepancy, and quarantine batches that fail data-quality gates.

**The problem it solves.** Gateways, bank files and ledgers rarely agree on the first pass because of settlement delays, fee adjustments, partial refunds and retried duplicates.

![Architecture](architecture.svg)

*Figure 1: the architecture you will assemble. The same diagram, with a written walkthrough of every box and arrow, is in [architecture.md](architecture.md).*

| | |
|---|---|
| Difficulty | Beginner-friendly |
| Time to reproduce | 1 to 2 hours |
| What you need | Git, Python 3.11+ |
| Cloud cost | Nothing. Everything runs locally. |

**How much has been verified.** The unit tests pass (4 tests on the last run). Anything not listed here is a design described in the documentation rather than something measured.

## Prerequisites

Install each tool below, then run its check command. Every check should print a version number rather than an error.

| Tool | Windows (PowerShell) | macOS (Homebrew) | Check |
|---|---|---|---|
| Git | `winget install --id Git.Git -e` | `brew install git` | `git --version` |
| Python 3.12+ | `winget install --id Python.Python.3.12 -e` | `brew install python@3.12` | `python --version` |

On Linux use your package manager (`apt`, `dnf`, ...) or the vendor's download page for the same tools.

## Get the code

```bash
git clone https://github.com/Maarioon/Multi-Source-Financial-Transaction-Reconciliation-Lakehouse.git
cd Multi-Source-Financial-Transaction-Reconciliation-Lakehouse
```
Look around before you run anything:

```bash
ls            # macOS / Linux
dir           # Windows
```
## Project map: what every file is for

| Path | What it is |
|---|---|
| `.editorconfig` | Editor formatting rules |
| `.github/workflows/ci.yml` | GitHub Actions pipeline (lint, test, validate on every push and pull request) |
| `.gitignore` | Files Git must never track (virtualenvs, state, secrets) |
| `LICENSE` | MIT license |
| `README.md` | Project overview |
| `conftest.py` | pytest configuration so tests can import the project from the repo root |
| `docs/architecture.md` | Documentation |
| `docs/architecture.svg` | Architecture diagram (vector) |
| `recon/__init__.py` | Package marker |
| `recon/match.py` | Classify records from settlement vs ledger. |
| `recon/normalize.py` | Normalise records from different sources into one shape. |
| `recon/quality.py` | Quality gate for a batch of normalised records. |
| `requirements-dev.txt` | Python dependencies |
| `tests/__init__.py` | Package marker |
| `tests/test_core.py` | Unit tests (4 test functions) |

## Set up your local environment

**Step 1. Create an isolated Python environment** so this project's packages do not mix with anything else on your machine.

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```
If PowerShell refuses to run the script, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once and retry.

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```
Your prompt now starts with `(.venv)`. Everything you install from here stays inside this folder.

**Step 2. Install the dependencies.**

```bash
pip install -r requirements-dev.txt
```
`requirements-dev.txt` lists exactly what is needed:

```text
pytest>=8
```
**Step 3. Run the tests.** This is the quickest way to prove your environment is correct.

```bash
python -m pytest -v
```
What you should see: every test line ending in `PASSED`, and a final summary like:

```text
4 passed, 1 warning in 0.05s
```
## Build and understand it, step by step

This is the heart of the guide. Each step explains **what** you are building, **why** it is designed that way, and shows the real code from this repository so you can copy the approach for your own project.

### Step 1. Bronze: raw CSV/JSON drops from each source.

**What and why.** Bronze: raw CSV/JSON drops from each source. Silver: normalized schema (UTC timestamps, integer minor units, uppercase currency). Gold: reconciliation and discrepancy tables, queried through Athena and a BI dashboard.

**Status of this step.** This repository documents the step as part of the design, but does not ship a separate source file for it. To build it yourself: write the smallest module or script that does exactly this one job, give it a unit test in `tests/` that fails first, then connect it to the neighbouring steps using the data shapes shown in the surrounding code.

### Step 2. The matcher performs a full outer join on a reference key and classifies each record:...

**What and why.** The matcher performs a full outer join on a reference key and classifies each record: `MATCHED`, `AMOUNT_MISMATCH`, `MISSING_IN_SETTLEMENT`, `MISSING_IN_LEDGER`.

**Status of this step.** This repository documents the step as part of the design, but does not ship a separate source file for it. To build it yourself: write the smallest module or script that does exactly this one job, give it a unit test in `tests/` that fails first, then connect it to the neighbouring steps using the data shapes shown in the surrounding code.

### Step 3. A quality gate checks nulls, uniqueness, row-count and freshness; a failing batch is...

**What and why.** A quality gate checks nulls, uniqueness, row-count and freshness; a failing batch is quarantined instead of loaded.

**Status of this step.** This repository documents the step as part of the design, but does not ship a separate source file for it. To build it yourself: write the smallest module or script that does exactly this one job, give it a unit test in `tests/` that fails first, then connect it to the neighbouring steps using the data shapes shown in the surrounding code.

### Step 4. Supporting files that wire the pieces together

**What and why.** Supporting files that wire the pieces together

**Files for this step:** `recon/match.py`, `recon/normalize.py`, `recon/quality.py`

`recon/match.py` explained: Classify records from settlement vs ledger.

| Name | Kind | Signature | Notes |
|---|---|---|---|
| `reconcile` | def | `(settlement: list[dict], ledger: list[dict], fee_tolerance: int=0) -> dict[str, list[str]]` | see source |

**Reading guide.** Read the code in this order; each entry says what the function takes, what it decides, what it calls and what it gives back, so you can follow the logic before reading the lines.

- `reconcile` (line 5)
  - **Takes** `settlement` (`list[dict]`), `ledger` (`list[dict]`), `fee_tolerance` (`int`)
  - **Decides on** `ref not in s`; `ref not in l`; `abs(s[ref]['amount'] - l[ref]['amount']) <= fee_tolerance and s[ref]['currency']`
  - **Calls** `abs`
  - **Returns** `out`

<details>
<summary><code>recon/match.py</code> (18 lines) &mdash; click to read the full file</summary>

```python
"""Classify records from settlement vs ledger."""
from __future__ import annotations


def reconcile(settlement: list[dict], ledger: list[dict], fee_tolerance: int = 0) -> dict[str, list[str]]:
    s = {r["ref"]: r for r in settlement}      # duplicates from retries collapse to one record per ref
    l = {r["ref"]: r for r in ledger}
    out = {"MATCHED": [], "AMOUNT_MISMATCH": [], "MISSING_IN_SETTLEMENT": [], "MISSING_IN_LEDGER": []}
    for ref in sorted(s.keys() | l.keys()):
        if ref not in s:
            out["MISSING_IN_SETTLEMENT"].append(ref)
        elif ref not in l:
            out["MISSING_IN_LEDGER"].append(ref)
        elif abs(s[ref]["amount"] - l[ref]["amount"]) <= fee_tolerance and s[ref]["currency"] == l[ref]["currency"]:
            out["MATCHED"].append(ref)
        else:
            out["AMOUNT_MISMATCH"].append(ref)
    return out
```

</details>

`recon/normalize.py` explained: Normalise records from different sources into one shape.

| Name | Kind | Signature | Notes |
|---|---|---|---|
| `to_minor` | def | `(amount: str | float | int, exponent: int=2) -> int` | see source |
| `to_utc` | def | `(ts: str, offset_hours: float=0.0) -> str` | see source |
| `normalise` | def | `(rec: dict, source_tz: float=0.0) -> dict` | see source |

**Reading guide.** Read the code in this order; each entry says what the function takes, what it decides, what it calls and what it gives back, so you can follow the logic before reading the lines.

- `to_minor` (line 8)
  - **Takes** `amount` (`str | float | int`), `exponent` (`int`)
  - **Calls** `Decimal`, `quantize`, `replace`
  - **Returns** `int((d * 10 ** exponent).quantize(Decimal(1), rounding=ROUND_HALF_UP))`
- `to_utc` (line 13)
  - **Takes** `ts` (`str`), `offset_hours` (`float`)
  - **Decides on** `t.tzinfo is None`
  - **Calls** `fromisoformat`, `strftime`, `replace`, `astimezone`, `timezone`, `timedelta`
  - **Returns** `t.astimezone(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')`
- `normalise` (line 20)
  - **Takes** `rec` (`dict`), `source_tz` (`float`)
  - **Calls** `to_minor`, `to_utc`
  - **Returns** `{'ref': str(rec['ref']).strip().upper(), 'amount': to_minor(rec['amoun`

<details>
<summary><code>recon/normalize.py</code> (22 lines) &mdash; click to read the full file</summary>

```python
"""Normalise records from different sources into one shape."""
from __future__ import annotations

import datetime as dt
from decimal import Decimal, ROUND_HALF_UP


def to_minor(amount: str | float | int, exponent: int = 2) -> int:
    d = Decimal(str(amount).replace(",", "").strip())
    return int((d * (10 ** exponent)).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def to_utc(ts: str, offset_hours: float = 0.0) -> str:
    t = dt.datetime.fromisoformat(ts.replace("Z", "+00:00"))
    if t.tzinfo is None:
        t = t.replace(tzinfo=dt.timezone(dt.timedelta(hours=offset_hours)))
    return t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def normalise(rec: dict, source_tz: float = 0.0) -> dict:
    return {"ref": str(rec["ref"]).strip().upper(), "amount": to_minor(rec["amount"]),
            "currency": rec["currency"].upper(), "ts": to_utc(rec["ts"], source_tz)}
```

</details>

`recon/quality.py` explained: Quality gate for a batch of normalised records.

| Name | Kind | Signature | Notes |
|---|---|---|---|
| `gate` | def | `(rows: list[dict], required: tuple[str, ...]=('ref', 'amount', 'currency', 'ts'), min_rows: int=1, max_age_s: ` | see source |

**Reading guide.** Read the code in this order; each entry says what the function takes, what it decides, what it calls and what it gives back, so you can follow the logic before reading the lines.

- `gate` (line 5)
  - **Takes** `rows` (`list[dict]`), `required` (`tuple[str, ...]`), `min_rows` (`int`), `max_age_s` (`float | None`), `now` (`float | None`), `latest_ts` (`float | None`)
  - **Decides on** `len(rows) < min_rows`; `dupes`; `max_age_s is not None and now is not None and (latest_ts is not None) and (now -`; `nulls`
  - **Returns** `reasons`

<details>
<summary><code>recon/quality.py</code> (20 lines) &mdash; click to read the full file</summary>

```python
"""Quality gate for a batch of normalised records."""
from __future__ import annotations


def gate(rows: list[dict], required: tuple[str, ...] = ("ref", "amount", "currency", "ts"), min_rows: int = 1,
         max_age_s: float | None = None, now: float | None = None, latest_ts: float | None = None) -> list[str]:
    reasons = []
    if len(rows) < min_rows:
        reasons.append(f"row count {len(rows)} below minimum {min_rows}")
    for col in required:
        nulls = sum(1 for r in rows if r.get(col) in (None, ""))
        if nulls:
            reasons.append(f"{nulls} null values in {col}")
    refs = [r.get("ref") for r in rows]
    dupes = len(refs) - len(set(refs))
    if dupes:
        reasons.append(f"{dupes} duplicate refs")
    if max_age_s is not None and now is not None and latest_ts is not None and now - latest_ts > max_age_s:
        reasons.append("data is stale")
    return reasons
```

</details>

**Checkpoint 4.** Run `python -m pytest -v` again; the tests that exercise these files must still pass. If a test fails, the failure message names the exact function and the expected value.

## Verify it works

The tests are the executable specification of the behaviour. Run them all, then one file or one test while you work:

```bash
python -m pytest -v
python -m pytest tests/ -k <word-in-test-name> -v
```
| Test file | Test | What it proves |
|---|---|---|
| `tests/test_core.py` | `test_normalisation` | Normalisation. |
| `tests/test_core.py` | `test_four_classifications_and_duplicates` | Four classifications and duplicates. |
| `tests/test_core.py` | `test_fee_tolerance_and_currency` | Fee tolerance and currency. |
| `tests/test_core.py` | `test_quality_gate` | Quality gate. |

To see that a test genuinely protects behaviour, break the code on purpose (for example change a threshold constant), run the tests, watch the matching test fail with a clear message, then undo the change.

**Further checks suggested by the project:**

- `pytest` covers the four classifications, fee tolerance, normalisation and each quality rule.

## How the CI pipeline protects you

`.github/workflows/ci.yml` runs automatically on every push and pull request on GitHub, so nobody can merge code that breaks the checks. Its steps, in order:


Open the **Actions** tab of your fork to watch it run. A red cross means a step failed; click it to read the log, fix the cause locally with the same command, and push again.

<details>
<summary><code>.github/workflows/ci.yml</code> (18 lines) &mdash; click to read the full file</summary>

```yaml
name: ci
on:
  pull_request:
  push:
    branches: [main]

permissions:
  contents: read

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: "3.12", cache: pip }
      - run: pip install -r requirements-dev.txt
      - run: python -m pytest -q
```

</details>

## Make it your own

Follow this checklist to turn the project into your own, not a copy of mine:

1. **Fork or copy.** Click *Fork* on GitHub (or `git clone` then delete `.git` and run `git init`) so history starts clean.
2. **Rename identifiers.** Search for the project's resource and package names and replace them with yours: `git grep -n "<old-name>"`.
3. **Swap the inputs.** Replace sample data and config values with your own sources, keeping the data shapes the tests expect.
4. **Change one behaviour at a time.** Write or edit a test first, watch it fail, change the code until it passes.
5. **Keep the tests green.** They are your safety net when you change thresholds, schemas or rules.
6. **Update the diagram** in `docs/architecture.svg` and the notes in `docs/architecture.md` whenever the design changes, so the documentation stays true.
7. **Never commit secrets or account IDs.** Use environment variables or a secret manager; `.gitignore` already excludes common secret files.

### Design decisions you should understand before changing anything

| Challenge | Approach |
|---|---|
| Float errors | Amounts are parsed with `Decimal` into integer minor units |
| Duplicate retries | Matcher dedupes on reference before comparing |
| Bad batches | Gate returns the reasons; the pipeline moves the file to quarantine |

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `python` is not recognized | Python not on PATH | Reinstall and tick *Add python.exe to PATH*; or use `py` on Windows |
| `ModuleNotFoundError` when running tests | Virtual environment not active or dependencies not installed | Activate `.venv`, then re-run the install command |
| PowerShell: *running scripts is disabled* | Execution policy | `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` |
| `pytest` collects 0 tests | Wrong directory | Run it from the repository root, where `conftest.py` lives |

## Clean up

Leave the Python environment with `deactivate` and delete the `.venv` folder when you no longer need it.

## Further reading

- [pytest documentation](https://docs.pytest.org/)
- [GitHub Actions documentation](https://docs.github.com/actions)

- Architecture write-up for this repo: [architecture.md](architecture.md)

