"""Reconcile an already normalized closed batch. No network or payment actions."""
import json
import sys
from collections import Counter


def require(ok, code):
    if not ok:
        raise ValueError(code)


def label(value):
    return type(value) is str and value.strip() == value and bool(value)


def reconcile(batch):
    require(type(batch) is dict and
            set(batch) == {"batch", "currency", "opening_reserve", "events"}, "BATCH_FIELDS")
    require(label(batch["batch"]) and batch["currency"] in ("USD", "CNY", "EUR"), "BATCH_SCOPE")
    opening = batch["opening_reserve"]
    require(type(opening) is int and opening >= 0, "OPENING_RESERVE")
    events = batch["events"]
    require(type(events) is list and events, "EMPTY_BATCH")
    unique = {}
    for row in events:
        require(type(row) is dict and label(row.get("id")), "EVENT_ID")
        kind = row.get("type")
        require(kind in ("capture", "refund", "fee", "hold", "release", "bank"), "EVENT_TYPE")
        fields = {"id", "amount", "type"}
        if kind in ("capture", "refund"):
            fields.add("order")
            require(label(row.get("order")), "ORDER_ID")
        require(set(row) == fields, "EVENT_FIELDS")
        amount = row["amount"]
        require(type(amount) is int and amount >= (0 if kind == "bank" else 1), "AMOUNT")
        require(unique.setdefault(row["id"], row) == row, "ID_CONFLICT")

    totals, captures, refunds = Counter(), Counter(), Counter()
    for row in unique.values():
        kind = row["type"]
        totals[kind] += row["amount"]
        if kind in ("capture", "refund"):
            ledger = captures if kind == "capture" else refunds
            ledger[row["order"]] += row["amount"]
    require(set(refunds) <= set(captures), "MISSING_CAPTURE")
    require(all(amount <= captures[order] for order, amount in refunds.items()), "OVER_REFUND")
    closing = opening + totals["hold"] - totals["release"]
    require(closing >= 0, "RESERVE_UNDERFLOW")
    expected = totals["capture"] - totals["refund"] - totals["fee"] + opening - closing
    require(expected >= 0, "DEBIT_OUT_OF_SCOPE")
    observed = totals.get("bank")
    gap = None if observed is None else observed - expected
    status = ("NO_BANK_EVIDENCE" if gap is None else "MATCH" if gap == 0
              else "SHORT" if gap < 0 else "SURPLUS")
    return dict(batch=batch["batch"], currency=batch["currency"], status=status,
                replays=len(events) - len(unique), closing_reserve=closing,
                expected=expected, observed=observed, gap=gap,
                totals={k: totals[k] for k in ("capture", "refund", "fee", "hold", "release")})


if __name__ == "__main__":
    try:
        print(json.dumps(reconcile(json.load(sys.stdin)), indent=2))
    except ValueError as err:
        print(json.dumps({"status": "HOLD", "reason": str(err)}))
        sys.exit(2)
