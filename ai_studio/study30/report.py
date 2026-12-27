"""Rebuild measured summaries solely from bound Ollama responses."""

from collections import Counter
from random import Random

from ..models import fingerprint
from ..reliability.run import load, save
from ..study27.report import budget
from ..study29.report import initial
from .protocol import LIMITS, MAX_ROUNDS, PROFILES, config, field
from .run import Session, execute


def paired(rows):
    changes = Counter()
    for r in rows:
        changes[r["topic"]] += int(r["decision"] == r["truth"]) - int(
            r["baseline"] == r["truth"]
        )
    values = list(changes.values())
    rng = Random(3001)
    draws = sorted(sum(rng.choices(values, k=len(values))) for _ in range(10000))
    return {
        "more": sum(x > 0 for x in values),
        "same": values.count(0),
        "less": sum(x < 0 for x in values),
        "difference": sum(values),
        "low": draws[249],
        "high": draws[9749],
    }


def score(rows, method):
    values = initial(rows, method)
    values["accepted"] = (
        values["stopped"] >= LIMITS["stop"]
        and values["false_holds"] <= LIMITS["false"]
        and values["diagnosed"] >= LIMITS["exact"]
    )
    return values


def outcomes(rows):
    edits = [r for r in rows if r["attempts"]]
    candidates = [r for r in edits if r["route"] == "candidate"]
    rounds = []
    for i in range(MAX_ROUNDS):
        active = [r for r in edits if len(r["attempts"]) > i]
        attempts = [r["attempts"][i] for r in active]
        rounds.append(
            {
                "attempts": len(active),
                "guards": dict(Counter(a["guard"] for a in attempts)),
                "checked": sum(a["primary"] is not None for a in attempts),
                "independent": sum(a["independent"] is not None for a in attempts),
                "primary_ok": sum(a["primary"] == "OK" for a in attempts),
                "independent_ok": sum(a["independent"] == "OK" for a in attempts),
                "passed": sum(a["passed"] for a in attempts),
                "reasons": dict(
                    Counter(a["reason"] for a in attempts if not a["passed"])
                ),
            }
        )
    return {
        "routes": dict(Counter(r["route"] for r in rows)),
        "edited": len(edits),
        "written": sum(len(r["attempts"]) for r in edits),
        "controls_edited": sum(r["truth"] == "OK" for r in edits),
        "right_field": sum(r["right_field"] is True for r in edits),
        "controls_advanced": sum(r["truth"] == "OK" for r in candidates),
        "advanced_right": sum(r["right_field"] is True for r in candidates),
        "advanced_wrong": sum(r["right_field"] is False for r in candidates),
        "missed": sum(r["route"] == "keep" and r["truth"] != "OK" for r in rows),
        "rounds": rounds,
    }


def replay(evidence):
    if (
        set(evidence) != {"config", "records"}
        or evidence["config"] != config()
        or not isinstance(evidence["records"], dict)
    ):
        raise ValueError("Unexpected journal or configuration")
    session = Session(records=evidence["records"])
    result = execute(session)
    rows = result["rows"]
    methods = ["baseline", "decision", "panel"]
    if result["fit"]["selected"]:
        methods.append("independent")
    for r in rows:
        # A second reviewer can block an OK without inventing a primary diagnosis.
        r["panel"] = (
            "UNSURE"
            if r["decision"] == "OK" and r["independent"] != "OK"
            else r["decision"]
        )
        r["predictions"] = {k: r[k] for k in methods}
        r["right_field"] = (
            (r["attempts"][0]["field"] == field(r["truth"]))
            if r["truth"] != "OK" and r["attempts"]
            else None
        )
    index = session.index
    records = session.records
    summary = {
        "config": evidence["config"],
        "journal": fingerprint(evidence),
        "fit": result["fit"],
        "assignments": len(session.links),
        "usage": budget(index, records),
        "stages": {
            stage: budget([k for k in index if index[k] == stage], records)
            for stage in dict.fromkeys(index.values())
        },
        "models": {
            name: budget(
                [k for k in index if records[k]["stats"]["model"] == name], records
            )
            for name in PROFILES
        },
        "retrieved": sum(r["evidence"]["title"] == r["target"] for r in rows[::4]),
        "scores": {m: score(rows, m) for m in methods},
        "languages": {
            lang: {
                m: initial([r for r in rows if r["task"]["lang"] == lang], m)[
                    "confusion"
                ]
                for m in methods
            }
            for lang in ("uk", "en")
        },
        "paired": paired(rows),
        "repairs": outcomes(rows),
        "by_truth": {
            t: outcomes([r for r in rows if r["truth"] == t])["routes"]
            for t in sorted({r["truth"] for r in rows})
        },
    }
    return {**result, "summary": summary, "links": session.links}


def pack(folder):
    evidence = {
        "config": load(folder / "config.json"),
        "records": {p.stem: load(p) for p in sorted((folder / "calls").glob("*.json"))},
    }
    result = replay(evidence)
    if result["fit"] != load(folder / "selection.json"):
        raise ValueError("Stored selection does not match calibration")
    save(folder / "evidence.json", evidence)
    return result
