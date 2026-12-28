"""One isolated study card. Never write a course, a draft or a journal to disk."""

from ..reliability.run import load
from ..study27.report import budget
from ..study29.cases import retrieve
from ..study29.live import short
from ..study30.live import Live, verify
from .protocol import (
    AUTHOR,
    HERE,
    LEAD,
    ROSTER,
    assessment,
    atoms,
    base,
    config,
    probe_atoms,
)
from .report import describe_edit
from .run import initial, revise


def published():
    summary = load(HERE / "summary.json")
    if summary["config"] != config():
        raise ValueError("Змінилися завдання або профіль рецензування 3.1.")
    fit = summary["fit"]
    validate_fit(fit)
    return summary


def validate_fit(fit):
    eligible = {}
    for p in base.ARBITERS:
        n = p["model"]
        m = fit["scores"][n]
        if all(
            type(m[k]) is int and base.LIMITS[k] <= m[k] <= maximum
            for k, maximum in [("unique", 12), ("double", 12), ("claims", 36)]
        ):
            eligible[n] = 3 * (m["unique"] + m["double"]) + m["claims"]
    if fit["selected"] != max(eligible, key=eligible.get, default=None):
        raise ValueError("Невідповідність калібрування.")


def overview():
    sources, rows = assessment()
    return {
        "summary": published(),
        "sources": [r["text"] for r in sources],
        "examples": [{"code": r["code"], "task": r["task"]} for r in rows],
    }


def diagnose(card):
    t = card.model_dump(mode="json", exclude={"mode", "sources"})
    sources = [
        {"title": str(i), "text": text} for i, text in enumerate(card.sources, 1)
    ]
    ref = retrieve(card.question, sources)
    row = {"task": t, "evidence": ref}
    if card.mode == "find" or not ref["unique"]:
        return row
    row["parts"] = atoms(t["feedback"])
    profile = published()
    judge = profile["fit"]["selected"]
    baseline = profile["config"]["baseline"]
    for _, query in [*base.questions(t, ref), *probe_atoms(t, ref)]:
        short(query)
    for name in dict.fromkeys([LEAD, baseline, judge]):
        if name:
            verify(ROSTER[name])
    session = Live()
    initial(session, [row], judge, baseline)
    if card.mode == "revise":
        if row["decision"] in base.EDITABLE:
            verify(AUTHOR)
        revise(session, [row], judge)
        for a in row["attempts"]:
            describe_edit(a, ref, judge)
    return {**row, "selected": judge, "usage": budget(session.records, session.records)}
