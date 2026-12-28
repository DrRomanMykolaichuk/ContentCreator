"""Aggregate three paired policies and an ablation with identical responses."""

from collections import Counter

from ..study29.cases import LABELS
from ..study30.report import score
from ..study31 import report as prior
from .protocol import LEAD, combine, config, old
from .run import Session, execute

METHODS = ("baseline_panel", "panel31", "without_rules", "decision")
FAMILIES = ("arithmetic", "negation", "other")


def annotate(r, judge):
    t, x = r["task"], r["review"]
    r["parts"] = old.atoms(t["feedback"])
    r["without_rules"] = combine(
        t, r["whole"][LEAD], r["whole"].get(judge), r["checks"], {**x, "conflicts": []}
    )
    # Exploratory only, computed after the paired stage. Never feeds routing.
    r["without_pair"] = combine(
        t,
        r["whole"][LEAD],
        r["whole"].get(judge),
        r["checks"],
        {**x, "pair": "DIFFERENT"},
    )
    for a in r["attempts"]:
        prior.describe_edit(a, r["evidence"], judge)
        a["screen_veto"] = (
            a["double_ok"]
            and a["verified"]
            and not any(a["conflicts"])
            and a["credible"] is False
        )


def pair_sensitivity(rows):
    """How often did the SAME shortcut override the individual answer checks?"""
    changed = [r for r in rows if r["without_pair"] != r["decision"]]
    return {
        "changed": len(changed),
        "gained": sum(r["truth"] == r["decision"] for r in changed),
        "lost": sum(r["truth"] == r["without_pair"] for r in changed),
        "exact": sum(r["truth"] == r["without_pair"] for r in rows),
        "false_holds": sum(
            r["truth"] == "OK" and r["without_pair"] != "OK" for r in rows
        ),
        "stopped": sum(r["truth"] != "OK" and r["without_pair"] != "OK" for r in rows),
    }


def summarize(data):
    rows = data["rows"]
    prior.annotate(rows, data["judge"])
    for r in rows + data["probes"]:
        annotate(r, data["judge"])
    for r in rows:
        r["predictions"] = {k: r[k] for k in METHODS}
        r["family"] = FAMILIES[(int(r["topic"][1:]) - 1) % 15 // 5]
    attempts = [a for r in rows for a in r["attempts"]]
    distractors = [a for a in attempts if a["field"] == "distractor"]
    screened = [a for a in distractors if len(a["screen"]) == 2]
    vetoes = [a for a in screened if a["screen_veto"]]
    scores = {m: score(rows, m) for m in METHODS}
    a, b = [scores[m]["confusion"]["WEAK"] for m in ("panel31", "decision")]
    return {
        "fit": data["fit"],
        "judge": data["judge"],
        "scores": scores,
        "exploratory_without_pair": pair_sensitivity(rows),
        "retrieved": sum(r["target"] == r["evidence"]["title"] for r in rows[::4]),
        "paired": prior.contrast(rows, "panel31", 3201),
        "transitions": {k: prior.changes(rows, k) for k in METHODS[:-1]},
        "hypothesis": b.get("FALSE", 0) < a.get("FALSE", 0)
        and b.get("WEAK", 0) > a.get("WEAK", 0),
        "topics": {
            label: sum(r["review"]["off_topic"] and r["truth"] == label for r in rows)
            for label in LABELS
        },
        "flags": dict(Counter(f for r in rows for f in r["review"]["conflicts"] if f)),
        "families": {
            f: {
                m: sum(r["family"] == f and r["truth"] == r[m] == "FALSE" for r in rows)
                for m in METHODS
            }
            for f in FAMILIES
        },
        "positions": {
            str(i): {
                m: sum(r["position"] == i and r[m] == "FALSE" for r in rows)
                for m in METHODS
            }
            for i in (1, 2)
        },
        "language": {
            lang: {
                m: sum(r["task"]["lang"] == lang and r["truth"] == r[m] for r in rows)
                for m in METHODS
            }
            for lang in ("uk", "en")
        },
        "repairs": {
            **prior.repairs(rows),
            "screened": len(screened),
            "rejections": {
                m: sum(a["screen"][m] == "REJECT" for a in screened)
                for m in (LEAD, data["judge"])
                if m
            },
            "veto_length_only": sum(
                "REJECT" not in a["screen"].values() for a in vetoes
            ),
            "veto_judges_only": sum(a["shape"] for a in vetoes),
            "veto_both": sum(
                not a["shape"] and "REJECT" in a["screen"].values() for a in vetoes
            ),
            "distractors": len(distractors),
            "credible": sum(a["credible"] for a in distractors),
            "screen_veto": sum(a["screen_veto"] for a in distractors),
            "short_enough": sum(a["shape"] for a in distractors),
        },
        "by_truth": {
            k: dict(Counter(r["route"] for r in rows if r["truth"] == k))
            for k in LABELS
        },
        "probes": {r["code"]: {k: r[k] for k in METHODS} for r in data["probes"]},
        "examples": {
            r["code"]: {k: r[k] for k in ("screen", "shape", "credible")}
            for r in data["examples"]
        },
    }


def replay(evidence):
    return prior.reconstruct(evidence, config(), Session, execute, summarize)


def pack(folder):
    return prior.pack(folder, replay)
