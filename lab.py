"""Repeatable timeline reconstruction with missing evidence and clock offsets."""

import random, statistics
from datetime import datetime, timezone
from pathlib import Path
from itertools import combinations
from packets import capture, decode
from present import publish

ROOT = Path(__file__).resolve().parent
BASE = 1782864000
OFFSETS = {"dns": 9, "endpoint": -6, "application": 3}
STEPS = [
    ("dns", "portal"),
    ("endpoint", "browser opened"),
    ("application", "session created"),
    ("dns", "files"),
    ("application", "document opened"),
    ("endpoint", "document saved"),
]
TRUTH = [
    (BASE + 25 * i + 3 * j, source, detail)
    for i in range(10)
    for j, (source, detail) in enumerate(STEPS)
]
TITLES = {f"E{i:02}": e for i, e in enumerate(TRUTH)}
PCAP = capture([(t + OFFSETS[s], name) for t, s, name in TRUTH if s == "dns"])
# Calibration pairs are separate clock observations, outside the incident window.
ANCHORS = {
    s: [
        (BASE - 120 + i * 10, BASE - 120 + i * 10 + offset + error)
        for i, error in enumerate([0, 1, 0, -1, 25])
    ]
    for s, offset in OFFSETS.items()
}


def evidence():
    packets = iter(decode(PCAP))
    events = []
    for eid, (t, s, name) in TITLES.items():
        clock, value = next(packets) if s == "dns" else (t + OFFSETS[s], name)
        events.append(dict(id=eid, source=s, recorded=clock, detail=value))
    return events


def collect(events, loss, mode, seed):
    rng = random.Random(seed)
    keep = len(events) - round(loss * len(events))
    if mode == "Random loss":
        sample = rng.sample(events, keep)
    elif mode == "Blackout":
        start = rng.randrange(
            len(events) - keep + 1 if keep == len(events) else keep + 1
        )
        sample = events[:start] + events[start + len(events) - keep :]
    else:
        raise ValueError(mode)
    # Retransmitted log entries have the same stable source record identifier.
    sample += rng.sample(sample, min(6, len(sample)))
    rng.shuffle(sample)
    return sample


def reconstruct(events, anchors):
    offsets = {
        s: statistics.median(b - a for a, b in pairs) for s, pairs in anchors.items()
    }
    unique = {}
    for event in events:
        key = (event["source"], event["id"])
        if key in unique and unique[key] != event:
            raise ValueError("Conflicting copies of the same record")
        unique[key] = event
    timeline = [
        dict(e, estimated=e["recorded"] - offsets[e["source"]]) for e in unique.values()
    ]
    return sorted(timeline, key=lambda e: (e["estimated"], e["source"], e["id"]))


def metrics(timeline):
    # Only the evaluator is allowed to consult the reference times.
    pairs = list(combinations(timeline, 2))
    if not pairs:
        return None
    correct = sum(TITLES[a["id"]][0] < TITLES[b["id"]][0] for a, b in pairs)
    return correct / len(pairs), correct / (len(TRUTH) * (len(TRUTH) - 1) / 2)


def stamp(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%H:%M:%S")


def experiment():
    rows = []
    zero = {s: [(0, 0)] for s in OFFSETS}
    events = evidence()
    for mode in ["Random loss", "Blackout"]:
        for loss in [0, 0.1, 0.3, 0.5]:
            complete = []
            raw = []
            adjusted = []
            coverage = []
            for seed in range(30):
                sample = collect(events, loss, mode, seed)
                raw.append(metrics(reconstruct(sample, zero))[0])
                timeline = reconstruct(sample, ANCHORS)
                score, whole = metrics(timeline)
                present = {e["id"] for e in timeline}
                complete.append(
                    sum(
                        all(f"E{j:02}" in present for j in range(start, start + 6))
                        for start in range(0, 60, 6)
                    )
                )
                adjusted.append(score)
                coverage.append(whole)
                if seed == 0:
                    example = [
                        f"{stamp(e['recorded'])} → {stamp(e['estimated'])}  {e['source']} · {e['detail']}"
                        for e in timeline
                    ]
            pct = lambda values: f"{statistics.mean(values)*100:.1f}%"
            rows.append(
                [
                    mode,
                    f"{loss:.0%}",
                    str(len(timeline)) + "/60",
                    pct(raw),
                    pct(adjusted),
                    pct(coverage),
                    f"{statistics.mean(complete):.2f}/10",
                    {
                        "runs": 30,
                        "seed_zero_timeline_utc": example,
                        "raw_order_range_pct": [
                            round(min(raw) * 100, 2),
                            round(max(raw) * 100, 2),
                        ],
                        "removed_duplicates": len(sample) - len(timeline),
                    },
                ]
            )
    return dict(
        title="BlackBox DFIR",
        tag="02 · Timeline reconstruction",
        accent="#3253a4",
        question="Can a perfectly ordered timeline still be incomplete?",
        intro="Compare random record loss with a continuous blackout. Each row averages 30 seeded runs. Select a row for the raw and corrected UTC timeline from seed zero.",
        metrics=[
            ["Reference events", 60],
            ["Experiments", 240],
            ["DNS packets", 20],
            ["Pairs retained at 50% loss", rows[-1][5]],
        ],
        headings=[
            "Condition",
            "Loss",
            "Observed",
            "Raw order",
            "Fixed order",
            "All pairs",
            "Complete sessions",
        ],
        rows=rows,
        note="Order uses surviving pairs. All pairs counts correctly ordered relationships out of the 1,770 original pairs. Unseen records are never inferred. Constant clock offsets make this an intentionally favourable calibration case.",
    )


if __name__ == "__main__":
    import json

    files = {
        "sample.pcap": PCAP,
        "observations.json": json.dumps(
            {"anchors": ANCHORS, "events": evidence()}, indent=2
        ).encode()
        + b"\n",
    }
    publish(ROOT, experiment(), files)
