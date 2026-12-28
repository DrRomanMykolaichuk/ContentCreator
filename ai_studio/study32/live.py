"""A read-only short exercise. No storage or lookup of test labels."""

from ..reliability.run import load
from ..study27.report import budget
from ..study29.cases import retrieve
from ..study29.live import short
from ..study30.live import Live, verify
from ..study31.live import validate_fit
from .protocol import (
    AUTHOR,
    HERE,
    LEAD,
    ROSTER,
    assessment,
    base,
    config,
    context,
    old,
    same,
    topic,
)
from .report import annotate
from .run import assess, revise


def published():
    s = load(HERE / "summary.json")
    if s["config"] != config():
        raise ValueError("Невідповідність профілю 3.2.")
    validate_fit(s["fit"])
    selected = s["fit"]["selected"]
    if s["judge"] != (selected if selected == s["config"]["baseline"] else None):
        raise ValueError("Невідповідність арбітра.")
    return s


def overview():
    sources, rows = assessment()
    return {
        "summary": published(),
        "sources": [x["text"] for x in sources],
        "examples": [{"code": r["code"], "task": r["task"]} for r in rows],
    }


def diagnose(card):
    t = card.model_dump(mode="json", exclude={"mode", "sources"})
    e = retrieve(
        card.question,
        [{"title": str(i), "text": s} for i, s in enumerate(card.sources, 1)],
    )
    r = {"task": t, "evidence": e}
    if card.mode == "find" or not e["unique"]:
        return r
    s = published()
    judge, cfg = s["judge"], s["config"]
    short(topic(t, e))
    short(same(t, e))
    for _, q in base.questions(t, e):
        short(q)
    for part in old.atoms(t["feedback"]):
        short(context(t, e, part))
    for name in dict.fromkeys([LEAD, cfg["baseline"], cfg["reference30"]]):
        verify(ROSTER[name])
    session = Live()
    assess(session, [r], judge, cfg["baseline"], cfg["reference30"])
    if card.mode == "revise":
        if r["decision"] in base.EDITABLE:
            verify(AUTHOR)
        revise(session, [r], judge)
    annotate(r, judge)
    return {**r, "selected": judge, "usage": budget(session.records, session.records)}
