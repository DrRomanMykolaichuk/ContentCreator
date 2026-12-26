"""Compare fixed inputs without counting teacher referrals as approvals."""

import copy
from collections import Counter

from .. import models
from ..decisions import route
from ..numeric import apply_verified, calculations, checks
from ..reliability.kit import build
from ..reliability.run import save
from ..study22 import samples
from ..study23.report import paired_interval, replay, replay_data


def action(job, row):
    """Decide from the submission alone. Neither mutation labels nor reference keys enter."""
    blocked = row["blocked"]
    graded = [
        (i, l["blocks"][0])
        for i, l in enumerate(job["course"]["lessons"], 1)
        if l["mode"] == "score"
    ]
    proof = {p["lesson"]: p["expected"] for p in calculations(job) if p["block"] == 1}
    disputed = [
        (i, block["key"])
        for (i, block), choice in zip(graded, row["choice"], strict=True)
        if choice != block["key"]
    ]
    if bool(disputed) != blocked["blind"]:
        raise ValueError("Blind decision mismatch")
    return route(
        blocked=blocked["rules"],
        insufficient="UNCERTAIN" in row["codes"].values() or "unclear" in row["choice"],
        objection=blocked["critics"],
        disputed=bool(disputed),
        proven=all(proof.get(i) == key for i, key in disputed),
    )


def organize(result):
    by_key = {(r["topic"], r["condition"]): r for r in result["rows"]}
    if len(by_key) != len(result["rows"]) or len(by_key) != 120:
        raise ValueError("Incomplete series")
    for topic, condition, job, _ in samples():
        r = by_key[topic, condition]
        r["route"] = action(job, r)
        if r["recheck"] is not None:
            if apply_verified(job["course"], list(checks(job))) != 1:
                raise ValueError("Unexpected correction")
            r["recheck"]["route"] = action(job, r["recheck"])
            if (r["recheck"]["route"] == "review") != r["eligible"]:
                raise ValueError("Recheck decision mismatch")
        elif (r["route"] == "review") != r["eligible"]:
            raise ValueError("Initial decision mismatch")
    return by_key


def counts(rows):
    c = Counter(r["route"] for r in rows)
    return {k: c[k] for k in ("fix", "clarify", "inspect", "confirm", "review")}


def summarize(result):
    s = result["summary"]
    rows = result["rows"]
    clean = [x for x in rows if x["condition"] == "clean"]
    mutants = [x for x in rows if x["condition"] != "clean"]
    return dict(
        reviewer=s["reviewer"],
        initial=s["initial"],
        outcomes=s["outcomes"],
        pending=s["pending"],
        exact=s["exact_proposals"],
        families=s["by_family"],
        invalid_pass=s["invalid_pass"],
        matched=s["matched_model_transitions"],
        varied=sum(r["varied"] for r in s["repeatability"].values()),
        groups=sum(r["groups"] for r in s["repeatability"].values()),
        controls=counts(clean),
        defective=counts(mutants),
        candidates=counts(x["recheck"] for x in mutants),
    )


def contrast(a, b, *, rechecks):
    """Resample topics within family. Three rechecks on a topic are dependent."""
    groups = {}
    pairs = Counter()
    for key in sorted(a):
        if (key[1] != "clean") != rechecks:
            continue
        first, second = a[key]["eligible"], b[key]["eligible"]
        pairs[
            "both"
            if first and second
            else "lost"
            if first
            else "gained"
            if second
            else "neither"
        ] += 1
        groups.setdefault(key[0], []).append(int(second) - int(first))
    delta = paired_interval([sum(v) / len(v) for v in groups.values()])
    return dict(
        interval=delta, **{k: pairs[k] for k in ("both", "lost", "gained", "neither")}
    )


def compare(baseline, candidate):
    """Both arguments must be independently replayed first."""
    base, new = copy.deepcopy(baseline), copy.deepcopy(candidate)
    left, right = base["config"], new["config"]
    for key in ("protocol", "sampling", "inputs"):
        if left[key] != right[key]:
            raise ValueError("Unmatched " + key)
    models.assert_pair(left["reviewer"], right["reviewer"])
    a, b = organize(base), organize(new)
    if set(a) != set(b):
        raise ValueError("Unmatched versions")
    for key in a:
        if (
            a[key]["proposed"] != b[key]["proposed"]
            or a[key]["blocked"]["rules"] != b[key]["blocked"]["rules"]
        ):
            raise ValueError("Different rule or correction")
    new["paired24"] = dict(
        baseline=summarize(base),
        candidate=summarize(new),
        controls=contrast(a, b, rechecks=False),
        candidates=contrast(a, b, rechecks=True),
    )
    for key, row in b.items():
        old = a[key]
        row["baseline"] = {
            k: old[k]
            for k in (
                "blocked",
                "codes",
                "choice",
                "decision",
                "route",
                "recheck",
            )
        }
    return new


def compare_logs(old, new):
    return compare(replay_data(old), replay_data(new))


def write_comparison(baseline, candidate, folder):
    result = compare(replay(baseline), replay(candidate))
    folder.mkdir(parents=True, exist_ok=True)
    save(folder / "comparison.json", result["paired24"])
    archive = folder / "Readers-24.zip"
    build(result, archive, samples=list(samples()))
    return archive
