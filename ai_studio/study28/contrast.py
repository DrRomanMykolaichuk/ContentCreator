"""Exploratory paired contrasts. Resample tasks with all four versions together."""

import argparse
import csv
from collections import Counter, defaultdict
from itertools import product
from pathlib import Path
from random import Random

from .cases import LABELS, samples
from .protocol import NAMES


def compare(rows):
    expected = {r["code"]: (r["topic"], r["truth"]) for r in samples()}
    scores = defaultdict(Counter)
    for row in rows:
        topic, target = row["topic"], row["expected"]
        if expected.pop(row["code"], None) != (topic, target):
            raise ValueError("Incorrect, duplicate or foreign case")
        for name in NAMES:
            actual = row[name + "_verdict"]
            if actual not in (*LABELS, "UNSURE"):
                raise ValueError("Unknown verdict")
            scores[topic][name] += actual == target
    if expected:
        raise ValueError("Incomplete audit")
    topics = sorted(scores)
    results = []
    for older, added in product(NAMES[:2], NAMES[2:]):
        # The seed is reset so that all four contrasts use the same draws.
        rng = Random(280)
        delta = [scores[t][added] - scores[t][older] for t in topics]
        draws = sorted(sum(rng.choices(delta, k=30)) for _ in range(10000))
        results.append(
            {
                "reference": older,
                "compared": added,
                "more": sum(d > 0 for d in delta),
                "same": delta.count(0),
                "fewer": sum(d < 0 for d in delta),
                "difference": sum(delta),
                "low": draws[249],
                "high": draws[9749],
            }
        )
    return results


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("audit", type=Path)
    with cli.parse_args().audit.open(encoding="utf-8-sig", newline="") as f:
        for result in compare(csv.DictReader(f)):
            print(result)
