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
