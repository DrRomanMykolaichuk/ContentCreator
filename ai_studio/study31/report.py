"""Paired decisions, review coverage and outcomes, recomputed from recorded responses."""

from collections import Counter
from random import Random

from ..models import fingerprint
from ..reliability.run import load, save
from ..study27.report import budget
from ..study29.cases import LABELS
from ..study30.report import outcomes, score
from .protocol import LEAD, LIMIT, ROSTER, atoms, base, certify, config, decision
from .run import Session, execute

METHODS = ("baseline", "baseline_panel", "primary", "decision")


def contrast(rows, previous="baseline_panel", seed=3101):
    groups = Counter()
    for r in rows:
        groups[r["topic"]] += int(r["decision"] == r["truth"]) - int(
            r[previous] == r["truth"]
        )
    delta = list(groups.values())
    rng = Random(seed)
    draws = sorted(sum(rng.choices(delta, k=len(delta))) for _ in range(10000))
    return {
        "more": sum(v > 0 for v in delta),
        "same": delta.count(0),
        "less": sum(v < 0 for v in delta),
        "difference": sum(delta),
        "low": draws[249],
        "high": draws[9749],
    }


def describe_edit(a, ref, judge):
    a["parts"] = atoms(a["task"]["feedback"]) if a["votes"] else []
    for tag, name in [("primary", LEAD), ("independent", judge)]:
        a[tag] = decision(a["task"], a["votes"][name]) if name in a["votes"] else None
    a["verified"] = certify(ref, a["field"], a["text"], a.get("audit"))
    a["double_ok"] = a["primary"] == a["independent"] == "OK" and a["guard"] == "ok"


def annotate(rows, judge):
    controls = {
        r["topic"]: atoms(r["task"]["feedback"]) for r in rows if r["truth"] == "OK"
    }
    for r in rows:
        r["parts"] = atoms(r["task"]["feedback"])
        r["predictions"] = {k: r[k] for k in METHODS}
        r["position"] = None
        if r["truth"] == "FALSE":
            # The altered fact alternates by design. P02 also paraphrases the
            # other true statement. String inequality cannot locate that fact.
            position = 2 if int(r["topic"][1:]) % 2 else 1
            original = controls[r["topic"]]
            updated = atoms(r["task"]["feedback"])
            if len(updated) != 2 or original[position - 1] == updated[position - 1]:
                raise ValueError("Missing intervention")
            r["position"] = position
        r["right_field"] = (
            (r["attempts"][0]["field"] == base.field(r["truth"]))
            if r["attempts"] and r["truth"] != "OK"
            else None
        )
        for a in r["attempts"]:
            describe_edit(a, r["evidence"], judge)


def repairs(rows):
    attempts = [a for r in rows for a in r["attempts"]]
    rejected = [r for r in rows if r["route"] == "rollback"]
    return {
        **outcomes(rows),
        "sources": dict(Counter(a.get("audit", "skipped") for a in attempts)),
        "extra_veto": sum(a["double_ok"] and not a["verified"] for a in attempts),
        "accepted_fields": dict(Counter(a["field"] for a in attempts if a["passed"])),
        "stops": dict(Counter(r["attempts"][-1]["stop"] for r in rejected)),
        "early": sum(len(r["attempts"]) < LIMIT for r in rejected),
        "unused_slots": sum(LIMIT - len(r["attempts"]) for r in rejected),
    }


def changes(rows, previous):
    """Account for each transition, including newly held controls and missed defects."""
    counts = {}
    for label in LABELS:
        subset = [r for r in rows if r["truth"] == label]
        counts[label] = {
            "now_stopped": sum(
                r[previous] == "OK" and r["decision"] != "OK" for r in subset
            ),
            "now_clear": sum(
                r[previous] != "OK" and r["decision"] == "OK" for r in subset
            ),
            "now_exact": sum(
                r[previous] != label and r["decision"] == label for r in subset
            ),
            "lost_exact": sum(
                r[previous] == label and r["decision"] != label for r in subset
            ),
        }
    return counts


def summarize(data):
    rows = data["rows"]
    annotate(rows, data["fit"]["selected"])
    for r in data["challenge"]:
        r["parts"] = atoms(r["task"]["feedback"])
    return {
        "fit": data["fit"],
        "scores": {k: score(rows, k) for k in METHODS},
        "retrieved": sum(r["target"] == r["evidence"]["title"] for r in rows[::4]),
        "positions": {
            str(p): {
                k: sum(r[k] == "FALSE" and r["position"] == p for r in rows)
                for k in METHODS
            }
            for p in (1, 2)
        },
        "language": {
            lang: {
                k: sum(r["task"]["lang"] == lang and r[k] == r["truth"] for r in rows)
                for k in METHODS
            }
            for lang in ("uk", "en")
        },
        "paired": contrast(rows),
        "transitions": {k: changes(rows, k) for k in ("baseline_panel", "primary")},
        "disputes": {
            "cards": sum(bool(r["checks"]) for r in rows),
            "slots": sum(len(r["checks"]) for r in rows),
            "won": sum(r["decision"] == r["truth"] != r["primary"] for r in rows),
            "lost": sum(r["primary"] == r["truth"] != r["decision"] for r in rows),
        },
        "repairs": repairs(rows),
        "by_truth": {
            k: dict(Counter(r["route"] for r in rows if r["truth"] == k))
            for k in LABELS
        },
        "challenge": {
            r["code"]: {
                key: r.get(key)
                for key in ["before", "after", "audit", "anchor", "passed"]
            }
            for r in data["challenge"]
        },
    }


def replay(evidence):
    return reconstruct(evidence, config(), Session, execute, summarize)


def reconstruct(evidence, expected, session_type, run, metrics):
    if (
        set(evidence) != {"config", "records"}
        or evidence["config"] != expected
        or not isinstance(evidence["records"], dict)
    ):
        raise ValueError("Incomplete or incompatible study journal")
    raw = evidence["records"]
    session = session_type(records=raw)
    data = run(session)
    index = session.index
    summary = {
        "config": evidence["config"],
        "journal": fingerprint(evidence),
        **metrics(data),
        "usage": budget(index, raw),
        "assignments": len(session.links),
        "stages": {
            stage: budget([k for k in index if index[k] == stage], raw)
            for stage in dict.fromkeys(index.values())
        },
        "models": {
            name: budget([k for k in index if raw[k]["stats"]["model"] == name], raw)
            for name in ROSTER
        },
    }
    return {**data, "links": session.links, "summary": summary}


def pack(folder, rebuild=replay):
    evidence = {
        "config": load(folder / "config.json"),
        "records": {p.stem: load(p) for p in sorted((folder / "calls").glob("*.json"))},
    }
    data = rebuild(evidence)
    if data["fit"] != load(folder / "selection.json"):
        raise ValueError("Calibration changed")
    save(folder / "evidence.json", evidence)
    return data
