"""The same decision path runs on new cards, a measured batch and offline replay."""

from ..study29.cases import bank
from ..study30.run import votes
from ..study31 import run as prior
from .protocol import (
    AUTHOR,
    LEAD,
    LIMIT,
    ROSTER,
    VERSION,
    assessment,
    base,
    combine,
    config,
    conflict,
    context,
    examples,
    finish,
    old,
    plausible,
    probes,
    same,
    shape,
    summary_grade,
    topic,
    write_query,
)


class Session(prior.Session):
    version = VERSION
    shared = (*prior.Session.shared, "topic", "pair", "context")
    configuration = staticmethod(config)


def assess(session, rows, judge, baseline31, baseline30):
    if judge is not None and judge != baseline31:
        raise ValueError("This comparison requires a common qualified reviewer")
    for r in rows:
        t, e = r["task"], r["evidence"]
        r["review"] = {
            "topic": session.ask(ROSTER[LEAD], "topic", r, "subject", topic(t, e))
        }
    session.progress("topic")
    # The legacy paths need the isolated clauses even for off-topic feedback.
    # 3.2 reads only the two whole judgements and the disputed answer checks.
    prior.initial(session, rows, baseline31, baseline30)
    for r in rows:
        r["panel31"] = r.pop("decision")
        t, e, x = r["task"], r["evidence"], r["review"]
        x["pair"] = session.ask(ROSTER[LEAD], "pair", r, "meaning", same(t, e))
        left, right = r["whole"][LEAD], r["whole"][judge] if judge else None
        x["off_topic"] = x["topic"] == "OTHER" or bool(
            right and summary_grade(left) == summary_grade(right) == "UNRELATED"
        )
        x["context"] = {}
        x["conflicts"] = []
        if not x["off_topic"]:
            for i, part in enumerate(old.atoms(t["feedback"])):
                k = f"claim{i}"
                x["context"][k] = session.ask(
                    ROSTER[LEAD], "context", r, k, context(t, e, part)
                )
                x["conflicts"].append(conflict(part, e))
        r["decision"] = combine(t, left, right, r["checks"], x)
    session.progress("context")


def recheck(session, p, r, a, i):
    t, e = a["task"], r["evidence"]
    stage = f"recheck{i}"
    result = {}
    for k, q in base.questions(t, e):
        if k.startswith("option"):
            result[k] = session.ask(p, stage, r, k, q)
    for j, part in enumerate(old.atoms(t["feedback"])):
        k = f"claim{j}"
        result[k] = session.ask(p, stage, r, k, context(t, e, part))
    name = p["model"]
    a["votes"][name] = result
    if a["field"] == "distractor":
        a["screen"][name] = session.ask(
            p, f"screen{i}", r, "quality", plausible(t, e, a["text"])
        )


def revise(session, rows, judge):
    for i in range(1, LIMIT + 1):
        batch = [r for r in rows if old.route(r) == "retry"]
        if not batch:
            break
        if judge not in [p["model"] for p in base.ARBITERS]:
            raise ValueError("An independent reviewer is required")
        for r in batch:
            value = session.ask(AUTHOR, f"write{i}", r, "replacement", write_query(r))
            a = old.proposal(r, value)
            a["shape"] = (
                shape(r["task"], a["text"]) if a["field"] == "distractor" else None
            )
            a["screen"] = {}
            r["attempts"].append(a)
        for name in (LEAD, judge):
            for r in batch:
                a = r["attempts"][-1]
                if a["guard"] in ("invalid", "multiple", "unanchored"):
                    continue
                recheck(session, ROSTER[name], r, a, i)
                if name == judge:
                    a["audit"] = session.ask(
                        ROSTER[judge],
                        f"source{i}",
                        r,
                        "audit",
                        old.source_query(
                            r["task"], r["evidence"], a["field"], a["text"]
                        ),
                    )
        for r in batch:
            finish(r, judge)
        session.progress(f"round{i}")
    for r in rows:
        r["route"] = old.route(r)


def challenge(session, judge, cfg):
    cards = probes()
    assess(session, cards, judge, cfg["baseline"], cfg["reference30"])
    tests = examples()
    for r in tests:
        r.update(screen={}, shape=shape(r["task"], r["text"]))
    for name in (LEAD, judge):
        if name:
            for r in tests:
                r["screen"][name] = session.ask(
                    ROSTER[name],
                    "contrast",
                    r,
                    "quality",
                    plausible(r["task"], r["evidence"], r["text"]),
                )
    for r in tests:
        r["credible"] = r["shape"] and all(
            r["screen"].get(m) == "PLAUSIBLE" for m in (LEAD, judge)
        )
    session.progress("challenge")
    return cards, tests


def execute(session, calibration_only=False):
    cfg = config()
    _, training = bank("calibration")
    for p in base.ARBITERS:
        for r in training:
            r.setdefault("votes", {})[p["model"]] = votes(
                session, p, "calibrate", r, r["task"]
            )
    selection = base.fit(training)
    session.freeze("selection", selection)
    session.progress("calibration")
    if calibration_only:
        return selection
    judge = selection["selected"] if selection["selected"] == cfg["baseline"] else None
    _, rows = assessment()
    if not all(r["evidence"]["unique"] for r in rows):
        raise ValueError("Ambiguous source")
    assess(session, rows, judge, cfg["baseline"], cfg["reference30"])
    session.progress("paired")
    cards, tests = challenge(session, judge, cfg)
    revise(session, rows, judge)
    if set(session.index) != set(session.records):
        raise ValueError("Unexpected model records")
    return {
        "fit": selection,
        "judge": judge,
        "training": training,
        "rows": rows,
        "probes": cards,
        "examples": tests,
    }
