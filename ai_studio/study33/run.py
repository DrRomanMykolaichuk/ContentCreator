"""Same path for the CLI, live single-card review and offline reconstruction."""
from ..study29.cases import bank
from ..study30.run import votes
from ..study32 import run as legacy
from .protocol import (
    AUTHOR, LEAD, ROLES, ROSTER, SPECIALISTS, VERSION, assessment, base, config,
    decide, eligible_cases, finish, old, plan, prior, select, specialist, whole_card,
)


class Session(legacy.Session):
    version = VERSION
    shared = (*legacy.Session.shared, "qualify", "referee")
    configuration = staticmethod(config)


def calibrate(session):
    _, training = bank("calibration")
    for p in (*reversed(base.ARBITERS), AUTHOR):
        name = p["model"]
        for r in training:
            if p in base.ARBITERS:
                r.setdefault("votes", {})[name] = votes(session, p, "calibrate", r, r["task"])
            if p in SPECIALISTS:
                r.setdefault("blind", {})[name] = {
                    role: session.ask(p, "qualify", r, role,
                                      specialist(role, r["task"], r["evidence"]))
                    for role in ROLES if eligible_cases(role, r)
                }
    fit = {**base.fit(training), "specialists": select(training)}
    session.freeze("selection", fit)
    session.progress("calibration")
    return training, fit


def check_fit(fit, cfg):
    judge = fit["selected"]
    if not judge or judge != cfg["baseline"] or judge != cfg["reference30"]:
        raise ValueError("Потрібен спільний кваліфікований рецензент для 3.0–3.3.")
    names = {LEAD, judge}
    refs = {v["model"] for v in fit["specialists"].values()}
    if (set(fit["specialists"]) != set(ROLES)
            or not refs <= {p["model"] for p in SPECIALISTS}
            or not refs.isdisjoint(names)
            or len({ROSTER[k]["weights"] for k in names | refs | {AUTHOR["model"]}})
            != len(names | refs | {AUTHOR["model"]})):
        raise ValueError("Conflicting reviewer weights")
    return judge


def assess(session, rows, fit, cfg):
    judge = check_fit(fit, cfg)
    legacy.assess(session, rows, judge, cfg["baseline"], cfg["reference30"])
    for r in rows:
        r["panel32"] = r.pop("decision")
        r["audit33"] = plan(r["task"], r["evidence"], r["whole"][LEAD],
                            r["whole"][judge], r["review"]["topic"], r["review"]["pair"])
    for p in SPECIALISTS:
        for r in rows:
            audit = r["audit33"]
            for role in audit["roles"]:
                if fit["specialists"][role]["model"] == p["model"]:
                    q = specialist(role, r["task"], r["evidence"])
                    audit["referees"][role] = {
                        "model": p["model"], "value": session.ask(p, "referee", r, role, q)
                    }
    for r in rows:
        r["decision"] = decide(r["task"], r["audit33"])
    session.progress("paired")


def revise(session, rows, judge):
    if judge != base.ARBITERS[0]["model"]:
        raise ValueError("Independent revision panel unavailable")
    for i in range(1, prior.LIMIT + 1):
        batch = [r for r in rows if old.route(r) == "retry"]
        if not batch:
            break
        for r in batch:
            value = session.ask(AUTHOR, f"write{i}", r, "replacement", prior.write_query(r))
            a = old.proposal(r, value)
            a.update(shape=prior.shape(r["task"], a["text"]) if a["field"] == "distractor" else None,
                     screen={}, full={}, full_pass=None)
            r["attempts"].append(a)
        for name in (LEAD, judge):
            p = ROSTER[name]
            for r in batch:
                a = r["attempts"][-1]
                if a["guard"] in ("invalid", "multiple", "unanchored"):
                    continue
                legacy.recheck(session, p, r, a, i)
                a["full"][name] = session.ask(
                    p, f"full{i}", r, "card", whole_card(a["task"], r["evidence"])
                )
                if name == judge:
                    a["audit"] = session.ask(
                        p, f"source{i}", r, "audit",
                        old.source_query(r["task"], r["evidence"], a["field"], a["text"]),
                    )
        for r in batch:
            finish(r, judge)
        session.progress(f"round{i}")
    for r in rows:
        r["route"] = old.route(r)


def execute(session, calibration_only=False):
    cfg = config()
    training, fit = calibrate(session)
    if calibration_only:
        return fit
    judge = check_fit(fit, cfg)
    _, cases = assessment()
    if not all(r["evidence"]["unique"] for r in cases):
        raise ValueError("Ambiguous source")
    # Even on disk the outcome labels are joined only after all decisions and edits.
    rows = [{k: r[k] for k in ("code", "topic", "task", "evidence")} for r in cases]
    assess(session, rows, fit, cfg)
    revise(session, rows, judge)
    if set(session.index) != set(session.records):
        raise ValueError("Unexpected model records")
    for r, case in zip(rows, cases, strict=True):
        r.update(truth=case["truth"], target=case["target"])
    return {"rows": rows, "fit": fit, "judge": judge, "training": training}
