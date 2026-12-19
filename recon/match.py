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
