from recon.match import reconcile
from recon.normalize import normalise, to_minor, to_utc
from recon.quality import gate


def test_normalisation():
    assert to_minor("1,234.565") == 123457 and to_minor(10) == 1000 and to_minor("0.1") + to_minor("0.2") == to_minor("0.3")
    assert to_utc("2026-01-01T10:00:00", 2) == "2026-01-01T08:00:00Z"
    assert normalise({"ref": " ab1 ", "amount": "5.50", "currency": "usd", "ts": "2026-01-01T00:00:00Z"}) == \
        {"ref": "AB1", "amount": 550, "currency": "USD", "ts": "2026-01-01T00:00:00Z"}


def r(ref, amt, cur="USD"):
    return {"ref": ref, "amount": amt, "currency": cur}


def test_four_classifications_and_duplicates():
    s = [r("A", 100), r("A", 100), r("B", 200), r("C", 300)]
    l = [r("A", 100), r("B", 250), r("D", 400)]
    out = reconcile(s, l)
    assert out == {"MATCHED": ["A"], "AMOUNT_MISMATCH": ["B"], "MISSING_IN_SETTLEMENT": ["D"], "MISSING_IN_LEDGER": ["C"]}


def test_fee_tolerance_and_currency():
    assert reconcile([r("A", 100)], [r("A", 103)], fee_tolerance=5)["MATCHED"] == ["A"]
    assert reconcile([r("A", 100)], [r("A", 100, "EUR")])["AMOUNT_MISMATCH"] == ["A"]


def test_quality_gate():
    good = [{"ref": "1", "amount": 1, "currency": "USD", "ts": "t"}]
    assert gate(good) == []
    bad = [{"ref": "1", "amount": None, "currency": "USD", "ts": "t"}, {"ref": "1", "amount": 2, "currency": "USD", "ts": "t"}]
    assert len(gate(bad, min_rows=5)) == 3
    assert gate(good, max_age_s=60, now=1000, latest_ts=100) == ["data is stale"]
