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
