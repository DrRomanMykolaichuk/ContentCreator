"""Fit review safeguards using prior expert data only. No comments are returned."""

from collections import Counter

# Frozen before the 120 new reviews. Routing flags only, no participant records.
POLICY = {"double_conclusion": True, "second_blind": True}


def reference():
    """Rebuild blinded assignments, titles and keys from the published 2.5 corpus."""
    from ..models import fingerprint
    from ..reliability.kit import materials
    from ..study25.cases import samples

    old = list(samples())
    rows = [
        {"topic": t, "condition": v, "blocked": {"combined": False}, "restored": False}
        for t, v, _, _ in old
    ]
    _, data = materials({"config": {"inputs": fingerprint(old)}, "rows": rows}, old)
    return data


def assessment(panel):
    old = reference()
    if panel["version"] != "paired-v25" or panel["dataset"] != old["dataset"]:
        raise ValueError("Expected the original 2.5 holdout")
    population = {r["code"]: r for r in old["rows"]}
    missed = Counter()
    totals = Counter()
    correct = {key: Counter() for key in ("A", "B")}
    for row in panel["items"]:
        item = population.pop(row["code"], None)
        if not item or any(row[k] != item[k] for k in ("topic", "condition", "title")):
            raise ValueError("Repeated or foreign variant")
        target = {"clean": "pass", "false_feedback": "feedback"}.get(
            item["condition"], "key"
        )
        votes = [row[k]["decision"] for k in ("a", "b")]
        if row["expected"] != target or not set(votes) <= {
            "pass",
            "key",
            "feedback",
            "other",
            "unclear",
        }:
            raise ValueError("Unknown judgment")
        totals[target] += 1
        for slot, vote in zip(correct, votes, strict=True):
            correct[slot][target] += int(vote == target)
        if target != "pass" and votes == ["pass", "pass"]:
            missed[target] += 1
    if population:
        raise ValueError("Incomplete calibration")
    blind = [panel[k]["blind"] for k in ("A", "B")]
    for slot, answers in zip(correct, blind, strict=True):
        if set(answers) != set(old["answers"]) or any(
            len(pair) != 2 or any(type(a) is not int or a not in range(4) for a in pair)
            for pair in answers.values()
        ):
            raise ValueError("Incomplete blind answers")
        correct[slot]["blind"] = sum(
            a == b
            for t, pair in answers.items()
            for a, b in zip(pair, old["answers"][t], strict=True)
        )
    totals["blind"] = sum(map(len, old["answers"].values()))
    flags = {
        "double_conclusion": missed["feedback"] > 0,
        "second_blind": blind[0] != blind[1],
    }
    return {
        "correct": correct,
        "totals": totals,
        "missed": missed,
        "policy": flags,
        "compatible": flags == POLICY,
    }


def calibrate(panel):
    return assessment(panel)["policy"]
