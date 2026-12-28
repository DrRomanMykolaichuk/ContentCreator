"""Batch by model, never by label. Live mode, collection and replay use the same rules."""

from ..study29.cases import bank
from ..study30 import protocol as base
from ..study30 import run as prior
from .protocol import (
    AUTHOR,
    LEAD,
    LIMIT,
    ROSTER,
    VERSION,
    arbitrate,
    assessment,
    atoms,
    certify,
    config,
    decision,
    edit_request,
    finish,
    probe_atoms,
    proposal,
    reconsider,
    regression,
    route,
    source_query,
)


class Session(prior.Session):
    version = VERSION
    shared = ("calibrate", "initial", "parts", "resolve")
    configuration = staticmethod(config)


def inspect(session, profile, row, stage, item, original=False):
    task = item["task"]
    ref = row["evidence"]
    full = {}
    units = {}
    for slot, q in base.questions(task, ref):
        if original or slot.startswith("option"):
            value = session.ask(profile, stage, row, slot, q)
            full[slot] = value
            if slot.startswith("option"):
                units[slot] = value
    if original:
        row.setdefault("whole", {})[profile["model"]] = full
    if original and base.claims(task["feedback"]) == atoms(task["feedback"]):
        units = full.copy()
    else:
        part_stage = {"initial": "parts", "challenge": "challenge_parts"}.get(
            stage, stage
        )
        for slot, q in probe_atoms(task, ref):
            units[slot] = session.ask(profile, part_stage, row, slot, q)
    item.setdefault("votes", {})[profile["model"]] = units


def initial(session, rows, judge, baseline):
    candidates = {p["model"] for p in base.ARBITERS}
    if baseline not in candidates or (judge is not None and judge not in candidates):
        raise ValueError("Only a separate calibration candidate can arbitrate")
    for name in dict.fromkeys([LEAD, baseline, judge]):
        if name:
            for row in rows:
                inspect(session, ROSTER[name], row, "initial", row, True)
    for r in rows:
        t = r["task"]
        first = base.review(t, r["whole"][LEAD])
        old_check = base.review(t, r["whole"][baseline])
        a = r["votes"][LEAD]
        b = r["votes"][judge] if judge else None
        checks = {}
        if b:
            for slot in a:
                if a[slot] != b[slot]:
                    checks[slot] = session.ask(
                        base.PRIMARY,
                        "resolve",
                        r,
                        slot,
                        reconsider(t, r["evidence"], slot),
                    )
        r.update(
            baseline=first,
            baseline_check=old_check,
            baseline_panel="UNSURE" if first == "OK" and old_check != "OK" else first,
            primary=decision(t, a),
            independent=decision(t, b) if b else None,
            checks=checks,
            decision=arbitrate(t, a, b, checks),
            attempts=[],
        )
    session.progress("initial")


def revise(session, rows, judge):
    for i in range(1, LIMIT + 1):
        batch = [r for r in rows if route(r) == "retry"]
        if not batch:
            break
        if judge not in {p["model"] for p in base.ARBITERS}:
            raise ValueError("Review requires independent weights")
        for r in batch:
            value = session.ask(AUTHOR, f"write{i}", r, "replacement", edit_request(r))
            r["attempts"].append(proposal(r, value))
        for n in (LEAD, judge):
            for r in batch:
                a = r["attempts"][-1]
                if a["guard"] in ("invalid", "multiple", "unanchored"):
                    continue
                inspect(session, ROSTER[n], r, f"recheck{i}", a)
                if n == judge:
                    a["audit"] = session.ask(
                        ROSTER[n],
                        f"source{i}",
                        r,
                        "audit",
                        source_query(r["task"], r["evidence"], a["field"], a["text"]),
                    )
        for r in batch:
            finish(r, judge)
        session.progress(f"round{i}")
    for r in rows:
        r["route"] = route(r)


def challenge(session, judge):
    rows = regression()
    for name in (LEAD, judge):
        if not name:
            continue
        for r in rows:
            t = r["task"]
            inspect(session, ROSTER[name], r, "challenge", r, True)
            if name == judge:
                r["audit"] = session.ask(
                    ROSTER[name],
                    "challenge",
                    r,
                    "audit",
                    source_query(t, r["evidence"], "feedback", t["feedback"]),
                )
    for r in rows:
        r["before"] = {n: base.review(r["task"], v) for n, v in r["whole"].items()}
        r["after"] = {n: decision(r["task"], v) for n, v in r["votes"].items()}
        r["anchor"] = certify(
            r["evidence"], "feedback", r["task"]["feedback"], "SUPPORTED"
        )
        r["passed"] = bool(
            judge
            and all(v == "OK" for v in r["after"].values())
            and certify(r["evidence"], "feedback", r["task"]["feedback"], r["audit"])
        )
    return rows


def execute(session, calibration_only=False):
    _, train = bank("calibration")
    for p in base.ARBITERS:
        for r in train:
            r.setdefault("votes", {})[p["model"]] = prior.votes(
                session, p, "calibrate", r, r["task"]
            )
    selection = base.fit(train)
    session.freeze("selection", selection)
    session.progress("calibration")
    if calibration_only:
        return selection
    judge = selection["selected"]
    _, rows = assessment()
    if not all(r["evidence"]["unique"] for r in rows):
        raise ValueError("Ambiguous source")
    initial(session, rows, judge, config()["baseline"])
    demo = challenge(session, judge)
    session.progress("challenge")
    revise(session, rows, judge)
    if set(session.index) != set(session.records):
        raise ValueError("Unexpected model records")
    return {"fit": selection, "training": train, "rows": rows, "challenge": demo}
