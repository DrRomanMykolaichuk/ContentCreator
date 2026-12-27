"""One execution path for collection, checkpoint continuation and offline replay."""

from collections import Counter

from ..reliability.run import load, save
from ..study25.calls import collect, token
from ..study27.report import checked
from .cases import bank
from .protocol import (
    AUTHOR,
    CHECKER,
    ORDER,
    READERS,
    SLOTS,
    VERSION,
    apply_edit,
    calibration,
    combine,
    config,
    decide,
    edit_query,
    probe,
    verdict,
)

STAGES = ("calibration", "initial", "writer", "repeat")
COUNTS = {"calibration": 264, "initial": 1110, "writer": 120, "repeat": 1200}


class Session:
    def __init__(self, folder=None, records=None):
        if (folder is None) == (records is None):
            raise ValueError("Use either a measured directory or an offline journal")
        self.folder = folder
        self.records = {} if records is None else records
        self.keys = {}
        self.answers = {}
        if folder is not None:
            folder.mkdir(parents=True, exist_ok=True)
            path = folder / "config.json"
            if path.exists() and load(path) != config():
                raise ValueError("Incompatible configuration")
            save(path, config())

    def ask(self, who, stage, topic, role, question):
        job = (VERSION + "/" + stage, topic, role, question)
        key = token(who, *job)
        if key not in self.answers:
            if self.folder is not None:
                directory = self.folder / "calls"
                collect(directory, who, [job])
                self.records[key] = load(directory / (key + ".json"))
            if key not in self.records:
                raise ValueError("Required model response missing")
            self.answers[key] = checked(self.records[key], who, question)
            self.keys[key] = stage
        return self.answers[key]

    def checkpoint(self, stage, selection):
        counts = Counter(self.keys.values())
        if counts[stage] != COUNTS[stage]:
            raise ValueError("Unexpected study request count")
        if self.folder is not None:
            path = self.folder / "selection.json"
            if path.exists() and load(path) != selection:
                raise ValueError("Changed calibration")
            if stage == "calibration":
                save(path, selection)
            print("STAGE_FINISHED", stage, counts[stage], flush=True)


def questions(session, who, stage, row, slots):
    fresh = stage == "repeat"
    task = row["changed"] if fresh else row["task"]
    answers = {}
    for slot in slots:
        query = probe(task, row["evidence"], slot)
        # Only identical option and order probes can share a response in a family.
        # A rewrite always receives fresh, card-specific requests for every field.
        unit = row["topic"] if not fresh and slot in ("a", "b", *ORDER) else row["code"]
        answers[slot] = session.ask(who, stage, unit, slot, query)
    return answers


def execute(session, until="repeat"):
    if until not in STAGES:
        raise ValueError("Unknown stage")
    _, train = bank("calibration")
    for who in READERS:
        for r in train:
            r.setdefault("readings", {})[who["model"]] = questions(
                session, who, "calibration", r, SLOTS
            )
    fit = calibration(train)
    selected = fit["selected"]
    session.checkpoint("calibration", fit)
    if until == "calibration":
        return fit

    _, rows = bank("assessment")
    for who in READERS:
        for r in rows:
            r.setdefault("readings", {})[who["model"]] = questions(
                session, who, "initial", r, SLOTS
            )
    for r in rows:
        r["before"] = combine(r["readings"], selected)
        r["decision"] = decide(r["task"], r["evidence"], r["before"])
        r["independent"] = questions(session, CHECKER, "initial", r, (*SLOTS, *ORDER))
    session.checkpoint("initial", fit)
    if until == "initial":
        return rows

    for r in rows:
        q = edit_query(r["task"], r["evidence"], r["decision"])
        r["edit"] = session.ask(AUTHOR, "writer", r["code"], "revision", q)
        r["changed"] = apply_edit(r["task"], r["edit"])
        r["after"] = {}
    session.checkpoint("writer", fit)
    if until == "writer":
        return rows

    for who in READERS:
        slots = [s for s, role in SLOTS.items() if selected[role] == who["model"]]
        if slots:
            for r in rows:
                r["after"].update(questions(session, who, "repeat", r, slots))
    for r in rows:
        r["second"] = questions(session, CHECKER, "repeat", r, (*SLOTS, *ORDER))
        r["result"] = verdict(
            r["task"], r["evidence"], r["decision"], r["edit"], r["after"], r["second"]
        )
    session.checkpoint("repeat", fit)
    if set(session.records) != set(session.keys):
        raise ValueError("Unrelated records")
    return {"training": train, "fit": fit, "rows": rows}


def capture(folder, until="repeat"):
    return execute(Session(folder=folder), until)
