"""Reconstruct all calls, then compare outcomes to the intervention ledger."""

from collections import Counter
from random import Random

from .. import models
from ..reliability.run import load, save
from ..study27.report import budget
from .cases import LABELS
from .protocol import ALL, LIMITS, NAMES, ROLES, config, consistent, decide, flags
from .run import COUNTS, Session, execute

METHODS = (*NAMES, "independent", "selected")


def predictions(row):
    outputs = {**row["readings"], "independent": row["independent"]}
    return {
        **{
            name: decide(row["task"], row["evidence"], v) for name, v in outputs.items()
        },
        "selected": row["decision"],
    }


def initial(rows, name):
    def label(r):
        return r["predictions"][name]

    controls = {r["topic"]: r for r in rows if r["truth"] == "OK"}
    bad = [r for r in rows if r["truth"] != "OK"]
    table = {
        k: dict(Counter(label(r) for r in rows if r["truth"] == k)) for k in LABELS
    }
    pair = Counter((label(controls[r["topic"]]) == "OK", label(r) == "OK") for r in bad)
    stop = sum(label(r) != "OK" for r in bad)
    false = sum(label(r) != "OK" for r in controls.values())
    return {
        "stopped": stop,
        "false_holds": false,
        "confusion": table,
        "diagnosed": sum(label(r) == r["truth"] for r in bad),
        "exact": sum(label(r) == r["truth"] for r in rows),
        "unsure": sum(label(r) == "UNSURE" for r in rows),
        "new": pair[True, False],
        "lost": pair[False, True],
        "both_pass": pair[True, True],
        "both_hold": pair[False, False],
        "accepted": stop / len(bad) >= LIMITS["min_stop"]
        and false / len(controls) <= LIMITS["max_false"],
    }


def contrast(rows, baseline):
    # Resample intact topics only. Four variants share the same question.
    delta = Counter()
    for r in rows:
        v = r["predictions"]
        delta[r["topic"]] += int(v["selected"] == r["truth"]) - int(
            v[baseline] == r["truth"]
        )
    changes = list(delta.values())
    rng = Random(2903)
    sample = sorted(sum(rng.choices(changes, k=len(changes))) for _ in range(10000))
    return {
        "more": sum(d > 0 for d in changes),
        "same": changes.count(0),
        "fewer": sum(d < 0 for d in changes),
        "difference": sum(changes),
        "low": sample[249],
        "high": sample[9749],
    }


def revision(rows):
    candidates = [r for r in rows if r["result"]["route"] == "candidate"]
    changed = [r for r in rows if r["truth"] != "OK"]
    return {
        "total": len(rows),
        "fields": dict(Counter(r["edit"]["field"] for r in rows)),
        "guards": dict(Counter(r["result"]["guard"] for r in rows)),
        "routes": dict(Counter(r["result"]["route"] for r in rows)),
        "primary": sum(r["result"]["primary"] == "OK" for r in rows),
        "independent": sum(r["result"]["independent"] == "OK" for r in rows),
        "stable": sum(r["result"]["stable"] for r in rows),
        "passed": sum(r["result"]["passed"] for r in rows),
        "targeted": sum(r["right_field"] for r in changed),
        "candidates": len(candidates),
        "candidate_targeted": sum(r["right_field"] for r in candidates),
        "candidate_control": sum(r["truth"] == "OK" for r in candidates),
        "candidate_wrong_field": sum(
            r["truth"] != "OK" and not r["right_field"] for r in candidates
        ),
        "candidate_exact": sum(r["truth"] == r["decision"] for r in candidates),
    }


def roles(rows):
    result = {}
    for role, label in ROLES.items():
        positives = [r for r in rows if r["truth"] == label]
        negatives = [r for r in rows if r["truth"] != label]
        result[role] = {}
        for name in METHODS:

            def detected(row, field=name, kind=role):
                votes = {
                    "selected": row["before"],
                    "independent": row["independent"],
                    **row["readings"],
                }
                return flags(votes[field])[kind]

            tp = sum(detected(r) for r in positives)
            tn = sum(not detected(r) for r in negatives)
            result[role][name] = {"tp": tp, "tn": tn, "points": 3 * tp + tn}
    return result


