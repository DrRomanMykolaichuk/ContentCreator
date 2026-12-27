"""Shared inference, live exercise and strict replay. No access to course storage."""

from collections import Counter

from ..reliability.run import load, save
from ..study25.calls import collect, token
from ..study27.report import checked
from ..study29 import protocol as old
from ..study29.cases import bank
from .protocol import (
    ARBITERS,
    MAX_ROUNDS,
    PRIMARY,
    PROFILES,
    VERSION,
    WRITER,
    assessment,
    conclude,
    config,
    draft,
    fit,
    questions,
    review,
    revision,
    route,
)


class Session:
    version = VERSION
    shared = ("calibrate", "baseline", "initial")
    configuration = staticmethod(config)

    def __init__(self, *, folder=None, records=None):
        if (folder is None) == (records is None):
            raise ValueError("Choose either local inference or replay")
        self.folder = folder
        self.records = {} if records is None else records
        self.index = {}
        self.responses = {}
        self.links = []
        if folder is not None:
            folder.mkdir(parents=True, exist_ok=True)
            self.freeze("config", self.configuration())

    def freeze(self, stem, value):
        if self.folder is not None:
            path = self.folder / (stem + ".json")
            if path.exists() and load(path) != value:
                raise ValueError("Changed " + stem)
            save(path, value)

    def ask(self, profile, stage, row, slot, query):
        # Only exactly identical initial prompts within a family/model/stage are shared.
        unit = row["topic"] if stage in self.shared else row["code"]
        job = (self.version + "/" + stage, unit, slot, query)
        key = token(profile, *job)
        self.links.append((stage, row["code"], profile["model"], slot, key))
        if key not in self.index:
            if self.folder is not None:
                directory = self.folder / "calls"
                collect(directory, profile, [job])
                self.records[key] = load(directory / (key + ".json"))
            if key not in self.records:
                raise ValueError("Missing model response")
            self.responses[key] = checked(self.records[key], profile, query)
            self.index[key] = stage
        return self.responses[key]

    def progress(self, stage):
        if self.folder is not None:
            print(
                "STAGE_FINISHED", stage, dict(Counter(self.index.values())), flush=True
            )


def votes(session, p, stage, r, task):
    return {
        slot: session.ask(p, stage, r, slot, q)
        for slot, q in questions(task, r["evidence"])
    }


def baseline(session, rows):
    for r in rows:
        t, e = r["task"], r["evidence"]
        v = {
            s: session.ask(PRIMARY, "baseline", r, s, old.probe(t, e, s))
            for s in old.SLOTS
        }
        r.update(previous=v, baseline=old.decide(t, e, v))


def evaluate(session, rows, selected, revise):
    if selected is not None and selected not in [p["model"] for p in ARBITERS]:
        raise ValueError("Reviewer is not independent")
    readers = [PRIMARY] + ([PROFILES[selected]] if selected else [])
    for p in readers:
        for r in rows:
            r.setdefault("votes", {})[p["model"]] = votes(
                session, p, "initial", r, r["task"]
            )
    for r in rows:
        v, t = r["votes"], r["task"]
        r.update(
            decision=review(t, v[PRIMARY["model"]]),
            independent=review(t, v[selected]) if selected else None,
            attempts=[],
        )
    session.progress("initial")
    if not revise:
        return
    for i in range(1, MAX_ROUNDS + 1):
        batch = [r for r in rows if route(r) == "retry"]
        if not batch:
            break
        for r in batch:
            history = r["attempts"]
            q = revision(r["task"], r["evidence"], r["decision"], history)
            text = session.ask(WRITER, f"write{i}", r, "text", q)["text"]
            history.append(draft(r["task"], r["decision"], history, text))
        for p in readers:
            for r in batch:
                a = r["attempts"][-1]
                if a["guard"] not in ("invalid", "multiple"):
                    a["votes"][p["model"]] = votes(
                        session, p, f"recheck{i}", r, a["task"]
                    )
        for r in batch:
            conclude(r["attempts"][-1], selected)
        session.progress(f"round{i}")
    for r in rows:
        r["route"] = route(r)


def execute(session, calibration_only=False):
    _, train = bank("calibration")
    for p in ARBITERS:
        for r in train:
            r.setdefault("votes", {})[p["model"]] = votes(
                session, p, "calibrate", r, r["task"]
            )
    selection = fit(train)
    session.freeze("selection", selection)
    session.progress("calibration")
    if calibration_only:
        return selection
    _, rows = assessment()
    if any(not r["evidence"]["unique"] for r in rows + train):
        raise ValueError("Ambiguous source")
    baseline(session, rows)
    session.progress("baseline")
    evaluate(session, rows, selection["selected"], True)
    if set(session.index) != set(session.records):
        raise ValueError("Unexpected model records")
    return {"fit": selection, "training": train, "rows": rows}
