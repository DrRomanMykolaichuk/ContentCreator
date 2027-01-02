"""Replay the paired trial before computing or exporting any headline."""
from collections import Counter

from ..study29.cases import LABELS
from ..study29.report import initial
from ..study31 import report as stats
from .protocol import LEAD, LIMITS, ROLES, config, decide, old
from .run import Session, execute

METHODS = ("baseline_panel", "panel31", "panel32", "decision")


def score(rows, method):
    result = initial(rows, method)
    result["accepted"] = (
        result["exact"] >= LIMITS["exact"]
        and result["stopped"] >= LIMITS["stopped"]
        and result["false_holds"] <= LIMITS["false_holds"]
    )
    return result


def details(row, judge):
    row["parts"] = old.atoms(row["task"]["feedback"])
    row["predictions"] = {key: row[key] for key in METHODS}
    for a in row["attempts"]:
        stats.describe_edit(a, row["evidence"], judge)


def sensitivity(rows, role):
    """Descriptive only. Vary one recorded vote at a time after the trial."""
    correct = pivotal = pivotal_exact = 0
    possible = (("FIRST", "SECOND", "BOTH", "NEITHER") if role == "answers"
                else ("TRUE", "FALSE", "UNRELATED"))
    for r in rows:
        audit = r["audit33"]
        refs = audit["referees"]
        if role not in refs:
            continue
        if role == "answers":
            expected = ("BOTH" if r["truth"] == "AMBIGUOUS" else
                        {"A": "FIRST", "B": "SECOND"}[r["task"]["key"]])
        else:
            expected = {"WEAK": "UNRELATED", "FALSE": "FALSE"}.get(r["truth"], "TRUE")
        correct += refs[role]["value"] == expected
        for other in possible:
            changed = {**refs, role: {**refs[role], "value": other}}
            if decide(r["task"], {**audit, "referees": changed}) != r["decision"]:
                pivotal += 1
                pivotal_exact += r["decision"] == r["truth"]
                break
    return {"role_correct": correct, "pivotal": pivotal, "pivotal_exact": pivotal_exact}


def summarize(data):
    rows, fit = data["rows"], data["fit"]
    # Compute the location of each intervention and the edited field only now.
    stats.annotate(rows, data["judge"])
    for r in rows:
        r["predictions"] = {key: r[key] for key in METHODS}
    attempts = [a for r in rows for a in r["attempts"]]
    full = [a for a in attempts if a["full_pass"] is not None]
    if any(a["passed"] and not a["full_pass"] for a in attempts):
        raise ValueError("Missing independent recheck")

    def breakdown(group):
        return {m: sum(r[m] == r["truth"] for r in group) for m in METHODS}

    return {
        "fit": fit,
        "scores": {m: score(rows, m) for m in METHODS},
        "retrieved": sum(r["target"] == r["evidence"]["title"] for r in rows[::4]),
        "paired": {m: stats.contrast(rows, previous=m, seed=3301) for m in METHODS[:-1]},
        "transitions": {m: stats.changes(rows, m) for m in METHODS[:-1]},
        "language": {l: breakdown([r for r in rows if r["task"]["lang"] == l])
                     for l in ("uk", "en")},
        "by_truth": {k: breakdown([r for r in rows if r["truth"] == k]) for k in LABELS},
        "subtypes": {
            family: breakdown([r for r in rows if r["truth"] == "FALSE"
                               and (int(r["topic"][1:]) - 1) % 15 // 5 == i])
            for i, family in enumerate(("arithmetic", "negation", "other"))
        },
        "arbitration": {
            "cards": sum(bool(r["audit33"]["roles"]) for r in rows),
            "tasks": {role: sum(role in r["audit33"]["roles"] for r in rows)
                      for role in ROLES},
            "sensitivity": {role: sensitivity(rows, role) for role in ROLES},
            "relations": dict(Counter(r["audit33"]["relation"] for r in rows)),
            "conflicts": dict(Counter(c for r in rows for c in r["audit33"]["conflicts"] if c)),
        },
        "repairs": {
            **stats.repairs(rows),
            "full_checked": len(full),
            "full_failed": sum(not a["full_pass"] for a in full),
            "full_veto": sum(a["reason"] == "full card" for a in full),
            "full_votes": {m: dict(Counter(a["full"][m] for a in full))
                           for m in (LEAD, data["judge"])},
            "auto_applied": 0,
        },
    }


def replay(evidence):
    # Export only prompts regenerated from the protocol and checked against the log.
    queries = {}

    class Trace(Session):
        def ask(self, profile, stage, row, slot, query):
            value = super().ask(profile, stage, row, slot, query)
            queries[self.links[-1][-1]] = query
            return value

    data = stats.reconstruct(evidence, config(), Trace, execute, summarize)
    return {**data, "queries": queries}


def pack(folder):
    return stats.pack(folder, replay)
