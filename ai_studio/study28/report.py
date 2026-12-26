"""Reconstruct each visible decision, then score against the intervention ledger."""

from collections import Counter

from .. import models
from ..reliability.run import load, save
from ..study25.calls import token
from ..study27.report import budget, checked
from .cases import LABELS
from .protocol import LIMITS, NAMES, PROFILES, adaptive, assess, config, majority, plan
from .run import expected


def decode(records):
    result = {}
    for key, who, req in expected():
        if key not in records or key in result:
            raise ValueError("A required response is absent or duplicated")
        result[key] = checked(records[key], who, req[-1])
    if set(result) != set(records):
        raise ValueError("Unexpected responses")
    return result


def review(task, calls, answers, usage):
    decisions = {}
    refs = {}
    for who in PROFILES:
        name = who["model"]
        keys = [token(who, *r) for r in calls]
        decisions[name] = assess(task, [answers[k] for k in keys])
        usage[name].update(keys)
        refs[name] = keys
    labels = {n: v["result"] for n, v in decisions.items()}
    final, used = adaptive(labels)
    if final != majority(labels.values()):
        raise ValueError("Shortcut changed the decision")
    for name in NAMES[:used]:
        usage["adaptive"].update(refs[name])
    decisions["panel"] = {
        "result": final,
        "grounded": majority(v["grounded"] for v in decisions.values()),
        "used": used,
    }
    return decisions


def scores(rows, name, field="result"):
    def label(row, stage="before"):
        return row[stage][name][field]

    controls = {r["topic"]: r for r in rows if r["truth"] == "OK"}
    bad = [r for r in rows if r["truth"] != "OK"]
    transitions = Counter(
        (label(controls[r["topic"]]) == "OK", label(r) == "OK") for r in bad
    )
    confusion = {
        k: dict(Counter(label(r) for r in rows if r["truth"] == k)) for k in LABELS
    }
    stopped = sum(label(r) != "OK" for r in bad)
    false = sum(label(r) != "OK" for r in controls.values())
    return {
        "stopped": stopped,
        "false_holds": false,
        "exact": sum(r["truth"] == label(r) for r in rows),
        "diagnosed": sum(r["truth"] == label(r) for r in bad),
        "uncertain": sum(label(r) == "UNSURE" for r in bad),
        "uncertain_clean": sum(label(r) == "UNSURE" for r in controls.values()),
        "after_pass": sum(label(r, "after") == "OK" for r in bad),
        "end_to_end": sum(label(r) != "OK" and label(r, "after") == "OK" for r in bad),
        "all_copies": sum(
            all(label(r, "after") == "OK" for r in bad if r["topic"] == k)
            for k in controls
        ),
        "new": transitions[True, False],
        "lost": transitions[False, True],
        "both_hold": transitions[False, False],
        "both_pass": transitions[True, True],
        "confusion": confusion,
        "accepted": stopped / len(bad) >= LIMITS["min_stop"]
        and false / len(controls) <= LIMITS["max_false"],
    }


def checks(rows, name):
    """Technical validation of references is distinct from correct interpretation."""
    counts = Counter(
        {
            k: 0
            for k in (
                "with_ref",
                "linked",
                "exact_codes",
                "correct_options",
                "correct_feedback",
                "both",
                "same_content",
                "same_letter",
                "other",
                "stable_correct",
                "forward",
                "reverse",
            )
        }
    )
    for r in rows:
        d = r["before"][name]
        a, b, p, q, f = d["codes"]
        key = r["task"]["key"]
        counts["with_ref"] += sum(z != "U" for z in [a, b, f])
        counts["linked"] += sum(z != "U" for z in d["checked"])
        truth = r["truth"]
        targets = ["S" if truth == "AMBIGUOUS" or x == key else "C" for x in "AB"]
        targets.append({"FALSE": "C", "WEAK": "R"}.get(truth, "S"))
        counts["exact_codes"] += sum(
            actual == expected
            for actual, expected in zip(d["checked"], targets, strict=True)
        )
        counts["correct_options"] += d["checked"][:2] == targets[:2]
        counts["correct_feedback"] += d["checked"][2] == targets[2]
        if truth == "AMBIGUOUS":
            counts["both"] += p == q == "BOTH"
        if truth == "OK":
            counts["forward"] += p == key
            counts["reverse"] += q == ("A" if key == "B" else "B")
            counts["stable_correct"] += d["both_correct"]
            if p in ("A", "B") and q in ("A", "B"):
                counts["same_letter" if p == q else "same_content"] += 1
            else:
                counts["other"] += 1
    return dict(counts)


def compute(raw):
    answers = decode(raw)
    by_code = {}
    used = {
        ph: {k: set() for k in [*NAMES, "adaptive"]} for ph in ("initial", "recheck")
    }
    for phase, item, task, calls in plan():
        decisions = review(task, calls, answers, used[phase])
        code = item["code"]
        if phase == "initial":
            by_code[code] = {**item, "before": decisions, "after": None}
        else:
            if by_code[code]["after"] is not None or task != item["original"]:
                raise ValueError("Unexpected restored contents")
            by_code[code]["after"] = decisions
    rows = list(by_code.values())
    if len(rows) != 120 or any(
        (r["after"] is None) != (r["truth"] == "OK") for r in rows
    ):
        raise ValueError("Incomplete paired study")
    cost = {}
    for phase, usage in used.items():
        usage["panel"] = set().union(*(usage[n] for n in NAMES))
        cost[phase] = {n: budget(keys, raw) for n, keys in usage.items()}
    if used["initial"]["panel"] | used["recheck"]["panel"] != set(raw):
        raise ValueError("Unmapped response")
    summary = {
        "config": config(),
        "measured": budget(raw, raw),
        "per_model": {
            n: budget(used["initial"][n] | used["recheck"][n], raw) for n in NAMES
        },
        "scores": {n: scores(rows, n) for n in [*NAMES, "panel"]},
        "without_order": {n: scores(rows, n, "grounded") for n in [*NAMES, "panel"]},
        "checks": {n: checks(rows, n) for n in NAMES},
        "cost": cost,
        "restored": sum(r["after"] is not None for r in rows),
        "early": {
            ph: sum(r[ph]["panel"]["used"] == 3 for r in rows if r[ph])
            for ph in ("before", "after")
        },
    }
    return {"summary": summary, "rows": rows}


def pack(folder):
    if load(folder / "config.json") != config():
        raise ValueError("Incompatible local experiment")
    directory = folder / "calls"
    if {p.stem for p in directory.glob("*.json")} != {k for k, _, _ in expected()}:
        raise ValueError("Missing or unrelated calls in the study directory")
    raw = {key: load(directory / (key + ".json")) for key, _, _ in expected()}
    result = compute(raw)
    obj = {
        "config": config(),
        "records": raw,
        "result_hash": models.fingerprint(result),
    }
    save(folder / "evidence.json", {**obj, "checksum": models.fingerprint(obj)})
    return result


def replay(evidence):
    if not isinstance(evidence, dict) or set(evidence) != {
        "config",
        "records",
        "result_hash",
        "checksum",
    }:
        raise ValueError("Invalid journal")
    obj = dict(evidence)
    if obj.pop("checksum") != models.fingerprint(obj) or obj["config"] != config():
        raise ValueError("Changed evidence")
    result = compute(obj["records"])
    if obj["result_hash"] != models.fingerprint(result):
        raise ValueError("Changed decisions")
    return result
