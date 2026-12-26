"""Recompute decisions from immutable inputs. No database or inference on replay."""

import math
from collections import Counter

from .. import models
from ..reliability.run import load, save
from ..study25.calls import token, validate
from .protocol import IDENTITIES, LIMITS, NAMES, combined, config, plan, route, rules
from .run import expected

METHODS = ("rules", *NAMES, "panel", "adaptive")


def checked(entry, who, query):
    stats = entry["stats"]
    if (
        any(type(stats[k]) is not int for k in ("input_tokens", "output_tokens"))
        or type(entry["retries"]) is not int
    ):
        raise ValueError("Bad counters")
    if type(stats["seconds"]) not in (float, int) or not math.isfinite(
        stats["seconds"]
    ):
        raise ValueError("Bad duration")
    return validate(entry, who, query)


def budget(keys, raw):
    selected = [raw[k] for k in sorted(keys)]
    return dict(
        calls=len(selected),
        retries=sum(x["retries"] for x in selected),
        seconds=round(math.fsum(x["stats"]["seconds"] for x in selected), 3),
        **{
            k: sum(x["stats"][k] for x in selected)
            for k in ("input_tokens", "output_tokens")
        },
    )


def decision(task, solve, read, answers, used):
    votes = {}
    pair = {}
    for identity in IDENTITIES:
        name = identity["model"]
        s, a = [token(identity, *req) for req in (solve, read)]
        pair[name] = (s, a)
        votes[name] = [answers[s], answers[a]]
        # Standalone audit scores use just the categorical audit, not the blind call.
        used[name].add(a)
        used["panel"].update((s, a))

    def consult(name):
        used["adaptive"].update(pair[name])
        return votes[name]

    result, stage = route(task, consult)
    return dict(
        stage=stage,
        votes=votes,
        labels={
            "rules": rules(task) or "OK",
            **{name: vote[1] for name, vote in votes.items()},
            "panel": combined(task, *votes.values()),
            "adaptive": result,
        },
    )


def score(rows, method):
    controls = {r["id"]: r for r in rows if r["truth"] == "OK"}
    bad = [r for r in rows if r["truth"] != "OK"]

    def label(r):
        return r["first"]["labels"][method]

    def held(r):
        return label(r) != "OK"

    def passed(r):
        return r["again"]["labels"][method] == "OK"

    counts = Counter()
    for row in bad:
        counts[(held(controls[row["id"]]), held(row))] += 1
    groups = {}
    for k in (
        "FALSE",
        "AMBIGUOUS",
        "WEAK",
        "meaning",
        "paraphrase",
        "duplicate",
        "bare",
        "hint",
        "generic",
    ):
        part = [r for r in bad if k in (r["truth"], r["sub"])]
        groups[k] = dict(
            n=len(part),
            stopped=sum(map(held, part)),
            exact=sum(label(r) == r["truth"] for r in part),
            unsure=sum(label(r) == "UNSURE" for r in part),
            new=sum(held(r) and not held(controls[r["id"]]) for r in part),
        )
    return dict(
        stopped=sum(map(held, bad)),
        false_holds=sum(map(held, controls.values())),
        unsure=sum(label(r) == "UNSURE" for r in bad),
        unsure_clean=sum(label(r) == "UNSURE" for r in controls.values()),
        exact=sum(label(r) == r["truth"] for r in rows),
        exact_bad=sum(label(r) == r["truth"] for r in bad),
        restored_pass=sum(map(passed, bad)),
        end_to_end=sum(held(r) and passed(r) for r in bad),
        all_three=sum(all(passed(r) for r in bad if r["id"] == t) for t in controls),
        paired=dict(
            new=counts[False, True],
            lost=counts[True, False],
            both_hold=counts[True, True],
            both_pass=counts[False, False],
        ),
        by_kind=groups,
    )


def compute(raw):
    answers = {}
    models_used = {n: set() for n in NAMES}
    for key, who, req in expected():
        if key in answers or key not in raw:
            raise ValueError("Missing or duplicate response")
        answers[key] = checked(raw[key], who, req[-1])
        models_used[who["model"]].add(key)
    if set(raw) != set(answers):
        raise ValueError("Extraneous responses")
    usage = {p: {m: set() for m in METHODS} for p in ("initial", "recheck")}
    rows = {}
    for phase, item, task, solve, read in plan():
        result = decision(task, solve, read, answers, usage[phase])
        code = item["code"]
        if phase == "initial":
            rows[code] = {**item, "first": result, "again": None}
        else:
            if task != item["baseline"] or rows[code]["again"] is not None:
                raise ValueError("Invalid restore")
            rows[code]["again"] = result
    rows = list(rows.values())
    if len(rows) != 120 or any(
        (r["truth"] != "OK") != (r["again"] is not None) for r in rows
    ):
        raise ValueError("Incomplete series")
    scores = {m: score(rows, m) for m in METHODS}
    routes = {}
    for phase, stage in (("initial", "first"), ("recheck", "again")):
        routes[phase] = dict(Counter(r[stage]["stage"] for r in rows if r[stage]))
    if usage["initial"]["panel"] | usage["recheck"]["panel"] != set(raw):
        raise ValueError("Unused records")
    cost = {
        p: {m: budget(keys, raw) for m, keys in charges.items()}
        for p, charges in usage.items()
    }
    solves = {}
    for n in NAMES:
        solves[n] = dict(
            unique=sum(
                r["first"]["votes"][n][0] == r["task"]["key"]
                for r in rows
                if r["truth"] == "OK"
            ),
            both=sum(
                r["first"]["votes"][n][0] == "BOTH"
                for r in rows
                if r["truth"] == "AMBIGUOUS"
            ),
        )
    main = scores["adaptive"]
    return dict(
        summary=dict(
            config=config(),
            scores=scores,
            cost=cost,
            measured=budget(raw, raw),
            per_model={n: budget(keys, raw) for n, keys in models_used.items()},
            routes=routes,
            blind=solves,
            restored=sum(r["again"] is not None for r in rows),
            accepted=(
                main["stopped"] / 90 >= LIMITS["min_stop"]
                and main["false_holds"] / 30 <= LIMITS["max_false"]
            ),
        ),
        rows=rows,
    )


def pack(folder, include_order=False):
    from . import order

    if load(folder / "config.json") != config():
        raise ValueError("Wrong collection")
    raw = {k: load(folder / "calls" / (k + ".json")) for k, _, _ in expected()}
    result = compute(raw)
    obj = {"config": config(), "records": raw}
    if include_order:
        obj["position"] = order.records(folder)
        result["summary"]["position"] = order.analyze(raw, obj["position"])
    obj["result_hash"] = models.fingerprint(result)
    save(folder / "evidence.json", dict(**obj, checksum=models.fingerprint(obj)))
    return result


def replay(data):
    if not isinstance(data, dict) or set(data) - {"position"} != {
        "checksum",
        "config",
        "records",
        "result_hash",
    }:
        raise ValueError("Invalid evidence format")
    obj = dict(data)
    if obj.pop("checksum") != models.fingerprint(obj) or obj["config"] != config():
        raise ValueError("Changed configuration or evidence")
    result = compute(obj["records"])
    if "position" in obj:
        from .order import analyze

        result["summary"]["position"] = analyze(obj["records"], obj["position"])
    if obj["result_hash"] != models.fingerprint(result):
        raise ValueError("Result mismatch")
    return result
