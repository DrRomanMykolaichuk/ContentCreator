"""Single-card service. No example labels, journal, SCORM or project state."""

from .. import models
from ..reliability.run import load
from ..study27.report import budget, checked
from ..study29 import protocol as old
from ..study29.cases import retrieve
from ..study29.live import short
from .protocol import (
    ARBITERS,
    HERE,
    LIMITS,
    PRIMARY,
    PROFILES,
    WRITER,
    assessment,
    config,
    questions,
    revision,
)
from .run import baseline, evaluate


def published():
    data = load(HERE / "summary.json")
    if data["config"] != config():
        raise ValueError("Профіль 3.0 застарів. Перевірте набір завдань.")
    fit = data["fit"]
    eligible = {}
    for p in ARBITERS:
        n = p["model"]
        m = fit["scores"][n]
        if all(
            LIMITS[k] <= m[k] <= high
            for k, high in [("unique", 12), ("double", 12), ("claims", 36)]
        ):
            eligible[n] = 3 * (m["unique"] + m["double"]) + m["claims"]
    if fit["selected"] != max(eligible, key=eligible.get, default=None):
        raise ValueError("Конфігурація арбітра не відповідає калібруванню.")
    return data


def overview():
    sources, rows = assessment()
    return {
        "summary": published(),
        "sources": [r["text"] for r in sources],
        "examples": [{"code": r["code"], "task": r["task"]} for r in rows],
    }


def verify(p):
    if models.identify(p["model"]) != p:
        raise ValueError(f"Потрібні локальні ваги {p['model']} з профілю 3.0.")


class Live:
    def __init__(self):
        self.records = {}

    def progress(self, stage):
        pass

    def ask(self, profile, stage, row, slot, query):
        short(query)
        verify(profile)
        raw, stats = models.request(profile["model"], *query, compact=True)
        verify(profile)
        record = {"raw": raw, "stats": stats, "retries": 0}
        self.records[len(self.records)] = record
        return checked(record, profile, query)


def diagnose(card):
    task = card.model_dump(mode="json", exclude={"mode", "sources"})
    sources = [{"title": str(i), "text": t} for i, t in enumerate(card.sources, 1)]
    ref = retrieve(card.question, sources)
    r = {"task": task, "evidence": ref}
    if card.mode == "find" or not ref["unique"]:
        return r
    selected = published()["fit"]["selected"]
    revise = card.mode == "revise"
    for slot in old.SLOTS:
        short(old.probe(task, ref, slot))
    for _, query in questions(task, ref):
        short(query)
    if revise:
        for diagnosis in ("AMBIGUOUS", "FALSE", "WEAK"):
            short(revision(task, ref, diagnosis, []))
    for p in (
        [PRIMARY]
        + ([PROFILES[selected]] if selected else [])
        + ([WRITER] if revise else [])
    ):
        verify(p)
    session = Live()
    baseline(session, [r])
    evaluate(session, [r], selected, revise)
    return {
        **r,
        "selected": selected,
        "usage": budget(session.records, session.records),
    }
