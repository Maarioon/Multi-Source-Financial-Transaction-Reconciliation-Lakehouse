# Hands-on walkthrough: reconcile two financial systems that never quite agree

Finance teams spend days matching a payment processor's settlement file against the company's ledger. The two sources use different formats (decimal strings versus integers), different time zones, different casing and spacing, and one of them contains duplicates from retries. This project automates it in three stages, each a small tested function: **normalise** (`recon/normalize.py`), **quality gate** (`recon/quality.py`) and **reconcile** (`recon/match.py`).

Time: about 60 minutes. Python 3.11+ only.

---

## The pipeline

```
settlement file --\                                      /-> MATCHED
                   > normalise -> quality gate -> reconcile -> AMOUNT_MISMATCH
ledger export  ---/                                      \-> MISSING_IN_SETTLEMENT / MISSING_IN_LEDGER
```

---

## Step 1. Tests

```powershell
git clone https://github.com/Maarioon/Multi-Source-Financial-Transaction-Reconciliation-Lakehouse.git
cd Multi-Source-Financial-Transaction-Reconciliation-Lakehouse
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
pytest -q
```

## Step 2. Normalise (`recon/normalize.py`)

**Money as integers.** Floating point cannot represent most decimal amounts exactly. Real output:

```text
0.1 + 0.2 in Python floats  = 0.30000000000000004
to_minor("0.1") + to_minor("0.2") = 30         (integer cents, exact)
to_minor("1,234.565")       = 123457           (commas stripped, rounded half up)
to_minor(10)                = 1000
to_minor("2.675")           = 268              (round half up, whereas Python's round(2.675, 2) gives 2.67)
```

`to_minor` uses `Decimal` with **ROUND_HALF_UP** (what accountants expect), converts to *minor units* (cents), and returns an `int`. If a currency has no minor unit (yen) or three (dinar), pass a different `exponent`.

**Timestamps in UTC.** `to_utc(ts, offset_hours)` converts to `YYYY-MM-DDTHH:MM:SSZ`. A timestamp that already carries an offset or `Z` keeps it; a *naive* one (no zone) is assumed to be in the source's local offset:

```text
to_utc("2026-01-01T10:00:00", 2)           -> 2026-01-01T08:00:00Z   (source is UTC+2)
to_utc("2026-01-01T10:00:00+05:30")        -> 2026-01-01T04:30:00Z
to_utc("2026-01-01T10:00:00Z")             -> 2026-01-01T10:00:00Z
```

**One shape.** `normalise(rec, source_tz)` returns `{ref, amount, currency, ts}` with the reference trimmed and upper-cased and the currency upper-cased:

```python
normalise({"ref": " ab1 ", "amount": "5.50", "currency": "usd", "ts": "2026-01-01T00:00:00Z"})
# {'ref': 'AB1', 'amount': 550, 'currency': 'USD', 'ts': '2026-01-01T00:00:00Z'}
```

## Step 3. Gate the batch before you trust it (`recon/quality.py`)

`gate(rows, ...)` returns a list of **reasons to reject** (empty means pass):

- row count below the minimum,
- null or empty values in required columns,
- duplicate `ref`s,
- stale data (latest timestamp too old compared with `max_age_s`).

Real outputs:

```text
one clean row                         -> []
two rows, null amount, empty currency, repeated ref, min_rows=5
   -> ['row count 2 below minimum 5', '1 null values in amount',
       '1 null values in currency', '1 duplicate refs']
latest_ts=100, now=1000, max_age=60   -> ['data is stale']
```

A pipeline that reconciles an **empty or half-loaded** file reports "everything missing" and creates a panic; the gate stops that at the door.

## Step 4. Reconcile (`recon/match.py`)

`reconcile(settlement, ledger, fee_tolerance=0)` indexes each side by `ref` (duplicates from retries collapse to one) and classifies every reference found on either side:

| Class | Meaning |
|---|---|
| `MATCHED` | In both, same currency, amounts within `fee_tolerance` (minor units) |
| `AMOUNT_MISMATCH` | In both, but the amount or the currency differs |
| `MISSING_IN_SETTLEMENT` | In the ledger only |
| `MISSING_IN_LEDGER` | In the settlement only |

Real run: settlement `A(100) A(100) B(200) C(300)`, ledger `A(100) B(250) D(400)`:

```text
{'MATCHED': ['A'], 'AMOUNT_MISMATCH': ['B'],
 'MISSING_IN_SETTLEMENT': ['D'], 'MISSING_IN_LEDGER': ['C']}
```

The duplicate `A` did not double count. Tolerance and currency rules: a 3-cent difference with `fee_tolerance=5` is `MATCHED`; the same amount in `EUR` versus `USD` is an `AMOUNT_MISMATCH` however close the numbers are.

Honest limits: this collapses duplicates **silently** (last record wins), so a real duplicate with a *different* amount is hidden; consider flagging it (exercise 2). It also matches on `ref` only: real systems often need fuzzy matching on amount and date when references are missing.

## Step 5. Run it on your own files

```python
import csv
from recon.normalize import normalise
from recon.quality import gate
from recon.match import reconcile

settle = [normalise(r, source_tz=0) for r in csv.DictReader(open("settlement.csv"))]
ledger = [normalise(r, source_tz=2) for r in csv.DictReader(open("ledger.csv"))]
for name, rows in (("settlement", settle), ("ledger", ledger)):
    problems = gate(rows, min_rows=1)
    assert not problems, (name, problems)
print(reconcile(settle, ledger, fee_tolerance=1))
```

Columns needed in each CSV: `ref`, `amount`, `currency`, `ts`.

## Step 6. The lakehouse layout

Land each file untouched in a **bronze** folder (`s3://.../bronze/settlement/dt=2026-01-01/`), write normalised rows to **silver** (Parquet), and write each day's reconciliation result plus exceptions to **gold**, with the input file hash, so any figure can be traced back to its source file during an audit.

## Exercises

1. Report duplicate refs with *differing* amounts as their own class (`DUPLICATE_CONFLICT`).
2. Add date proximity to the match (same ref but more than 3 days apart is suspicious).
3. Add partial settlements (several settlement lines to one ledger entry; sum them before comparing).
4. Output a CSV of exceptions with a reason column.
5. Add currency-specific `exponent` handling (`JPY` 0, `KWD` 3).

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Everything is `AMOUNT_MISMATCH` by 100x | One side in major units, one in minor | Normalise both with `to_minor` |
| Times off by hours | Wrong `source_tz` for naive timestamps | Set the correct offset per source |
| Gate rejects good files | Required column named differently | Map column names before `normalise` |