def diagnostics(rows):
    """Descriptive checks after collection. Never feed back into decisions."""
    controls = {r["topic"]: r for r in rows if r["truth"] == "OK"}
    subsets = {
        "all": rows,
        "control": list(controls.values()),
        "field": [r for r in rows if r["right_field"]],
        "other": [r for r in rows if r["truth"] != "OK" and not r["right_field"]],
    }
    stages = {}
    for label, items in subsets.items():
        concrete = [r for r in items if r["decision"] in ROLES.values()]
        valid = [r for r in concrete if r["result"]["guard"] == "ok"]
        primary = [r for r in valid if r["result"]["primary"] == "OK"]
        second = [r for r in primary if r["result"]["independent"] == "OK"]
        final = [r for r in second if r["result"]["stable"]]
        if final != [r for r in items if r["result"]["route"] == "candidate"]:
            raise ValueError("Inconsistent candidate count")
        stages[label] = [
            len(v) for v in (items, concrete, valid, primary, second, final)
        ]
    return {
        "stages": stages,
        "unchanged": sum(r["task"] == r["changed"] for r in rows),
        "verbatim_control": sum(
            r["truth"] != "OK" and r["changed"] == controls[r["topic"]]["task"]
            for r in rows
        ),
        "over_12_words": sum(len(r["edit"]["text"].split()) > 12 for r in rows),
        "both_controls": sum(
            r["independent"]["forward"] == r["independent"]["reverse"] == "BOTH"
            for r in controls.values()
        ),
        "both_revisions": sum(
            r["second"]["forward"] == r["second"]["reverse"] == "BOTH" for r in rows
        ),
    }


def compute(records):
    session = Session(records=records)
    run = execute(session)
    rows = run["rows"]
    clean = [r for r in rows if r["truth"] == "OK"]
    for r in rows:
        r["predictions"] = predictions(r)
        r["right_field"] = r["truth"] != "OK" and r["edit"]["field"] == (
            "distractor" if r["truth"] == "AMBIGUOUS" else "feedback"
        )
    by_model = {
        p["model"]: budget(
            [k for k in records if records[k]["stats"]["model"] == p["model"]], records
        )
        for p in ALL
    }
    by_stage = {
        s: budget([k for k, v in session.keys.items() if v == s], records)
        for s in COUNTS
    }
    summary = {
        "config": config(),
        "fit": run["fit"],
        "retrieval": {
            phase: sum(
                r["evidence"]["unique"] and r["evidence"]["title"] == r["target"]
                for r in items
                if r["truth"] == "OK"
            )
            for phase, items in [("calibration", run["training"]), ("assessment", rows)]
        },
        "measured": budget(records, records),
        "per_model": by_model,
        "cost": by_stage,
        "scores": {name: initial(rows, name) for name in METHODS},
        "roles": roles(rows),
        "diagnostics": diagnostics(rows),
        "contrast": {name: contrast(rows, name) for name in METHODS[:-1]},
        "order": {
            "controls": sum(consistent(r["task"], r["independent"]) for r in clean),
            "both": sum(
                r["independent"]["forward"] == r["independent"]["reverse"] == "BOTH"
                for r in rows
                if r["truth"] == "AMBIGUOUS"
            ),
        },
        "revisions": {
            k: revision([r for r in rows if r["truth"] == k]) for k in LABELS
        },
        "changed": revision([r for r in rows if r["truth"] != "OK"]),
        "all": revision(rows),
    }
    return {"summary": summary, "rows": rows, "training": run["training"]}


def pack(folder):
    if load(folder / "config.json") != config():
        raise ValueError("Wrong experiment")
    files = list((folder / "calls").glob("*.json"))
    if len(files) != sum(COUNTS.values()):
        raise ValueError("Missing or unrelated records")
    data = {f.stem: load(f) for f in files}
    result = compute(data)
    if result["summary"]["fit"] != load(folder / "selection.json"):
        raise ValueError("Changed selection")
    log = {
        "records": data,
        "config": config(),
        "result_hash": models.fingerprint(result),
    }
    save(folder / "evidence.json", {**log, "checksum": models.fingerprint(log)})
    return result


def replay(log):
    if not isinstance(log, dict) or set(log) != {
        "records",
        "config",
        "result_hash",
        "checksum",
    }:
        raise ValueError("Invalid journal")
    body = dict(log)
    if body.pop("checksum") != models.fingerprint(body) or body["config"] != config():
        raise ValueError("Incompatible journal")
    result = compute(body["records"])
    if log["result_hash"] != models.fingerprint(result):
        raise ValueError("Changed experiment")
    return result
