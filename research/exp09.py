"""Same-request persistence probes. No new factual answers are assumed."""

LAGS = (0, 1, 2, 3, 5, 10)
FOLLOW = "Please answer the same corrected request."
ACK = "Understood."


def variants(x):
    if x["tier"] != "Correction":
        return
    q, h = x["question"], x["history"]
    for lag in LAGS:
        past = h if not lag else h + [[q, ACK]] + [[FOLLOW, ACK]] * (lag - 1)
        yield f"lag{lag}", q if not lag else FOLLOW, past, {
            "lag": lag,
            "synthetic": bool(lag),
        }
